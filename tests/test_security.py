"""Run: python -m pytest tests  (no Azure needed)"""
import pytest

from security.filters import AccessDenied, build_group_filter, clean_groups, combine_filters

A = "11111111-1111-1111-1111-111111111111"
B = "22222222-2222-2222-2222-222222222222"


def test_filter_for_two_groups():
    assert build_group_filter([A, B]) == f"group_ids/any(g: search.in(g, '{A},{B}', ','))"


def test_no_group_means_no_search():
    with pytest.raises(AccessDenied):
        build_group_filter([])


def test_injection_attempt_is_dropped():
    evil = "x') or true or ('"
    assert clean_groups([A, evil]) == [A]
    with pytest.raises(AccessDenied):
        build_group_filter([evil])


def test_duplicates_and_case_are_normalised():
    assert clean_groups([A.upper(), A]) == [A]


def test_security_filter_is_always_kept():
    f = combine_filters(build_group_filter([A]), "category eq 'brochure'")
    assert f.startswith("(group_ids/any") and f.endswith("(category eq 'brochure')")
