import pytest

from gran_auto.render.batching import balance_groups


def test_empty_input_returns_no_groups():
    assert balance_groups([], max_per_group=10) == []


def test_group_within_limit_stays_in_a_single_group():
    items = list(range(7))
    groups = balance_groups(items, max_per_group=10)
    assert len(groups) == 1
    assert groups[0].members == items


def test_exact_limit_stays_in_a_single_group():
    items = list(range(10))
    groups = balance_groups(items, max_per_group=10)
    assert len(groups) == 1
    assert len(groups[0].members) == 10


def test_fourteen_items_split_into_two_balanced_groups_of_seven():
    items = list(range(14))
    groups = balance_groups(items, max_per_group=10)
    sizes = sorted(len(g.members) for g in groups)
    assert sizes == [7, 7]


def test_twenty_three_items_split_into_three_balanced_groups():
    items = list(range(23))
    groups = balance_groups(items, max_per_group=10)
    sizes = sorted(len(g.members) for g in groups)
    assert sizes == [7, 8, 8]


def test_groups_preserve_original_order_and_cover_all_items():
    items = list(range(23))
    groups = balance_groups(items, max_per_group=10)
    flattened = [item for group in groups for item in group.members]
    assert flattened == items


def test_never_produces_a_group_larger_than_max_and_a_leftover_group():
    items = list(range(11))
    groups = balance_groups(items, max_per_group=10)
    sizes = sorted(len(g.members) for g in groups)
    assert sizes == [5, 6]


def test_invalid_max_per_group_raises():
    with pytest.raises(ValueError):
        balance_groups([1, 2, 3], max_per_group=0)
