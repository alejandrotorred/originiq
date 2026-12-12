"""Every value a rule stores in flag.inputs has an English and a Spanish label.

The flag card shows "Values the rule used". The keys come from the rules
(backend/app/rules/definitions.py); the words come from frontend/lib/copy.ts
(`ruleInputLabels`, once in English, once in Spanish). This test reads both files
as text, so adding an input to a rule without a label fails here, not on screen.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "backend" / "app" / "rules" / "definitions.py"
COPY = ROOT / "frontend" / "lib" / "copy.ts"


def _dict_keys(node: ast.AST) -> set[str]:
    if isinstance(node, ast.Dict):
        return {
            k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)
        }
    return set()


def rule_input_keys() -> set[str]:
    """String keys of every dict a rule passes as `inputs=` or builds in a variable `inputs`."""
    keys: set[str] = set()
    for node in ast.walk(ast.parse(RULES.read_text(encoding="utf-8"))):
        if isinstance(node, ast.keyword) and node.arg == "inputs":
            keys |= _dict_keys(node.value)
        elif isinstance(node, ast.Assign | ast.AnnAssign | ast.AugAssign) and node.value:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == "inputs" for t in targets):
                keys |= _dict_keys(node.value)
    return keys


def label_blocks() -> list[set[str]]:
    """Keys of each `ruleInputLabels: { ... }` block in copy.ts (English first, then Spanish)."""
    text = COPY.read_text(encoding="utf-8")
    blocks = re.findall(r"ruleInputLabels: \{(.*?)\n  \}", text, flags=re.S)
    return [set(re.findall(r"^\s+([a-z_]+):", b, flags=re.M)) for b in blocks]


def test_rules_have_inputs_to_check() -> None:
    keys = rule_input_keys()
    # Guards against the parser silently finding nothing.
    assert {"declared_origins", "manufacturing_countries", "declared_origin", "check_date"} <= keys


def test_every_rule_input_has_english_and_spanish_label() -> None:
    blocks = label_blocks()
    assert len(blocks) == 2, "expected one English and one Spanish ruleInputLabels block"
    english, spanish = blocks
    keys = rule_input_keys()
    assert keys - english == set(), "missing English labels"
    assert keys - spanish == set(), "missing Spanish labels"
    assert english == spanish, "English and Spanish label lists differ"
