"""Which product each origin line in a document is about (D-052, pure functions).

A long-term supplier's declaration often lists many part numbers, each with its own
origin. Before D-052 every "Country of origin" line in a document became case data,
so the origin of another product could contradict ours (false R002) or slip in.

How it works, in plain words:
1. Read the document's fields in printed order (page, then position on the page).
2. If the document prints fewer than two different part numbers, it is about one
   product: nothing is scoped and everything counts, as before.
3. Otherwise each "Part number" line starts a block. An origin line (declared origin
   or manufacturing site) belongs to the part number printed above it. Lines printed
   before the first part number are about the whole document and still count.
4. A block is "ours" when its part number equals one of the case product's
   identifiers, or a person (or an exact identifier) confirmed that it is the case
   product (matching, D-007). A block whose part number was rejected is never ours.
5. Lines in blocks that are not ours are "set aside": they are not turned into
   claims, they are not listed as fields to review, and R009 does not flag them. If
   the document also names our product, its other part numbers are set aside too,
   so R005 does not flag every other product on the list.

Nothing is deleted: set-aside lines stay on the document screen, and the case page
lists them, so a person can see what was left out and why. If the case has no
product, nothing is set aside (there is nothing to compare with).
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

# Fields that state something about one product, so they follow its block.
SCOPED_FIELDS = frozenset({"declared_origin", "manufacturing_country"})


@dataclass(frozen=True)
class Line:
    """One extracted field, with only what scoping needs."""

    id: Any
    field_name: str
    page: int
    start: int
    value: str | None  # the effective value (reviewer's correction, else the reading)
    raw: str


@dataclass(frozen=True)
class DocumentScope:
    # Scoped field id -> id of the part-number line printed above it (multi-part only).
    part_of: dict[Any, Any] = field(default_factory=dict)
    # Field ids that are about another product (see module text, step 5).
    set_aside: frozenset = frozenset()
    # Part-number line ids found to be the case product.
    ours: frozenset = frozenset()
    # Part-number line id -> the part number as printed (for screens).
    part_raw: dict[Any, str] = field(default_factory=dict)

    @property
    def multi_product(self) -> bool:
        return bool(self.part_raw)


def document_scope(
    lines: Iterable[Line],
    product_identifiers: frozenset[str] | set[str] | None,
    confirmed_parts: frozenset | set = frozenset(),
) -> DocumentScope:
    """Scope one document's fields to products.

    product_identifiers: the case product's normalised identifiers (None = no product).
    confirmed_parts: part-number line ids confirmed as the case product.
    """
    ordered = sorted(lines, key=lambda line: (line.page, line.start))
    parts = [line for line in ordered if line.field_name == "part_number"]
    if len({line.value or line.raw for line in parts}) < 2:
        return DocumentScope()  # one product (or none named): everything counts

    part_of: dict[Any, Any] = {}
    current = None
    for line in ordered:
        if line.field_name == "part_number":
            current = line.id
        elif line.field_name in SCOPED_FIELDS and current is not None:
            part_of[line.id] = current
    part_raw = {line.id: line.raw for line in parts}
    if product_identifiers is None:
        return DocumentScope(part_of=part_of, part_raw=part_raw)

    ours = frozenset(
        line.id
        for line in parts
        if line.value is not None
        and (line.value in product_identifiers or line.id in confirmed_parts)
    )
    set_aside = {field_id for field_id, part_id in part_of.items() if part_id not in ours}
    if ours:
        set_aside |= {line.id for line in parts if line.id not in ours}
    return DocumentScope(
        part_of=part_of, set_aside=frozenset(set_aside), ours=ours, part_raw=part_raw
    )
