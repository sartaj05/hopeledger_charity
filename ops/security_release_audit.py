"""Run non-invasive security checks against tracked release configuration."""

import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\brzp_live_[A-Za-z0-9]+\b"),
    re.compile(
        r"(?im)^(?:RAZORPAY_KEY_SECRET|AWS_SECRET_ACCESS_KEY|EMAIL_HOST_PASSWORD)[ \t]*=[ \t]*(?!your-|generate-|$|<|config\b|os\.getenv\b)[^\s#]+"
    ),
)
REQUIRED_IGNORE_ENTRIES = (".env", "*.pem", "*.key")
REQUIRED_TEMPLATE_MARKERS = (
    ('key: DEBUG\n        value: "False"', "DEBUG=False"),
    ('key: SECURE_SSL_REDIRECT\n        value: "True"', "HTTPS redirect"),
    ('key: ADMIN_STEP_UP_REQUIRED\n        value: "True"', "admin step-up MFA"),
    ('key: EMAIL_VERIFICATION_REQUIRED\n        value: "True"', "email verification"),
    ('key: USE_S3\n        value: "True"', "private storage"),
    ("key: LOG_FORMAT\n        value: json", "JSON logging"),
)


def tracked_files():
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return [Path(item) for item in result.stdout.decode("utf-8").split("\0") if item]


def scan_tracked_secrets(files):
    findings = []
    for relative_path in files:
        path = ROOT / relative_path
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(content):
                findings.append(relative_path.as_posix())
                break
    return sorted(set(findings))


def audit_repository():
    files = tracked_files()
    failures = []
    checks = {}

    tracked_secret_files = [
        path.as_posix()
        for path in files
        if path.name in {".env", ".env.local", ".env.production"}
    ]
    checks["tracked_secret_files"] = {
        "ok": not tracked_secret_files,
        "message": "no environment secret files are tracked"
        if not tracked_secret_files
        else "tracked environment secret file detected",
    }
    failures.extend(tracked_secret_files)

    secret_findings = scan_tracked_secrets(files)
    checks["high_confidence_secret_scan"] = {
        "ok": not secret_findings,
        "message": "no high-confidence secret patterns found"
        if not secret_findings
        else "high-confidence secret pattern found",
    }
    failures.extend(secret_findings)

    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    missing_ignore_entries = [
        entry for entry in REQUIRED_IGNORE_ENTRIES if entry not in gitignore.splitlines()
    ]
    checks["secret_ignore_rules"] = {
        "ok": not missing_ignore_entries,
        "message": "secret file ignore rules present"
        if not missing_ignore_entries
        else "required secret file ignore rules are missing",
    }
    failures.extend(missing_ignore_entries)

    for template_name in ("render.yaml", "render.staging.yaml"):
        content = (ROOT / template_name).read_text(encoding="utf-8")
        missing_markers = [
            label for marker, label in REQUIRED_TEMPLATE_MARKERS if marker not in content
        ]
        checks[template_name] = {
            "ok": not missing_markers,
            "message": "release security settings present"
            if not missing_markers
            else "missing: " + ", ".join(missing_markers),
        }
        failures.extend(f"{template_name}:{marker}" for marker in missing_markers)

    return {"ready": not failures, "checks": checks, "failures": failures}


def main():
    report = audit_repository()
    print(json.dumps(report, sort_keys=True))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
