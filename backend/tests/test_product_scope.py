"""Which product each origin line is about (D-052): pure tests, no database."""

from app.services.product_scope import Line, document_scope

OURS = frozenset({"QCBL6024"})


def line(id, field_name, value, raw=None, start=None, page=1):
    return Line(
        id=id,
        field_name=field_name,
        page=page,
        start=start if start is not None else id * 10,
        value=value,
        raw=raw or value or "?",
    )


def multi_product() -> list[Line]:
    return [
        line(1, "manufacturing_country", "DE"),  # before any part number: whole document
        line(2, "part_number", "QCBL6024", "QC-BL60-24"),
        line(3, "declared_origin", "DE"),
        line(4, "part_number", "QCFN1205", "QC-FN12-05"),
        line(5, "declared_origin", "CN"),
        line(6, "part_number", "QCHX22048", "QC-HX220-48"),
        line(7, "declared_origin", None, "Narnia"),  # not understood
        line(8, "valid_to", "2027-06-30"),  # not about one product: never scoped
    ]


def test_one_part_number_means_one_product_and_everything_counts():
    lines = [line(1, "part_number", "QCBL6024"), line(2, "declared_origin", "CN")]
    scope = document_scope(lines, OURS)
    assert scope.set_aside == frozenset() and not scope.multi_product


def test_the_same_part_number_twice_is_still_one_product():
    lines = [
        line(1, "part_number", "QCFN1205"),
        line(2, "declared_origin", "CN"),
        line(3, "part_number", "QCFN1205", page=2, start=0),
    ]
    assert document_scope(lines, OURS).set_aside == frozenset()


def test_each_origin_belongs_to_the_part_number_above_it():
    scope = document_scope(multi_product(), OURS)
    assert scope.part_of == {3: 2, 5: 4, 7: 6}
    assert scope.ours == {2}
    # Other products' origins and their part numbers are set aside; the document-wide
    # manufacturing site and our own block count.
    assert scope.set_aside == {4, 5, 6, 7}
    assert scope.part_raw[4] == "QC-FN12-05"


def test_order_on_the_page_decides_not_the_list_order():
    shuffled = list(reversed(multi_product()))
    assert document_scope(shuffled, OURS).part_of == {3: 2, 5: 4, 7: 6}


def test_blocks_continue_on_the_next_page():
    lines = [
        line(1, "part_number", "QCFN1205", start=500),
        line(2, "part_number", "QCBL6024", page=2, start=10),
        line(3, "declared_origin", "DE", page=2, start=40),
    ]
    assert document_scope(lines, OURS).part_of == {3: 2}


def test_a_confirmed_match_makes_a_supplier_part_number_ours():
    lines = multi_product()
    lines[1] = line(2, "part_number", "QCBL6024B", "QC-BL60-24-B")
    not_yet = document_scope(lines, OURS)
    # Our product is not named (yet): every block's origin is set aside, but the part
    # numbers are kept so R005 can ask which one is ours.
    assert not_yet.ours == frozenset()
    assert not_yet.set_aside == {3, 5, 7}
    confirmed = document_scope(lines, OURS, confirmed_parts={2})
    assert confirmed.ours == {2} and confirmed.set_aside == {4, 5, 6, 7}


def test_a_rejected_part_number_still_ends_the_block_above_it_and_is_never_ours():
    lines = multi_product()
    lines[3] = line(4, "part_number", None, "QC-FN12-05")  # rejected by a reviewer
    scope = document_scope(lines, OURS, confirmed_parts={4})
    assert scope.part_of[5] == 4
    assert 5 in scope.set_aside and 3 not in scope.set_aside


def test_without_a_case_product_nothing_is_set_aside():
    scope = document_scope(multi_product(), None)
    assert scope.multi_product and scope.set_aside == frozenset()
