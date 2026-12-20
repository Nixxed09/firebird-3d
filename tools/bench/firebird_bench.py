#!/usr/bin/env python3
"""Firebird bench: score each model's Firebird work from what the repo already records.

Bench Spine Feed E (.claude/strategy/02-systems/BENCH-SPINE-SPEC.md 4.6): models are measured on the work
we already do, not on a test. For Firebird that work is commits, and three things are scored per model:

1. Undone: a later commit reverted or repaired it (git history plus tools/bench/undo-notes.json, where a
   reviewer records a checked case the history cannot show, such as a repair that named no hash).
2. Gates broken: the repo's own text-only checks (movement lock, style gate) are replayed on every commit
   and its first parent. A commit is blamed only when a check passed on the parent and fails on it. A check
   that did not exist yet at that commit is not run; a check already red before it is "excluded".
   The replay tree holds the commit's text files and size-only stubs for engine/Content (the style gate only
   reads sizes), never the art itself.
3. Hall tests: tools/ue-hall-test.ps1 writes captures/ue/<run>/bench.json (commit, edited files, outcome).
   A run on a clean tree counts for that commit's model; a run with edited code is excluded (it tested
   work that belongs to no single commit yet).

Who made a commit: a "Made-By: <model> (<agent>)" line (required from 2026-12-20 by .githooks/commit-msg),
else a "Co-Authored-By: Claude ..." line, else "unrecorded". Unrecorded is a row, never dropped.

Writes: bench-index/v1 rows to ~/.te-bench/index/bench-index.jsonl (the Spine's one store, idempotent ids),
a copy to G:/My Drive/TE Shared/Handoff/firebird-bench/<MACHINE>.jsonl when the Drive is there, and the
generated board docs/BENCH_BOARD.md. Honesty rules (spec 2.3): rates carry n and a Wilson interval, under
20 prints "n too small", overlapping intervals are "not distinguishable", no best-model claim is printed.

Usage:
  python tools/bench/firebird_bench.py scan [--days 30] [--no-replay]
  python tools/bench/firebird_bench.py --selftest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HARNESS = "firebird-bench@1"
NOTES = ROOT / "tools" / "bench" / "undo-notes.json"
CACHE = ROOT / "captures" / "bench" / "gate-replay.json"
BOARD = ROOT / "docs" / "BENCH_BOARD.md"
MACHINE = os.environ.get("COMPUTERNAME", "unknown")
DRIVE = Path("G:/My Drive/TE Shared/Handoff/firebird-bench")
GATES = {
    "movement-lock": ("tools/check-movement-lock.ps1", ["pwsh", "-NoProfile", "-File"]),
    "style": ("tools/check_style_regression.py", [sys.executable]),
}
TEXT_PREFIXES = ("tools/", "engine/Source/", "engine/Config/", "docs/")
TEXT_SUFFIXES = (".json", ".txt", ".ini", ".py", ".md", ".csv")
REPAIR = re.compile(r"\b(again|back|put back|restor\w*|revert\w*|undo\w*|undid|fix\w*|broke\w*|regress\w*|instead)\b", re.I)


def git(*a: str, text: bool = True) -> str | bytes:
    out = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, check=True)
    return out.stdout.decode("utf-8", "replace") if text else out.stdout


# --------------------------------------------------------------------------- who made it
CLAUDE = re.compile(r"claude\s+(opus|sonnet|haiku|fable)\s+(\d+)(?:\.(\d+))?", re.I)


def who(body: str) -> tuple[str, str]:
    """(model, agent) from the commit message trailers."""
    for line in body.splitlines():
        m = re.match(r"\s*Made-By:\s*(.+?)\s*$", line, re.I)
        if m:
            val = m.group(1)
            agent = ""
            am = re.search(r"\(([^)]*)\)\s*$", val)
            if am:
                agent, val = am.group(1).strip(), val[: am.start()].strip()
            return val.lower().replace(" ", "-"), agent or "unknown"
    for line in body.splitlines():
        if re.match(r"\s*Co-Authored-By:", line, re.I):
            m = CLAUDE.search(line)
            if m:
                return f"claude-{m.group(1).lower()}-{m.group(2)}" + (f"-{m.group(3)}" if m.group(3) else ""), "claude-code"
            name = re.sub(r"<[^>]*>", "", line.split(":", 1)[1]).strip()
            if name:
                return name.lower().replace(" ", "-"), "unknown"
    return "unrecorded", "unknown"


# --------------------------------------------------------------------------- history
def commits(days: int) -> list[dict]:
    fmt = "%H%x1f%P%x1f%aI%x1f%B%x1e"
    raw = git("log", f"--since={days}.days", "--no-merges", f"--format={fmt}")
    out = []
    for rec in raw.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        sha, parents, at, body = rec.split("\x1f", 3)
        model, agent = who(body)
        out.append({"sha": sha, "parent": (parents.split() or [""])[0], "at": at, "subject": body.splitlines()[0] if body else "",
                    "body": body, "model": model, "agent": agent})
    for c in out:
        files = lines = 0
        for row in git("show", "--numstat", "--format=", c["sha"]).splitlines():
            parts = row.split("\t")
            if len(parts) == 3:
                files += 1
                lines += sum(int(x) for x in parts[:2] if x.isdigit())
        c["files"], c["lines"] = files, lines
    return out


def undone(cs: list[dict], notes: dict) -> dict[str, dict]:
    """sha -> {by, why}: later commits that revert or repair an earlier one, plus reviewer notes."""
    by_prefix = {c["sha"]: c for c in cs}
    found: dict[str, dict] = {}
    order = sorted(cs, key=lambda c: c["at"])
    for i, later in enumerate(order):
        m = re.search(r"This reverts commit ([0-9a-f]{40})", later["body"])
        if m and m.group(1) in by_prefix:
            found[m.group(1)] = {"by": later["sha"], "why": "reverted"}
        if not REPAIR.search(later["body"]):
            continue
        for h in set(re.findall(r"\b[0-9a-f]{7,12}\b", later["body"])):
            for earlier in order[:i]:
                if earlier["sha"].startswith(h) and earlier["sha"] != later["sha"]:
                    found.setdefault(earlier["sha"], {"by": later["sha"], "why": "named and repaired"})
    for short, n in notes.get("undone", {}).items():
        for c in cs:
            if c["sha"].startswith(short):
                found[c["sha"]] = {"by": n.get("by", ""), "why": n.get("why", "reviewer note")}
    for short in notes.get("not_undone", []):
        for sha in [s for s in found if s.startswith(short)]:
            found.pop(sha)
    return found


# --------------------------------------------------------------------------- gate replay
_LOCAL: list[tuple[str, int]] | None = None


def local_content() -> list[tuple[str, int]]:
    """Art on this disk that git ignores (engine/Content/* is ignored except what is committed). The gates
    expect it, so the replay assumes it was there at every commit: stated on the board."""
    global _LOCAL
    if _LOCAL is None:
        base = ROOT / "engine" / "Content"
        _LOCAL = [(p.relative_to(ROOT).as_posix(), p.stat().st_size) for p in base.rglob("*")
                  if p.is_file() and not p.name.endswith(TEXT_SUFFIXES)]
    return _LOCAL


def build_tree(sha: str, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    want_text = []
    stubs = list(local_content())
    for row in git("ls-tree", "-r", "-l", sha).splitlines():
        meta, path = row.split("\t", 1)
        _, kind, obj, size = meta.split()
        if kind != "blob":
            continue
        if path.startswith("engine/Content/") and not path.endswith(TEXT_SUFFIXES):
            stubs.append((path, int(size) if size.isdigit() else 0))
        elif path.startswith(TEXT_PREFIXES) or (path.startswith("engine/Content/") and path.endswith(TEXT_SUFFIXES)):
            want_text.append((path, obj))
    for path, size in stubs:          # size-only stand-ins: enough for "exists and is not tiny"
        p = dest / path
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(b"\0" * min(size, 65536))
    if want_text:
        proc = subprocess.run(["git", "-C", str(ROOT), "cat-file", "--batch"], input="".join(o + "\n" for _, o in want_text).encode(),
                              capture_output=True, check=True)
        buf, pos = proc.stdout, 0
        for path, _ in want_text:
            nl = buf.index(b"\n", pos)
            size = int(buf[pos:nl].split()[2])
            data = buf[nl + 1: nl + 1 + size]
            pos = nl + 1 + size + 1
            p = dest / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)


def run_gates(tree: Path) -> dict[str, str]:
    res = {}
    for gate, (script, cmd) in GATES.items():
        s = tree / script
        if not s.exists():
            res[gate] = "absent"
            continue
        try:
            r = subprocess.run([*cmd, str(s)], cwd=tree, capture_output=True, timeout=180)
            res[gate] = "pass" if r.returncode == 0 else "fail"
        except subprocess.TimeoutExpired:
            res[gate] = "harness_failed"
    return res


def replay(cs: list[dict], cache: dict) -> dict:
    need = {c["sha"] for c in cs} | {c["parent"] for c in cs if c["parent"]}
    todo = [s for s in need if s not in cache]
    if not todo:
        return cache
    work = Path(tempfile.mkdtemp(prefix="firebird-bench-"))
    try:
        for i, sha in enumerate(todo, 1):
            tree = work / "tree"
            build_tree(sha, tree)
            cache[sha] = run_gates(tree)
            print(f"  replay {i}/{len(todo)} {sha[:8]} {cache[sha]}", flush=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=0), encoding="utf-8")
    return cache


def gate_verdict(mine: str, parent: str) -> tuple[str, str]:
    """(outcome, reason) for one commit and one gate."""
    if mine in ("absent", "harness_failed") or not mine:
        return "skip", mine or "no result"
    if mine == "pass":
        return "pass", ""
    if parent == "pass":
        return "fail", "broke it: passed on the parent"
    return "excluded", "already red before this commit" if parent == "fail" else "parent not measured"


# --------------------------------------------------------------------------- hall runs
def hall_runs(model_of: dict[str, tuple[str, str]]) -> list[dict]:
    out = []
    for f in sorted((ROOT / "captures" / "ue").glob("*/bench.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        sha = d.get("commit") or ""
        model, agent = model_of.get(sha, ("unknown-commit", "unknown"))
        out.append({"run": f.parent.name, "sha": sha, "model": model, "agent": agent, "dirty": int(d.get("dirty_files") or 0),
                    "outcome": d.get("outcome"), "mode": d.get("mode"), "at": d.get("started"), "wall_s": d.get("wall_s"), "file": f})
    return out


# --------------------------------------------------------------------------- rows
def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def row(id_: str, ts: str, source: str, cohort: dict, model: str, agent: str, role: str, outcome: str,
        reason: str | None, ref: str, ref_bytes: bytes, wall_ms: int | None = None) -> dict:
    r = {"schema": "bench-index/v1", "id": id_, "ts": ts, "machine": MACHINE, "source": source, "cohort": cohort,
         "subject": {"model": model, "backend": agent, "effort": "", "harness": HARNESS}, "role": role, "outcome": outcome,
         "quality": None, "cost": {"unit": "quota", "charged": None, "basis": "unknown"}, "tokens": None, "wall_ms": wall_ms,
         "record_ref": ref, "record_sha256": sha256(ref_bytes), "synthetic": False}
    if outcome == "excluded":
        r["excluded_reason"] = reason
    return r


def build_rows(cs, gone, cache, halls) -> list[dict]:
    rows = []
    for c in cs:
        raw = git("cat-file", "commit", c["sha"], text=False)
        out = "fail" if c["sha"] in gone else "pass"
        rows.append(row(f"firebird-commit:{c['sha']}:{out}", c["at"], "firebird-commits",
                        {"task_class": "firebird-commit", "repo": "firebird-ue", "metric": "undone"},
                        c["model"], c["agent"], "builder", out, None, f"firebird-ue@{c['sha']}", raw))
        for gate in GATES:
            o, why = gate_verdict(cache.get(c["sha"], {}).get(gate, ""), cache.get(c["parent"], {}).get(gate, ""))
            if o == "skip":
                continue
            rows.append(row(f"firebird-gate:{c['sha']}:{gate}", c["at"], "anchor:firebird-gates",
                            {"suite": f"firebird-{gate}", "version": "replayed-at-commit"},
                            c["model"], c["agent"], "builder", o, why, f"firebird-ue@{c['sha']}", raw))
    for h in halls:
        o = h["outcome"] if h["outcome"] in ("pass", "fail") else "excluded"
        why = None
        if h["dirty"]:
            o, why = "excluded", f"code had {h['dirty']} edited files: not one commit's work"
        elif h["model"] == "unknown-commit":
            o, why = "excluded", "commit outside the scanned window"
        rows.append(row(f"firebird-hall:{h['run']}", h["at"] or "", "anchor:firebird-hall", {"suite": "firebird-hall", "version": h["mode"] or ""},
                        h["model"], h["agent"], "builder", o, why, f"firebird-ue:captures/ue/{h['run']}/bench.json",
                        h["file"].read_bytes(), (h["wall_s"] or 0) * 1000))
    return rows


def write_rows(rows: list[dict]) -> int:
    path = Path(os.environ.get("TE_BENCH_HOME") or Path.home() / ".te-bench") / "index" / "bench-index.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                seen.add(json.loads(line).get("id"))
            except ValueError:
                pass
    new = [r for r in rows if r["id"] not in seen]
    with path.open("a", encoding="utf-8") as fh:
        for r in new:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    if DRIVE.parent.exists():
        DRIVE.mkdir(parents=True, exist_ok=True)
        (DRIVE / f"{MACHINE}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return len(new)


# --------------------------------------------------------------------------- board
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def rate(k: int, n: int) -> str:
    if n == 0:
        return "UNMEASURED"
    lo, hi = wilson(k, n)
    s = f"{k}/{n} ({lo:.0%}-{hi:.0%})"
    return s + (" n too small" if n < 20 else "")


def board(cs, gone, cache, halls, days: int) -> str:
    by = defaultdict(list)
    for c in cs:
        by[c["model"]].append(c)
    gate_k, gate_n = defaultdict(int), defaultdict(int)
    gate_cases = []
    for c in cs:
        for gate in GATES:
            o, why = gate_verdict(cache.get(c["sha"], {}).get(gate, ""), cache.get(c["parent"], {}).get(gate, ""))
            if o in ("pass", "fail"):
                gate_n[c["model"]] += 1
                if o == "fail":
                    gate_k[c["model"]] += 1
                    gate_cases.append((c, gate))
    hall_k, hall_n, hall_x = defaultdict(int), defaultdict(int), defaultdict(int)
    for h in halls:
        if h["dirty"] or h["model"] == "unknown-commit" or h["outcome"] not in ("pass", "fail"):
            hall_x[h["model"] if not h["dirty"] else "edited code (no single commit)"] += 1
            continue
        hall_n[h["model"]] += 1
        hall_k[h["model"]] += h["outcome"] == "pass"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    L = [f"# Firebird bench board (generated: `python tools/bench/firebird_bench.py scan`)", "",
         f"Rebuilt {now} on {MACHINE}, last {days} days, {len(cs)} commits (merges left out). How each model's Firebird work holds up,",
         "measured from what the repo records. Rates are count/total with a 95% Wilson range; under 20 is \"n too small\";",
         "where ranges overlap the models are not distinguishable. No best-model claim is made here.", "",
         "| Model (agent) | Commits | Lines changed | Biggest commit | Undone later | Gates broken | Hall tests passed (clean tree) |",
         "|---|---|---|---|---|---|---|"]
    for model, items in sorted(by.items(), key=lambda kv: -len(kv[1])):
        agents = ", ".join(sorted({c["agent"] for c in items}))
        big = max(items, key=lambda c: c["lines"])
        k = sum(c["sha"] in gone for c in items)
        L.append(f"| {model} ({agents}) | {len(items)} | {sum(c['lines'] for c in items):,} | `{big['sha'][:7]}` {big['files']} files, {big['lines']:,} lines "
                 f"| {rate(k, len(items))} | {rate(gate_k[model], gate_n[model])} | {rate(hall_k[model], hall_n[model])} |")
    unrec = len(by.get("unrecorded", []))
    L += ["", f"**Unrecorded:** {unrec} of {len(cs)} commits say nothing about who made them. From 2026-12-20 `.githooks/commit-msg` refuses",
          "a commit without a `Made-By:` line (turn it on per checkout: `pwsh -File tools/install-git-hooks.ps1`).", "",
          "## Undone later", "", "| Commit | Model | What | Undone by | How found |", "|---|---|---|---|---|"]
    short = {c["sha"]: c for c in cs}
    for sha, g in sorted(gone.items(), key=lambda kv: short[kv[0]]["at"] if kv[0] in short else ""):
        c = short.get(sha)
        if c:
            L.append(f"| `{sha[:7]}` {c['at'][:10]} | {c['model']} | {c['subject'][:90]} | `{g['by'][:7]}` | {g['why']} |")
    if not gone:
        L.append("| none found | | | | |")
    L += ["", "## Gates broken (passed on the parent, failed on the commit)", "",
          "Replayed on every commit with the gate as it was at that commit. A gate that did not exist yet is not run.", ""]
    L += [f"- `{c['sha'][:7]}` {c['at'][:10]} {c['model']}: **{gate}** - {c['subject'][:100]}" for c, gate in gate_cases] or ["- none"]
    L += ["", "## Hall tests", "",
          f"{len(halls)} runs stamped by `tools/ue-hall-test.ps1` (stamping began 2026-12-20). A run with edited code tested work that",
          "belongs to no single commit, so it is counted here and left out of the rates: " +
          (", ".join(f"{k}: {v}" for k, v in sorted(hall_x.items())) or "none") + ".", "",
          "## How to read it", "",
          "- **Undone later**: a later commit reverted it, or named its hash while repairing it, or a reviewer recorded the case in",
          "  `tools/bench/undo-notes.json`. A repair that named no hash is missed unless a note records it.",
          "- **Gates broken**: `check-movement-lock.ps1` and `check_style_regression.py`, replayed on a text-only copy of each commit",
          "  (art files are size stubs). Blame only when the parent passed. Art that git ignores is taken from this",
          "  computer's disk and assumed present at every commit, so a missing ignored file is not blamed on anyone.",
          "- Rows go to the Bench Spine store `~/.te-bench/index/bench-index.jsonl` (sources `firebird-commits`,",
          "  `anchor:firebird-gates`, `anchor:firebird-hall`) and to TE Shared `Handoff/firebird-bench/<MACHINE>.jsonl`.",
          "- Not measured yet: whether a person enjoyed the change. Phoenix's playtest grades are the next join (Feed E)."]
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- main
def scan(days: int, do_replay: bool) -> None:
    notes = json.loads(NOTES.read_text(encoding="utf-8")) if NOTES.exists() else {}
    cs = commits(days)
    gone = undone(cs, notes)
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    if do_replay:
        cache = replay(cs, cache)
    model_of = {c["sha"]: (c["model"], c["agent"]) for c in cs}
    halls = hall_runs(model_of)
    rows = build_rows(cs, gone, cache, halls)
    added = write_rows(rows)
    BOARD.write_text(board(cs, gone, cache, halls, days), encoding="utf-8")
    print(f"FB_BENCH commits={len(cs)} undone={len(gone)} halls={len(halls)} rows={len(rows)} new_rows={added} board={BOARD}")


def selftest() -> None:
    assert who("x\n\nCo-Authored-By: Claude Opus 5.5 <n@a.com>") == ("claude-opus-5-5", "claude-code")
    assert who("x\n\nMade-By: gpt-6-sol (codex)") == ("gpt-6-sol", "codex")
    assert who("x\n\nMade-By: human (Phoenix)") == ("human", "Phoenix")
    assert who("Save everything") == ("unrecorded", "unknown")
    a = {"sha": "a" * 40, "at": "2026-12-01", "body": "add heroes"}
    b = {"sha": "b" * 40, "at": "2026-12-02", "body": "speeds back to 1.0: the list from aaaaaaa broke the lock"}
    c = {"sha": "c" * 40, "at": "2026-12-03", "body": "built on top of aaaaaaa"}
    assert set(undone([a, b, c], {})) == {"a" * 40}, "named and repaired"
    assert set(undone([a, c], {})) == set(), "naming without repair words is not an undo"
    assert set(undone([a, b], {"not_undone": ["aaaaaaa"]})) == set(), "a reviewer can clear a false match"
    assert gate_verdict("fail", "pass") == ("fail", "broke it: passed on the parent")
    assert gate_verdict("fail", "fail")[0] == "excluded" and gate_verdict("absent", "pass")[0] == "skip"
    assert rate(0, 0) == "UNMEASURED" and "n too small" in rate(1, 5) and "n too small" not in rate(5, 25)
    print("FB_BENCH selftest ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["scan"], default=None)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--no-replay", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    elif a.cmd == "scan":
        scan(a.days, not a.no_replay)
    else:
        ap.print_help()
