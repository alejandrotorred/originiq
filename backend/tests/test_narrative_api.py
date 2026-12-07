"""AC7: the narrative cites only supplied evidence, with the LLM off and on.

"On" uses ScriptedLLM (tests/llm_fakes.py), so the tests are free, offline and
repeatable; the real Ollama adapter is tested separately in test_llm.py.
"""

import json
import re

import pytest
from sqlalchemy import select

from app.api.deps import llm_client
from app.db.models import AuditLog, CaseEvent
from app.llm.client import LLMError
from app.services.demo import load_demo
from app.services.narrative import CAVEAT
from tests.conftest import requires_db
from tests.llm_fakes import ScriptedLLM
from tests.test_flags_api import GOLDEN, analyze, base, case_id, correct_china

pytestmark = requires_db


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def use_llm(client, llm) -> None:
    client.app.dependency_overrides[llm_client] = lambda: llm


def narrate(client, ws, number: int) -> dict:
    res = client.post(f"{base(ws)}/cases/{case_id(client, ws, number)}/narrative")
    assert res.status_code == 200, res.text
    return res.json()


def assert_cites_only_supplied_evidence(narrative: dict) -> None:
    ids = {e["id"] for e in narrative["evidence"]}
    cited = {c for s in narrative["statements"] for c in s["citations"]}
    assert cited and cited <= ids


def test_ac7_llm_off_every_golden_case_gets_a_cited_template_narrative(client, demo):
    for number in (1, 2, 3):
        case = analyze(client, demo, number)["case"]
        if number == 3:
            correct_china(client, demo, case)
            analyze(client, demo, 3)
        state = narrate(client, demo, number)
        assert (state["llm_provider"], state["llm_available"]) == ("none", False)
        n = state["narrative"]
        assert (n["method"], n["provider"], n["attempts"]) == ("template", "none", 0)
        assert "LLM_PROVIDER=none" in n["fallback_reason"]
        assert n["caveat"] == CAVEAT
        assert_cites_only_supplied_evidence(n)
        # Every open flag of the golden answer key is in the narrative's evidence.
        flag_rules = {
            re.match(r"Flag (R\d{3})", e["text"]).group(1)
            for e in n["evidence"]
            if e["kind"] == "flag"
        }
        assert flag_rules == GOLDEN[number], number


def test_case2_template_names_the_disagreeing_sources(client, demo):
    analyze(client, demo, 2)
    n = narrate(client, demo, 2)["narrative"]
    texts = " ".join(s["text"] for s in n["statements"])
    assert "Flag R004" in texts and "Flag R008" in texts
    assert "No source states the manufacturing site country." in n["insufficient_evidence"]


def grounded_answer(system: str, user: str) -> str:
    """What a well-behaved model returns: it cites RS-1 and a real flag id."""
    first_flag = re.search(r"\[(FL-\d+)\] Flag (R\d{3})", user)
    statements = [{"text": "The rules were run on the case evidence.", "citations": ["RS-1"]}]
    if first_flag:
        fid, rule = first_flag.groups()
        statements.append({"text": f"Rule {rule} raised an open flag.", "citations": [fid]})
    return json.dumps({"statements": statements, "insufficient_evidence": [], "caveat": CAVEAT})


def test_ac7_llm_on_a_grounded_answer_is_stored_with_metadata(client, demo, db_session):
    llm = ScriptedLLM(grounded_answer)
    use_llm(client, llm)
    analyze(client, demo, 2)
    state = narrate(client, demo, 2)
    n = state["narrative"]
    assert state["llm_available"] is True
    assert (n["method"], n["provider"], n["model"], n["attempts"]) == (
        "llm",
        "scripted",
        "fake-1",
        1,
    )
    assert n["fallback_reason"] is None
    assert len(n["prompt_hash"]) == 64 and n["prompt_version"] == "narrative-1"
    assert (n["tokens_in"], n["tokens_out"]) == (100, 20)
    assert_cites_only_supplied_evidence(n)
    assert "Rule R" in n["statements"][1]["text"]
    # The prompt carried the evidence as data, and the JSON schema was sent.
    assert "<evidence>" in llm.calls[0]["user"] and llm.calls[0]["schema"]["title"]
    # Audited and on the case timeline.
    assert db_session.scalar(select(AuditLog).where(AuditLog.action == "narrative.generate"))
    assert db_session.scalar(select(CaseEvent).where(CaseEvent.type == "narrative.generated"))


def answer(text: str, citations: list[str]) -> str:
    return json.dumps({"statements": [{"text": text, "citations": citations}], "caveat": CAVEAT})


@pytest.mark.parametrize(
    ("bad", "reason"),
    [
        (answer("The certificate is from 2019.", ["EV-99"]), "EV-99"),
        (answer("The goods are actually made in Vietnam.", ["RS-1"]), "VN"),
        (answer("The legal origin is settled.", ["RS-1"]), "only a person"),
        ("I think the origin is Germany.", "schema"),
    ],
    ids=["invented-id", "unsupported-country", "decides-origin", "not-json"],
)
def test_hallucinations_are_rejected_and_the_template_is_used(client, demo, bad, reason):
    llm = ScriptedLLM(bad)  # the same bad answer on the retry too
    use_llm(client, llm)
    analyze(client, demo, 2)
    n = narrate(client, demo, 2)["narrative"]
    assert (n["method"], n["provider"], n["attempts"]) == ("template", "scripted", 2)
    assert reason in n["fallback_reason"]
    assert n["caveat"] == CAVEAT
    assert_cites_only_supplied_evidence(n)
    assert "previous answer was rejected" in llm.calls[1]["user"]


def test_a_bad_first_answer_corrected_on_retry_is_used(client, demo):
    use_llm(client, ScriptedLLM(answer("See EV-50.", ["EV-50"]), grounded_answer))
    analyze(client, demo, 1)
    n = narrate(client, demo, 1)["narrative"]
    assert (n["method"], n["attempts"]) == ("llm", 2)


def test_provider_down_falls_back_without_retry(client, demo):
    use_llm(client, ScriptedLLM(LLMError("Ollama did not answer: refused")))
    analyze(client, demo, 1)
    n = narrate(client, demo, 1)["narrative"]
    assert (n["method"], n["attempts"]) == ("template", 1)
    assert "refused" in n["fallback_reason"]


def test_get_returns_the_latest_narrative(client, demo):
    cid = case_id(client, demo, 1)
    empty = client.get(f"{base(demo)}/cases/{cid}/narrative").json()
    assert empty["narrative"] is None and empty["llm_provider"] == "none"
    analyze(client, demo, 1)
    narrate(client, demo, 1)
    use_llm(client, ScriptedLLM(grounded_answer))
    second = narrate(client, demo, 1)["narrative"]
    latest = client.get(f"{base(demo)}/cases/{cid}/narrative").json()["narrative"]
    assert latest["id"] == second["id"] and latest["method"] == "llm"


def test_narrative_of_another_workspace_case_is_404(client, demo, db_session):
    from app.db.models import Workspace

    other = Workspace(name="other", is_demo=True)
    db_session.add(other)
    db_session.commit()
    cid = case_id(client, demo, 1)
    assert client.post(f"{base(other)}/cases/{cid}/narrative").status_code == 404


def test_template_summary_in_spanish_when_asked(client, demo):
    """D-041: a stored template summary is shown in Spanish; the English stays stored."""
    analyze(client, demo, 2)
    english = narrate(client, demo, 2)["narrative"]
    cid = case_id(client, demo, 2)
    res = client.get(f"{base(demo)}/cases/{cid}/narrative", headers={"Accept-Language": "es"})
    spanish = res.json()["narrative"]
    assert spanish["id"] == english["id"]
    assert [s["citations"] for s in spanish["statements"]] == [
        s["citations"] for s in english["statements"]
    ]
    assert spanish["statements"][0]["text"].startswith("Se aplicaron las reglas")
    assert spanish["caveat"] != english["caveat"]
    labels = [e["label"] for e in spanish["evidence"] if e["label"]]
    assert labels and all("página" in label or "fila" in label for label in labels)


def test_llm_summary_stays_as_written(client, demo):
    use_llm(client, ScriptedLLM(grounded_answer))
    analyze(client, demo, 1)
    english = narrate(client, demo, 1)["narrative"]
    assert english["method"] == "llm"
    cid = case_id(client, demo, 1)
    res = client.get(f"{base(demo)}/cases/{cid}/narrative", headers={"Accept-Language": "es"})
    assert res.json()["narrative"]["statements"] == english["statements"]
