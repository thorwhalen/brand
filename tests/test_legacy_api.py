"""The older availability functions: a check that failed is never an available name.

Offline: DNS, RDAP and WHOIS are replaced by fakes.
"""

import pickle

import pytest
import requests

import brand
from brand import base
from brand._scorers import availability


class _Resp:
    def __init__(self, status_code):
        self.status_code = status_code
        self.headers = {}


def _offline(*args, **kwargs):
    raise requests.ConnectionError("no network")


@pytest.fixture
def registry(monkeypatch):
    """Fake every pass of a domain check; the returned dict says what each one answers."""
    answers = {"dns": {}, "rdap": {}, "whois": {}}

    def whois_answer(domain, *args, **kwargs):
        answer = answers["whois"].get(domain)
        if answer is None:
            raise OSError("no answer")
        if answer:  # available
            raise Exception(f"No match for {domain}")
        return type("Record", (), {"domain_name": domain})()

    def resolve(domain):
        if answers["dns"].get(domain):
            return "192.0.2.1"
        raise OSError("does not resolve")

    monkeypatch.setattr("socket.gethostbyname", resolve)
    monkeypatch.setattr("whois.whois", whois_answer)
    monkeypatch.setattr(
        availability, "_rdap_is_available", lambda d, **kw: answers["rdap"].get(d)
    )
    return answers


def test_batch_check_without_an_answer_is_not_available(registry):
    found = []
    result = brand.batch_check_available(
        ["one", "two"], whois_batch_sleep=0, on_available=found.append
    )
    assert result["available"] == found == []
    # in "dns_negative" and in neither of the others: could not be checked
    assert result["not_available"] == []
    assert result["dns_negative"] == ["one", "two"]


def test_batch_check_sorts_free_from_registered(registry):
    registry["dns"]["resolves.com"] = True
    registry["rdap"].update({"free.com": True, "registered.com": False})
    registry["whois"].update({"free.com": True, "bywhois.io": False})
    result = brand.batch_check_available(
        ["resolves", "free", "registered", "bywhois.io"], whois_batch_sleep=0
    )
    assert set(result) == {"available", "not_available", "dns_negative"}
    assert result["available"] == ["free"]
    assert result["not_available"] == ["bywhois.io", "registered", "resolves"]
    assert result["dns_negative"] == ["bywhois.io", "free", "registered"]


def test_batch_check_asks_whois_about_a_name_that_rdap_calls_free(registry):
    registry["rdap"]["blocked.com"] = True
    registry["whois"]["blocked.com"] = False
    result = brand.batch_check_available(["blocked"], whois_batch_sleep=0)
    assert result["not_available"] == ["blocked"] and result["available"] == []


def test_a_name_without_an_answer_is_asked_again(registry, monkeypatch, capsys):
    monkeypatch.setattr(base, "sleep", lambda seconds: None)
    registry["rdap"].update({"free.com": True, "taken.com": False})
    store = {}
    base.process_names(["free", "taken", "unanswered"], store)
    assert store["available_names.p"] == {"free"}
    assert store["not_available.p"] == {"taken"}
    assert "unanswered" in capsys.readouterr().out
    registry["rdap"]["unanswered.com"] = True
    base.process_names(["free", "taken", "unanswered"], store)
    assert store["available_names.p"] == {"free", "unanswered"}


def test_a_name_that_cannot_be_checked_does_not_stop_the_others(registry, monkeypatch):
    def resolve(domain):
        domain.encode("idna")  # as the real one does
        raise OSError("does not resolve")

    monkeypatch.setattr("socket.gethostbyname", resolve)
    monkeypatch.setattr(base, "sleep", lambda seconds: None)
    registry["rdap"]["free.com"] = True
    store = {}
    base.process_names(["", "x" * 64, "free"], store)
    assert store["available_names.p"] == {"free"} and not store["not_available.p"]


def test_batch_check_resolves_each_name_once(registry, monkeypatch):
    asked = []

    def resolve(domain):
        asked.append(domain)
        raise OSError("does not resolve")

    monkeypatch.setattr("socket.gethostbyname", resolve)
    registry["rdap"]["free.com"] = True
    result = brand.batch_check_available(["free"], whois_batch_sleep=0)
    assert result["available"] == ["free"] and asked == ["free.com"]


def test_domain_name_is_available(registry, capsys):
    registry["dns"]["resolves.com"] = True
    registry["rdap"].update({"free.com": True, "registered.com": False})
    assert brand.domain_name_is_available("free") is True
    assert brand.domain_name_is_available("registered") is False
    assert brand.domain_name_is_available("resolves") is False
    assert capsys.readouterr().out == ""
    assert brand.domain_name_is_available("unanswered") is False
    assert "unanswered" in capsys.readouterr().out


def test_domain_exists(registry):
    registry["dns"]["resolves.com"] = True
    registry["rdap"]["free.org"] = True
    assert base.domain_exists("resolves") is True
    assert base.domain_exists("free.org") is False
    with pytest.raises(Exception, match="unanswered.com"):
        base.domain_exists("unanswered")


@pytest.mark.parametrize(
    "platform, host",
    [
        ("npm_package", "registry.npmjs.org"),
        ("pypi_project", "pypi.org"),
        ("github_org", "github.com"),
        ("youtube_channel", "www.youtube.com"),
    ],
)
def test_platform_checks_ask_the_same_place_as_the_scorers(monkeypatch, platform, host):
    asked, code = [], 404

    def get(url, **kwargs):
        assert kwargs["timeout"]
        asked.append(url)
        return _Resp(code)

    monkeypatch.setattr(requests, "get", get)
    check = getattr(brand.is_available_as, platform)
    assert check("SomeName") is True
    assert asked[-1].startswith(f"https://{host}/")
    code = 200
    assert check("SomeName") is False
    code = 403  # not an answer
    with pytest.raises(ValueError):
        check("SomeName")


def test_an_npm_name_is_asked_in_lower_case(monkeypatch):
    asked = []
    monkeypatch.setattr(
        requests, "get", lambda url, **kw: asked.append(url) or _Resp(404)
    )
    brand.is_available_as.npm_package("SomeName")
    assert asked == ["https://registry.npmjs.org/somename"]


def test_platform_checks_do_not_hide_a_network_failure(monkeypatch):
    monkeypatch.setattr(requests, "get", _offline)
    with pytest.raises(requests.ConnectionError):
        brand.is_available_as.npm_package("somename")


def test_platform_checks_can_go_to_another_process():
    check = pickle.loads(pickle.dumps(brand.is_available_as.pypi_project))
    assert check.func is base.url_says_it_is_available


def test_the_platforms_offered_are_the_same():
    assert list(brand.is_available_as) == [
        "domain_name",
        "github_org",
        "npm_package",
        "pypi_project",
        "youtube_channel",
    ]
