"""report(): the calls each monitoring service gets, and that none can stop the job."""

import os
import sys
from unittest.mock import MagicMock

import pytest
import requests
from loguru import logger

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import monitoring

CRONITOR = "https://cronitor.link/p/key/job"
ONEUPTIME = "https://status.example/heartbeat/key"
OTHER = "https://uptime.example/api/push/key"
STATES = (monitoring.RUN, monitoring.COMPLETE, monitoring.FAIL)


@pytest.fixture
def sent(monkeypatch):
    """The requests that go out, as (method, url, body), prepared by requests itself."""
    calls = []

    def send(session, request, **kwargs):
        assert kwargs["timeout"] == monitoring.TIMEOUT_SECONDS
        calls.append((request.method, request.url, request.body))
        return MagicMock(status_code=200, is_redirect=False, history=[])

    monkeypatch.setattr(requests.Session, "send", send)
    return calls


def report_all(monkeypatch, url):
    monkeypatch.setenv(monitoring.MONITORING_ENV, url)
    for state in STATES:
        monitoring.report(state)


@pytest.mark.parametrize(
    "url",
    [
        CRONITOR,
        "https://eu.cronitor.link/p/key/job",
        "https://cronitor.io/p/key/job",
        "https://ingest.monitor.io/p/key/job",
    ],
)
def test_cronitor_gets_the_state(monkeypatch, sent, url):
    report_all(monkeypatch, url)
    assert sent == [
        ("GET", f"{url}?state={state}", None) for state in ("run", "complete", "fail")
    ]


def test_cronitor_gets_the_message_encoded(monkeypatch, sent):
    monkeypatch.setenv(monitoring.MONITORING_ENV, CRONITOR + "?env=production")
    monitoring.report(monitoring.FAIL, ValueError("a&state=complete #1"))
    assert sent[0][1] == (
        f"{CRONITOR}?env=production&state=fail&message=a%26state%3Dcomplete+%231"
    )


@pytest.mark.parametrize("copied", ["", "/", "/start", "/success", "/fail"])
def test_oneuptime_gets_the_state_in_the_path(monkeypatch, sent, copied):
    report_all(monkeypatch, ONEUPTIME + copied)
    assert sent == [
        ("GET", f"{ONEUPTIME}/start", None),
        ("GET", ONEUPTIME, None),
        ("GET", f"{ONEUPTIME}/fail", None),
    ]


def test_oneuptime_gets_the_message_as_the_log(monkeypatch, sent):
    monkeypatch.setenv(monitoring.MONITORING_ENV, ONEUPTIME)
    monitoring.report(monitoring.FAIL, "é" * 600)
    assert sent == [("POST", f"{ONEUPTIME}/fail", ("é" * 500).encode())]


@pytest.mark.parametrize("url", [OTHER, "https://notcronitor.link/p/key/job"])
def test_another_service_only_hears_of_a_success(monkeypatch, sent, url):
    report_all(monkeypatch, url)
    assert sent == [("GET", url, None)]


@pytest.mark.parametrize("url", [None, "", " "])
def test_no_url_no_call(monkeypatch, sent, url):
    if url is None:
        monkeypatch.delenv(monitoring.MONITORING_ENV, raising=False)
        monitoring.report(monitoring.COMPLETE)
    else:
        report_all(monkeypatch, url)
    assert sent == []


@pytest.mark.parametrize("url", [CRONITOR, ONEUPTIME, OTHER, "not a url", "http://["])
def test_a_failed_call_is_not_fatal_and_does_not_log_the_url(monkeypatch, url):
    def down(session, request, **kwargs):
        raise requests.ConnectionError(f"cannot reach {request.url}")

    monkeypatch.setattr(requests.Session, "send", down)
    lines = []
    sink = logger.add(lines.append)
    report_all(monkeypatch, url)
    logger.remove(sink)
    assert any("Reporting 'complete' failed" in line for line in lines)
    assert not any("key" in line or url in line for line in lines)
