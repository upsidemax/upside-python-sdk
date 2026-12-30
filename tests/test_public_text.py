"""No file in this repository carries infrastructure details or process traces.

Every file in the repository is scanned (tracked, plus new files not ignored by
git): code, tests, test data, workflows and configuration are public too. The
checks are deliberately generic:

* any IPv4 literal, the loopback host name, and any URL host other than the
  three public UpsideMAX hosts;
* ISO dates, the red-circle marker and work-in-progress markers;
* CJK text (everything here is English);
* internal-path prefixes and ``#<number>`` references.

A hit is either fixed or, when legitimate, listed in
``tests/data/public_text_allow.json`` with the file, the rule, the exact matched
term and a one-line reason. Entries that no longer match anything fail the test.

Pattern sources below are written so that they do not match themselves.
"""

import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, NamedTuple, Pattern, Tuple

import pytest

ROOT = Path(__file__).resolve().parent.parent
ALLOWLIST_REL = "tests/data/public_text_allow.json"
ALLOWED_HOSTS = {
    "upsidemax.xyz",
    "dev.upsidemax.xyz",
    "api.upsidemax.xyz",
    "api-dev.upsidemax.xyz",
    "docs.upsidemax.xyz",
}


class Hit(NamedTuple):
    file: str
    line: int
    rule: str
    term: str


RULES: List[Tuple[str, Pattern[str]]] = [
    # D-06 infrastructure: any IPv4 literal (a sentence-ending period is not part of it)
    ("D-06", re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w]|\.\d)")),
    ("D-06", re.compile(r"\blocalhos[t]\b", re.I)),
    # D-09 internal paths
    ("D-09", re.compile(r"/interna[l]\b")),
    # D-11 issue-number references
    ("D-11", re.compile(r"(?<![&\w])#\d+\b")),
    # G-07 process traces
    ("G-07", re.compile("\U0001f534")),
    ("G-07", re.compile(r"\b(?:TO[D]O|TB[D]|FIX[M]E)\b")),
    ("G-07", re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")),
    # L-11 English only
    ("L-11", re.compile("[%s-%s%s-%s%s-%s]+" % tuple(map(chr, (0x3000, 0x303F, 0x4E00, 0x9FFF, 0xFF00, 0xFFEF))))),
]
URL_HOST = re.compile(r"\b(?:https?|wss?)://([^\s/\"'`)<>:\]]+)", re.I)


def scan_text(path: str, text: str) -> List[Hit]:
    hits: List[Hit] = []

    def line_of(offset: int) -> int:
        return text.count("\n", 0, offset) + 1

    for rule, pattern in RULES:
        hits.extend(Hit(path, line_of(m.start()), rule, m.group(0)) for m in pattern.finditer(text))
    for m in URL_HOST.finditer(text):
        host = m.group(1).rstrip(".").lower()
        if host not in ALLOWED_HOSTS:
            hits.append(Hit(path, line_of(m.start()), "D-06", host))
    return hits


def repo_files() -> List[str]:
    """Every file git would publish: tracked, plus untracked files that are not ignored."""
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return sorted(f for f in set(out.splitlines()) if (ROOT / f).is_file())


def scan_file(rel: str, content: str) -> List[Hit]:
    if rel == ALLOWLIST_REL:
        # The allowlist repeats terms found elsewhere; only its reasons are new text.
        return [h._replace(file=rel) for e in json.loads(content)["allow"] for h in scan_text(rel, e["reason"])]
    return scan_text(rel, content)


def scan_repo() -> List[Hit]:
    hits: List[Hit] = []
    for rel in repo_files():
        raw = (ROOT / rel).read_bytes()
        if b"\0" in raw:
            continue  # binary
        hits.extend(scan_file(rel, raw.decode("utf-8")))
    return hits


def load_allowlist() -> List[Dict[str, str]]:
    entries: List[Dict[str, str]] = json.loads((ROOT / ALLOWLIST_REL).read_text(encoding="utf-8"))["allow"]
    return entries


def triage(hits: List[Hit], allow: List[Dict[str, str]]) -> Tuple[List[Hit], List[Dict[str, str]]]:
    """Split into (unallowed hits, allowlist entries that matched nothing)."""
    keys = {(e["file"], e["rule"], e["term"]) for e in allow}
    unallowed = [h for h in hits if (h.file, h.rule, h.term) not in keys]
    used = {(h.file, h.rule, h.term) for h in hits}
    stale = [e for e in allow if (e["file"], e["rule"], e["term"]) not in used]
    return unallowed, stale


# --------------------------------------------------------------------------- #
# The gate
# --------------------------------------------------------------------------- #
def test_repository_text_is_clean():
    unallowed, stale = triage(scan_repo(), load_allowlist())
    report = "\n".join(f"{h.file}:{h.line}: [{h.rule}] {h.term!r}" for h in unallowed)
    assert not unallowed, "flagged text (fix, or allowlist with a reason):\n" + report
    assert not stale, f"allowlist entries that match nothing (remove them): {stale}"


def test_allowlist_entries_are_specific():
    for entry in load_allowlist():
        assert set(entry) == {"file", "rule", "term", "reason"}, entry
        assert entry["reason"].strip() and entry["term"].strip(), entry
        assert (ROOT / entry["file"]).is_file(), entry


def test_scan_covers_every_file():
    files = set(repo_files())
    assert {
        "README.md",
        "pyproject.toml",
        "LICENSE",
        "Makefile",
        "AGENTS.md",
        "CLAUDE.md",
        ".github/workflows/ci.yml",
        "src/upside/exchange.py",
        "tests/test_public_text.py",
        "tests/data/server_signing.json",
        ALLOWLIST_REL,
    } <= files


# --------------------------------------------------------------------------- #
# Mutation tests: every rule fires on a sample and stays quiet on a control.
# Samples are assembled at run time so this file does not flag itself.
# --------------------------------------------------------------------------- #
def _ip(*parts: int) -> str:
    return ".".join(map(str, parts))


SAMPLES = [
    ("D-06", "connect to " + _ip(192, 0, 2, 7)),
    ("D-06", "the host is " + _ip(198, 51, 100, 4) + "."),
    ("D-06", "see " + "http" + "://" + "localhos" + "t/info"),
    ("D-06", "see " + "https" + "://" + "example.com/x"),
    ("D-06", "stream from " + "wss" + "://" + "example.org/ws"),
    ("D-09", "POST /" + "internal/reload"),
    ("D-11", "fixed in #" + "284"),
    ("G-07", "\U0001f534 important"),
    ("G-07", "TO" + "DO: wire this"),
    ("G-07", "since " + "-".join(["2031", "01", "02"])),
    ("L-11", chr(0x4E0B) + chr(0x5355)),
]


@pytest.mark.parametrize("rule, text", SAMPLES)
def test_mutation_each_rule_fires(rule, text):
    assert rule in {h.rule for h in scan_text("x.md", text)}, text


@pytest.mark.parametrize(
    "text",
    [
        'upsideChain: "Mainnet" on chain 9788, "Testnet" otherwise',
        "See https://docs.upsidemax.xyz/guide/authentication and https://api-dev.upsidemax.xyz.",
        "wss://api.upsidemax.xyz/ws; chain id 9767; nonce 1788825823650; version 0.4.0; 1.2.3",
        "EIP-712, a 13-digit nonce, ratio 1e4, issue #x, 0x1a64",
    ],
)
def test_mutation_controls_stay_quiet(text):
    assert scan_text("x.md", text) == []


def test_mutation_injected_text_in_any_file_is_caught():
    for rel in ("src/upside/utils/signing.py", "tests/conftest.py", ".github/workflows/ci.yml"):
        source = (ROOT / rel).read_text(encoding="utf-8")
        before = {(h.rule, h.term) for h in scan_file(rel, source)}
        after = {(h.rule, h.term) for h in scan_file(rel, source + "\n# moved to " + _ip(10, 1, 2, 3) + ".\n")}
        assert after - before == {("D-06", _ip(10, 1, 2, 3))}, rel


def test_mutation_allowlist_reason_is_scanned():
    content = json.dumps({"allow": [{"file": "a", "rule": "D-06", "term": "x", "reason": "see #" + "12"}]})
    assert {h.rule for h in scan_file(ALLOWLIST_REL, content)} == {"D-11"}


def test_mutation_allowlist_triage():
    hits = [Hit("README.md", 3, "D-06", "example.com"), Hit("README.md", 9, "D-11", "#" + "1")]
    allow = [
        {"file": "README.md", "rule": "D-06", "term": "example.com", "reason": "r"},
        {"file": "README.md", "rule": "D-06", "term": "example.org", "reason": "r"},
    ]
    unallowed, stale = triage(hits, allow)
    assert unallowed == [hits[1]]
    assert stale == [allow[1]]
    # allowlisting is per file: the same term in another file is still a hit
    assert triage([Hit("src/a.py", 1, "D-06", "example.com")], allow)[0]
