"""Stage 7 benchmark: run the assisted workflow on the 3 synthetic golden cases and
measure it against hand-made answer keys.

    uv run python -m app.cli benchmark

What is measured (assisted side, by the machine):
- extraction: each field found in each PDF vs the hand-checked answer key
  (data/demo/documents/expected_fields.json): exact / wrong value / missed / extra,
  and how many need a person (confidence below 0.80);
- flags: open flags vs the golden answer key (demo.EXPECTED_FLAGS): precision, recall;
- unsupported claims: every narrative statement re-checked with check_draft;
- corrections: how many human corrections the scripted demo needs, and how many
  decisions the system leaves for a person (fields to review, matches, flags);
- time: wall-clock seconds the machine needs per case (median of several runs).

What is NOT measured here: the manual baseline. A person has to time themselves
doing the same three cases by hand (protocol in docs/benchmark/README.md). The
results file leaves that column empty instead of guessing (D-031).

Everything runs inside one database transaction that is rolled back at the end, and
PDFs go to a temporary folder, so the benchmark leaves no trace.
"""

import json
import platform
import statistics
import tempfile
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import REPO_ROOT
from app.db.models import EntityMatchCandidate, Workspace
from app.llm.client import LLMClient, get_llm_client
from app.schemas.narrative import NarrativeDraft
from app.services import cases, claims, documents, flags, narrative
from app.services.demo import DEMO_DIR, EXPECTED_FLAGS, GOLDEN_CASES, load_demo

ACTOR = "benchmark@demo.invalid"
EXPECTED_FIELDS_FILE = DEMO_DIR / "documents" / "expected_fields.json"
OUTPUT_DIR = REPO_ROOT / "docs" / "benchmark"
NEEDS_PERSON_BELOW = 0.80  # same threshold as the review screen and R009
# The scripted review step of the demo: Case 3's "P.R. China" corrected to China.
SCRIPTED_CORRECTIONS = {3: {"declared_origin": "China"}}


# ---------------------------------------------------------------- extraction


def score_extraction(session: Session, workspace: Workspace) -> dict:
    """Compare every extracted field with the answer key, per document."""
    expected_all = json.loads(EXPECTED_FIELDS_FILE.read_text(encoding="utf-8"))
    per_doc = []
    totals = dict.fromkeys(("expected", "exact", "wrong_value", "missed", "extra"), 0)
    needs_person = 0
    for doc in documents.list_documents(session, workspace.id):
        expected = expected_all.get(doc.file_name)
        if expected is None:
            continue
        # Key = (field, page, normalised value). Lists, because a field can repeat.
        want = [(f[0], f[1], f[3]) for f in expected["fields"]]
        remaining = [(e.field_name, e.page_number, e.normalized_value) for e in doc.extractions]
        exact, missing = 0, []
        for key in want:
            if key in remaining:
                remaining.remove(key)
                exact += 1
            else:
                missing.append(key)
        # Same field on the same page but a different value: "wrong", not "missed".
        wrong = 0
        for key in list(missing):
            hit = next((g for g in remaining if g[:2] == key[:2]), None)
            if hit:
                remaining.remove(hit)
                missing.remove(key)
                wrong += 1
        missed = len(missing)
        low = sum(float(e.confidence) < NEEDS_PERSON_BELOW for e in doc.extractions)
        needs_person += low
        row = {
            "document": doc.file_name,
            "expected": len(want),
            "exact": exact,
            "wrong_value": wrong,
            "missed": missed,
            "extra": len(remaining),
            "needs_person": low,
        }
        per_doc.append(row)
        for k in totals:
            totals[k] += row[k]
    rate = totals["exact"] / totals["expected"] if totals["expected"] else 0.0
    return {
        "documents": sorted(per_doc, key=lambda r: r["document"]),
        **totals,
        "exact_rate": round(rate, 3),
        "needs_person": needs_person,
    }


# ---------------------------------------------------------------- one case


def _unsupported(row) -> tuple[int, int]:
    """Re-check a stored narrative against a fresh pack: (statements, failing statements).

    The pack is rebuilt from the snapshot ids, so this is an independent second check
    of what the user would read.
    """
    draft = NarrativeDraft.model_validate(row.content)
    pack = [
        narrative.PackItem(
            id=e["id"], kind=e["kind"], text=e["text"], label=e.get("label"), page=e.get("page")
        )
        for e in row.evidence
    ]
    failing = 0
    for statement in draft.statements:
        one = NarrativeDraft(statements=[statement], caveat=draft.caveat)
        failing += bool(narrative.check_draft(one, pack))
    return len(draft.statements), failing


def run_case(session: Session, case, number: int, client: LLMClient) -> dict:
    started = time.perf_counter()
    cases.analyze(session, case, ACTOR)
    corrections = 0
    for field_name, value in SCRIPTED_CORRECTIONS.get(number, {}).items():
        for extraction in claims.needs_review(session, case):
            if extraction.field_name == field_name:
                documents.review_extraction(session, extraction, "correct", ACTOR, value=value)
                corrections += 1
    if corrections:
        cases.analyze(session, case, ACTOR)
    analysis_seconds = time.perf_counter() - started

    case_flags = flags.case_flags(session, case)
    found = {f.rule_id for f in case_flags if f.status == "open"}
    expected = EXPECTED_FLAGS[number]
    tp, fp, fn = found & expected, found - expected, expected - found

    started = time.perf_counter()
    row = narrative.generate_for_case(session, case, client, ACTOR)
    narrative_seconds = time.perf_counter() - started
    statements, failing = _unsupported(row)

    pending_matches = len(
        session.scalars(
            select(EntityMatchCandidate.id).where(
                EntityMatchCandidate.case_id == case.id, EntityMatchCandidate.status == "pending"
            )
        ).all()
    )
    return {
        "case": number,
        "title": case.title,
        "documents": len(cases.case_documents(session, case)),
        "pages": sum(d.page_count for d in cases.case_documents(session, case)),
        "flags_expected": sorted(expected),
        "flags_found": sorted(found),
        "true_positives": len(tp),
        "false_positives": sorted(fp),
        "false_negatives": sorted(fn),
        "precision": round(len(tp) / len(found), 3) if found else (1.0 if not expected else 0.0),
        "recall": round(len(tp) / len(expected), 3) if expected else 1.0,
        "corrections_made": corrections,
        "decisions_left": {
            "fields_to_review": len(claims.needs_review(session, case)),
            "pending_matches": pending_matches,
            "open_flags_to_review": sum(
                f.status == "open" and f.review_status == "unreviewed" for f in case_flags
            ),
        },
        "narrative": {
            "method": row.method,
            "provider": row.provider,
            "model": row.model,
            "llm_calls": row.attempts,
            "fallback_reason": row.fallback_reason,
            "statements": statements,
            "unsupported_statements": failing,
        },
        "analysis_seconds": analysis_seconds,
        "narrative_seconds": narrative_seconds,
    }


# ---------------------------------------------------------------- whole run


def run_benchmark(
    session: Session, workspace: Workspace, upload_dir: Path, client: LLMClient
) -> dict:
    """One full assisted run in `workspace` (which should be empty)."""
    started = time.perf_counter()
    load_demo(session, workspace, ACTOR, upload_dir)
    load_seconds = time.perf_counter() - started

    extraction = score_extraction(session, workspace)
    by_title = {c.title: c for c in cases.list_cases(session, workspace.id)}
    results = [
        run_case(session, by_title[g.title], n, client) for n, g in enumerate(GOLDEN_CASES, start=1)
    ]
    statements = sum(r["narrative"]["statements"] for r in results)
    unsupported = sum(r["narrative"]["unsupported_statements"] for r in results)
    tp = sum(r["true_positives"] for r in results)
    found = sum(len(r["flags_found"]) for r in results)
    expected = sum(len(r["flags_expected"]) for r in results)
    return {
        "load_seconds": load_seconds,
        "extraction": extraction,
        "cases": results,
        "totals": {
            "flags_expected": expected,
            "flags_found": found,
            "true_positives": tp,
            "precision": round(tp / found, 3) if found else 1.0,
            "recall": round(tp / expected, 3) if expected else 1.0,
            "narrative_statements": statements,
            "unsupported_statements": unsupported,
            "unsupported_rate": round(unsupported / statements, 3) if statements else 0.0,
            "corrections_made": sum(r["corrections_made"] for r in results),
        },
    }


def _median_times(runs: list[dict]) -> dict:
    first = runs[0]
    for i, case in enumerate(first["cases"]):
        for key in ("analysis_seconds", "narrative_seconds"):
            case[key] = round(statistics.median(r["cases"][i][key] for r in runs), 3)
    first["load_seconds"] = round(statistics.median(r["load_seconds"] for r in runs), 3)
    first["runs"] = len(runs)
    return first


def write_results(result: dict, out_dir: Path = OUTPUT_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (out_dir / "results.md").write_text(results_markdown(result), encoding="utf-8")


def results_markdown(r: dict) -> str:
    t, x = r["totals"], r["extraction"]
    lines = [
        "# Benchmark results (generated)",
        "",
        f"Generated {r['generated_at']} by `uv run python -m app.cli benchmark` "
        f"({r['runs']} runs, median times). Machine: {r['machine']}. "
        f"Method: [README.md](README.md). Synthetic demo data only.",
        "",
        "## Assisted workflow (measured by the machine)",
        "",
        "| Case | Docs / pages | Flags expected | Flags found | Precision | Recall "
        "| Corrections made | Decisions left for a person | Unsupported statements "
        "| Machine time (s) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for c in r["cases"]:
        left = c["decisions_left"]
        decisions = (
            f"{left['fields_to_review']} fields, {left['pending_matches']} matches, "
            f"{left['open_flags_to_review']} flags"
        )
        lines.append(
            f"| {c['case']} | {c['documents']} / {c['pages']} "
            f"| {', '.join(c['flags_expected']) or '—'} | {', '.join(c['flags_found']) or '—'} "
            f"| {c['precision']:.2f} | {c['recall']:.2f} | {c['corrections_made']} | {decisions} "
            f"| {c['narrative']['unsupported_statements']} of {c['narrative']['statements']} "
            f"| {c['analysis_seconds'] + c['narrative_seconds']:.2f} |"
        )
    method = r["cases"][0]["narrative"]["method"]
    lines += [
        "",
        f"- Flags: {t['true_positives']} of {t['flags_expected']} expected found, "
        f"{t['flags_found'] - t['true_positives']} unexpected "
        f"(precision {t['precision']:.2f}, recall {t['recall']:.2f}).",
        f"- Extraction: {x['exact']} of {x['expected']} answer-key fields read exactly "
        f"({x['exact_rate']:.0%}); {x['wrong_value']} wrong value, {x['missed']} missed, "
        f"{x['extra']} extra; {x['needs_person']} fields flagged for a person "
        f"(confidence below {NEEDS_PERSON_BELOW}).",
        f"- Narrative ({method}): {t['unsupported_statements']} of "
        f"{t['narrative_statements']} statements failed the independent re-check "
        f"(rate {t['unsupported_rate']:.2f}).",
        f"- Loading spreadsheets + 8 PDFs: {r['load_seconds']:.2f} s.",
        "",
        "## Manual baseline",
        "",
        "Not measured yet. A person must time the same three cases by hand with the "
        "protocol in [README.md](README.md); no time-saving claim is made until then.",
        "",
        "## Per document (extraction)",
        "",
        "| Document | Expected | Exact | Wrong | Missed | Extra | Needs a person |",
        "|---|---|---|---|---|---|---|",
    ]
    for d in x["documents"]:
        lines.append(
            f"| {d['document']} | {d['expected']} | {d['exact']} | {d['wrong_value']} "
            f"| {d['missed']} | {d['extra']} | {d['needs_person']} |"
        )
    return "\n".join(lines) + "\n"


def main(runs: int = 3) -> int:
    from app.db.session import get_engine

    engine = get_engine()
    if engine is None:
        print("DATABASE_URL is not set (see .env.example).")
        return 1
    client = get_llm_client()
    results = []
    for _ in range(runs):
        connection = engine.connect()
        transaction = connection.begin()
        # Same trick as the tests: services may commit(), but those commits are
        # savepoints inside one transaction that is rolled back below.
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            workspace = Workspace(name=f"benchmark-{uuid.uuid4()}", is_demo=True)
            session.add(workspace)
            session.commit()
            with tempfile.TemporaryDirectory() as tmp:
                results.append(run_benchmark(session, workspace, Path(tmp), client))
        finally:
            session.close()
            transaction.rollback()
            connection.close()
    result = _median_times(results)
    result["generated_at"] = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    system = f"{platform.system()} {platform.release()}"
    result["machine"] = f"{system}, Python {platform.python_version()}"
    result["llm_provider"] = client.provider
    write_results(result)
    t = result["totals"]
    print(
        f"Flags: precision {t['precision']}, recall {t['recall']}; extraction exact rate "
        f"{result['extraction']['exact_rate']}; unsupported statements "
        f"{t['unsupported_statements']}/{t['narrative_statements']}. "
        f"Written to {OUTPUT_DIR}."
    )
    return 0
