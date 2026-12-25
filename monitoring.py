"""Reports each run of the job to a monitoring service: its start, and how it ended.

SWI_SEAICE_MONITORING_ENDPOINT holds the job's URL. How a run is reported depends on that URL:

- Cronitor, now Monitor.io (https://cronitor.link/p/<key>/<job>): ``?state=run``, then
  ``?state=complete`` or ``?state=fail``.
- OneUptime (https://<host>/heartbeat/<key>): ``/start``, then the plain URL or ``/fail``. The plain
  URL is a success for a Cron Job monitor, and the only call that OneUptime versions without that
  monitor type accept.
- Any other URL: one call after a successful run. Such a service may count every call as a success,
  so it is not told about starts and failures: the missing call raises the alert.

A report has a timeout and never stops the job: the data matters more than its monitoring.
"""

import os
import re
from urllib.parse import urlsplit, urlunsplit

import requests
from loguru import logger

MONITORING_ENV = "SWI_SEAICE_MONITORING_ENDPOINT"
TIMEOUT_SECONDS = 10
MAX_MESSAGE_LENGTH = 500

RUN, COMPLETE, FAIL = "run", "complete", "fail"

CRONITOR_DOMAINS = ("cronitor.link", "cronitor.io", "monitor.io")
# The URL as OneUptime shows it, also when one of its three variants was copied.
ONEUPTIME_PATH = re.compile(r"^(/heartbeat/[^/]+?)(?:/(?:start|success|fail))?/?$")


def _send(endpoint, state, message):
    """Make the call for `state`, or return None when this service does not get one."""
    url = urlsplit(endpoint)
    host = url.hostname or ""

    if any(host == d or host.endswith(f".{d}") for d in CRONITOR_DOMAINS):
        params = {"state": state}
        if message:
            params["message"] = message
        return requests.get(endpoint, params=params, timeout=TIMEOUT_SECONDS)

    if match := ONEUPTIME_PATH.match(url.path):
        suffix = {RUN: "/start", COMPLETE: "", FAIL: "/fail"}[state]
        target = urlunsplit(url._replace(path=match[1] + suffix))
        if message:  # kept as the run's log
            return requests.post(
                target,
                data=message.encode(),
                headers={"Content-Type": "text/plain; charset=utf-8"},
                timeout=TIMEOUT_SECONDS,
            )
        return requests.get(target, timeout=TIMEOUT_SECONDS)

    if state == COMPLETE:
        return requests.get(endpoint, timeout=TIMEOUT_SECONDS)
    return None


def report(state, message=None):
    """Report RUN, COMPLETE or FAIL to the monitoring service, if one is set. Never raises.

    The URL is a credential, so neither it nor the text of an error (which holds it) is logged.
    """
    endpoint = (os.getenv(MONITORING_ENV) or "").strip()
    if not endpoint:
        logger.warning(f"{MONITORING_ENV} is not set, '{state}' not reported")
        return
    try:
        response = _send(
            endpoint, state, str(message)[:MAX_MESSAGE_LENGTH] if message else None
        )
    except Exception as error:
        logger.error(f"Reporting '{state}' failed: {error.__class__.__name__}")
        return
    if response is not None:
        logger.info(
            f"Reported '{state}', the monitoring service answered {response.status_code}"
        )
