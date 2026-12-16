"""Probe a deployed HopeLedger API and web frontend until they are healthy."""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def normalize_url(value, suffix=""):
    url = value.strip().rstrip("/")
    if not url.startswith("https://"):
        raise ValueError("deployment URLs must use HTTPS")
    return f"{url}{suffix}"


def normalize_api_health_url(value):
    url = normalize_url(value)
    if not url.endswith("/v1"):
        url = f"{url}/v1"
    return f"{url}/health/"


def fetch(url, timeout):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "HopeLedger-deployment-smoke/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.read()


def validate_health_payload(payload):
    expected = {"status": "ok", "database": "ok", "storage": "ok"}
    if not isinstance(payload, dict):
        return "health response is not a JSON object"
    failures = [
        f"{key}={payload.get(key)!r}"
        for key, value in expected.items()
        if payload.get(key) != value
    ]
    return "; ".join(failures) if failures else None


def probe_once(api_url, web_url, timeout):
    failures = []
    try:
        api_status, api_body = fetch(api_url, timeout)
        if api_status != 200:
            failures.append(f"API returned HTTP {api_status}")
        else:
            try:
                payload = json.loads(api_body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                failures.append("API returned invalid JSON")
            else:
                payload_failure = validate_health_payload(payload)
                if payload_failure:
                    failures.append(f"API health is not fully ready: {payload_failure}")
    except (OSError, urllib.error.URLError) as error:
        failures.append(f"API probe failed: {error.__class__.__name__}")

    try:
        web_status, web_body = fetch(web_url, timeout)
        if web_status != 200:
            failures.append(f"web returned HTTP {web_status}")
        elif not web_body.strip():
            failures.append("web returned an empty response")
    except (OSError, urllib.error.URLError) as error:
        failures.append(f"web probe failed: {error.__class__.__name__}")

    return failures


def run(api_url, web_url, *, attempts, delay_seconds, timeout):
    report = {
        "ready": False,
        "api_url": api_url,
        "web_url": web_url,
        "attempts": 0,
        "failures": [],
    }
    for attempt in range(1, attempts + 1):
        failures = probe_once(api_url, web_url, timeout)
        report["attempts"] = attempt
        report["failures"] = failures
        if not failures:
            report["ready"] = True
            return report
        if attempt < attempts:
            time.sleep(delay_seconds)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-base-url", required=True)
    parser.add_argument("--web-url", required=True)
    parser.add_argument("--attempts", type=int, default=36)
    parser.add_argument("--delay-seconds", type=int, default=10)
    parser.add_argument("--timeout", type=int, default=15)
    args = parser.parse_args()

    try:
        if args.attempts < 1 or args.delay_seconds < 0 or args.timeout < 1:
            raise ValueError("attempts must be positive; delay cannot be negative")
        api_url = normalize_api_health_url(args.api_base_url)
        web_url = normalize_url(args.web_url, "/")
        report = run(
            api_url,
            web_url,
            attempts=args.attempts,
            delay_seconds=args.delay_seconds,
            timeout=args.timeout,
        )
    except ValueError as error:
        report = {"ready": False, "attempts": 0, "failures": [str(error)]}

    print(json.dumps(report, sort_keys=True))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
