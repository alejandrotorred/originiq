"""The Stage 7 benchmark runs end to end and reports what the answer keys expect."""

from app.llm.client import NoLLM
from app.services.benchmark import results_markdown, run_benchmark
from tests.conftest import requires_db

pytestmark = requires_db


def test_benchmark_on_the_golden_cases(db_session, workspace, upload_dir):
    result = run_benchmark(db_session, workspace, upload_dir, NoLLM())
    totals = result["totals"]
    assert (totals["precision"], totals["recall"]) == (1.0, 1.0)
    assert totals["unsupported_statements"] == 0
    assert totals["corrections_made"] == 1  # Case 3: "P.R. China" -> China

    x = result["extraction"]
    assert x["expected"] > 0 and x["exact"] == x["expected"]
    assert (x["wrong_value"], x["missed"], x["extra"]) == (0, 0, 0)
    assert x["needs_person"] >= 2  # Case 2 ambiguous date, Case 3 "P.R. China"

    case2 = result["cases"][1]
    assert case2["flags_found"] == ["R003", "R004", "R006", "R008", "R009"]
    assert case2["narrative"]["method"] == "template"
    # 7 flags from 5 rules: R009 fires on three dates (D-051). None reviewed yet.
    assert case2["decisions_left"]["open_flags_to_review"] == 7


def test_benchmark_markdown_leaves_the_manual_baseline_empty(db_session, workspace, upload_dir):
    result = run_benchmark(db_session, workspace, upload_dir, NoLLM())
    result.update(runs=1, generated_at="now", machine="test")
    text = results_markdown(result)
    assert "## Manual baseline" in text and "Not measured yet" in text
    assert "| 2 |" in text
