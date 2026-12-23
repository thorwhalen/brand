"""A name is found in a state registry however many longer names start like it.

Offline: a small fake answers the queries as a Socrata dataset would.
"""

import re

import pytest
import requests

import brand
from brand._scorers import company

_FIELD = "business_name"
_REGISTRY = {"OR": ("https://registry.example/x.json", _FIELD, "a fake registry")}


def _like(pattern: str, text: str) -> bool:
    return bool(re.fullmatch(".*".join(map(re.escape, pattern.split("%"))), text))


@pytest.fixture
def dataset(monkeypatch):
    """The rows of the fake registry, answered in the order they are listed."""
    rows = []

    class _Resp:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            pass

        def json(self):
            return self._payload

    def get(url, params=None, **kwargs):
        patterns = re.findall(r"like '([^']*)'", params["$where"])
        assert patterns, params
        hits = [r for r in rows if any(_like(p, r.upper()) for p in patterns)]
        return _Resp([{_FIELD: r} for r in hits[: int(params["$limit"])]])

    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(company, "STATE_REGISTRIES", _REGISTRY)
    return rows


def _matches(name):
    return company.us_state_registry_matches(name)["OR"]


def test_a_common_word_is_found_after_many_longer_names(dataset):
    dataset += [f"Summit Builders {i} LLC" for i in range(400)] + ["Summit, Inc."]
    assert _matches("summit") == ["Summit, Inc."]
    assert brand.scorers["company_us_states"]("summit") is False


@pytest.mark.parametrize(
    "entity", ["BLUE SKY LLC", "Bluesky, Inc.", "Blue-Sky Co.", "The Blue Sky Company"]
)
def test_a_name_of_two_words_is_found_however_it_is_written(dataset, entity):
    dataset += ["Blue Mountain Sky Tours LLC", entity]
    assert _matches("Blue Sky") == [entity]


def test_a_suffix_or_an_article_in_the_name_does_not_count(dataset):
    dataset += ["Lumex Company LLC"]
    assert _matches("The Lumex Inc.") == ["Lumex Company LLC"]


def test_an_incomplete_answer_is_unknown_not_free(dataset, monkeypatch):
    dataset += [f"Summit Builders {i} LLC" for i in range(30)] + ["Summit LLC"]
    monkeypatch.setattr(company, "_SOCRATA_ROW_LIMIT", 10)
    assert _matches("summit") is None
    assert brand.scorers["company_us_states"]("summit") is None
    dataset.insert(0, "Summit LLC")  # found before the cut: that is an answer
    assert _matches("summit") == ["Summit LLC"]


def test_a_free_name_is_free(dataset):
    dataset += ["Lumexia LLC"]
    assert _matches("lumex") == []
    assert brand.scorers["company_us_states"]("lumex") is True
