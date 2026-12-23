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
        assert params["$limit"] == company._SOCRATA_ROW_LIMIT and kwargs["timeout"]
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


@pytest.mark.parametrize(
    "name, entity",
    [
        ("A.B.C.", "ABC INC"),
        ("Co-op", "CO-OP LLC"),
        ("PC Works", "PC WORKS LLC"),
        ("Élan", "ÉLAN LLC"),
        ("Élan", "ELAN LLC"),
        ("Café Lumex", "CAFE LUMEX LLC"),
        ("E\u0301lan", "\u00c9LAN LLC"),  # typed as a letter and a mark
        ("É", "E LLC"),
        ("Søren", "SOREN LLC"),
        ("Straße", "STRASSE LLC"),
        ("Æon", "AEON LLC"),
        ("Lumex™", "LUMEX LLC"),
        ("Lumexᵀᴹ", "LUMEX LLC"),
        ("LumexⓇ", "LUMEX LLC"),
        ("Lumex²", "LUMEX LLC"),
        ("Lumex", "LUMEXᵀᴹ LLC"),
        ("Café", "CAF? LLC"),
        ("H₂O", "H2O LLC"),
        ("CO₂ Works", "CO2 WORKS LLC"),
        ("ﬁnch", "FINCH LLC"),
        ("Ｌｕｍｅｘ", "LUMEX LLC"),
        ("Kırmızı", "KIRMIZI LLC"),
        ("Guðrun", "GUDRUN LLC"),
        ("Lumex", "LUMEX™ LLC"),
        ("Levi's", "LEVIS LLC"),
    ],
)
def test_a_name_with_marks_or_a_suffix_word_in_it_is_found(dataset, name, entity):
    dataset += [entity]
    assert _matches(name) == [entity]


@pytest.mark.parametrize("name", ["", "The Company", "日本"])
def test_a_name_with_nothing_to_look_for_is_unknown(dataset, name):
    assert _matches(name) is None
    assert brand.scorers["company_us_states"](name) is None


@pytest.mark.parametrize(
    "name, entity", [("A.B.C.", "ABC INC"), ("Co-op", "CO-OP LLC"), ("Élan", "ELAN LLC")]
)
def test_the_plain_spelling_is_found_among_too_many_others(
    dataset, monkeypatch, name, entity
):
    monkeypatch.setattr(company, "_SOCRATA_ROW_LIMIT", 20)
    dataset += [f"Albany Elan Coop {i}, Tour Operator" for i in range(50)]
    assert _matches(name) is None
    dataset += [entity]
    assert _matches(name) == [entity]


@pytest.mark.parametrize("name", ["O'Neil & Co", "a%b_c' or 1=1 --", 'x"y\\z', "É\n'"])
def test_only_plain_characters_are_sent(name):
    for patterns in (company._socrata_name_patterns, company._socrata_plain_patterns):
        assert patterns(name) or name[0] == "É"
        assert all(re.fullmatch(r"[A-Z0-9 .&%-]+", p) for p in patterns(name))


@pytest.mark.parametrize("name", ["É", "ÉÉ", "Ö", "Æ", "É Inc"])
def test_a_name_without_a_plain_letter_is_never_called_free(dataset, name):
    dataset += ["Other LLC", f"{name} LLC"]
    assert _matches(name) is None
    assert brand.scorers["company_us_states"](name) is None


def test_the_row_limit_leaves_room_for_a_common_word():
    assert company._SOCRATA_ROW_LIMIT >= 50_000


def test_one_registry_without_an_answer_makes_a_name_unknown(dataset, monkeypatch):
    def search(url, *args, **kwargs):
        if "down" in url:
            raise requests.ConnectionError("no network")
        return list(dataset)

    down = ("https://down.example/x.json", _FIELD, "")
    monkeypatch.setattr(company, "_socrata_prefix_search", search)
    monkeypatch.setattr(company, "STATE_REGISTRIES", {**_REGISTRY, "NY": down})
    assert brand.scorers["company_us_states"]("lumex") is None
    dataset += ["Lumex LLC"]
    assert brand.scorers["company_us_states"]("lumex") is False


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
