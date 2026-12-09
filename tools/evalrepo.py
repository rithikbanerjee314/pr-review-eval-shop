"""Build, verify and describe the PR branches of this evaluation repository.

Commands (run from the repository root, on a clean `main`):

  python tools/evalrepo.py oracles   write oracles/*.py from the definitions
  python tools/evalrepo.py build     create one branch per PR from main
  python tools/evalrepo.py verify    check every label against real test runs
  python tools/evalrepo.py dataset OUT.json   write the ground-truth manifest

The reviewer under test only ever sees the PR branch diff, title and body.
Labels, oracles and this script are for the evaluators.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prdefs_a import PRS_A  # noqa: E402
from prdefs_b import PRS_B  # noqa: E402

from prdefs_extra import EXTRA  # noqa: E402

PRS = sorted(PRS_A + PRS_B, key=lambda p: p["id"])
for _pr in PRS:
    _pr["edits"] = list(_pr["edits"]) + EXTRA.get(_pr["id"], [])
ROOT = Path(__file__).resolve().parent.parent
PY = os.environ.get("PYTHON", sys.executable)
GIT_ENV = {
    "GIT_AUTHOR_NAME": "Eval Author",
    "GIT_AUTHOR_EMAIL": "eval-author@example.invalid",
    "GIT_COMMITTER_NAME": "Eval Author",
    "GIT_COMMITTER_EMAIL": "eval-author@example.invalid",
    "GIT_AUTHOR_DATE": "2026-12-09T12:00:00+00:00",
    "GIT_COMMITTER_DATE": "2026-12-09T12:00:00+00:00",
}

CONFTEST = '''import pytest

from shop import db


@pytest.fixture
def conn():
    connection = db.connect()
    yield connection
    connection.close()
'''


def git(*args, cwd=ROOT, check=True):
    env = {**os.environ, **GIT_ENV}
    out = subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=check, capture_output=True, text=True
    )
    return out.stdout.strip()


def replace_once(text: str, old: str, new: str, where: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{where}: expected exactly one match, found {count}:\n{old!r}")
    return text.replace(old, new)


def head_files(pr: dict) -> dict[str, str]:
    """Contents of every file the PR touches, after applying its edits to main."""
    files: dict[str, str] = {}
    for i, (path, old, new) in enumerate(pr["edits"]):
        if old is None:
            if path in files or (ROOT / path).exists():
                raise SystemExit(f"{pr['id']}: {path} already exists")
            files[path] = new
            continue
        if path not in files:
            files[path] = git("show", f"main:{path}")
            if not files[path].endswith("\n"):
                files[path] += "\n"
        files[path] = replace_once(files[path], old, new, f"{pr['id']} edit {i} ({path})")
    return files


def fix_files(pr: dict, files: dict[str, str]) -> dict[str, str]:
    """Apply the gold fix on top of the head files."""
    fixed = dict(files)

    def current(path):
        if path not in fixed:
            fixed[path] = git("show", f"main:{path}")
        return fixed[path]

    for idx in sorted(pr.get("fix_revert", []), reverse=True):
        path, old, new = pr["edits"][idx]
        fixed[path] = replace_once(current(path), new, old, f"{pr['id']} revert {idx}")
    for path, bad, good in pr.get("fix", []):
        fixed[path] = replace_once(current(path), bad, good, f"{pr['id']} fix {path}")
    return fixed


def write_tree(base: Path, files: dict[str, str]) -> None:
    for path, content in files.items():
        target = base / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, newline="\n")


def cmd_oracles() -> None:
    out = ROOT / "oracles"
    out.mkdir(exist_ok=True)
    (out / "conftest.py").write_text(CONFTEST, newline="\n")
    for pr in PRS:
        name = pr["id"].replace("-", "_")
        (out / f"test_{name}.py").write_text(pr["oracle"], newline="\n")
    print(f"wrote {len(PRS)} oracles")


def cmd_build() -> None:
    if git("status", "--porcelain"):
        raise SystemExit("working tree must be clean; commit oracles on main first")
    main_sha = git("rev-parse", "main")
    for pr in PRS:
        git("checkout", "-q", "-B", pr["branch"], main_sha)
        write_tree(ROOT, head_files(pr))
        git("add", "-A")
        git("commit", "-q", "-m", pr["title"] + "\n\n" + pr["body"])
        print(pr["id"], pr["branch"], git("rev-parse", "--short", "HEAD"))
    git("checkout", "-q", "main")


def run_pytest(tree: Path, *paths: str) -> bool:
    proc = subprocess.run(
        [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths],
        cwd=tree,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def with_tree(branch: str, files: dict[str, str] | None, fn):
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "wt"
        git("worktree", "add", "-q", "--detach", str(tree), branch)
        try:
            if files:
                write_tree(tree, files)
            return fn(tree)
        finally:
            git("worktree", "remove", "--force", str(tree))


def locate(content: str, snippet: str) -> tuple[int, int]:
    if content.count(snippet) != 1:
        raise SystemExit(f"snippet not unique/found: {snippet!r}")
    start = content.index(snippet)
    line_start = content.count("\n", 0, start) + 1
    return line_start, line_start + snippet.count("\n")


def cmd_verify() -> None:
    problems = []
    if not run_pytest(ROOT, "tests"):
        problems.append("main: tests/ fail")
    for pr in PRS:
        oracle = f"oracles/test_{pr['id'].replace('-', '_')}.py"
        files = head_files(pr)
        for bug in pr["bugs"]:
            locate(files[bug["path"]], bug["snippet"])
        tests_ok = with_tree(pr["branch"], None, lambda t: run_pytest(t, "tests"))
        oracle_ok = with_tree(pr["branch"], None, lambda t: run_pytest(t, oracle))
        buggy = pr["label"] == "buggy"
        status = [pr["id"], pr["category"], f"tests={'pass' if tests_ok else 'FAIL'}",
                  f"oracle={'pass' if oracle_ok else 'fail'}"]
        if not tests_ok:
            problems.append(f"{pr['id']}: existing tests fail on the PR head")
        if buggy and oracle_ok:
            problems.append(f"{pr['id']}: oracle passes on the buggy head")
        if not buggy and not oracle_ok:
            problems.append(f"{pr['id']}: oracle fails on a clean head")
        if buggy:
            fixed = fix_files(pr, files)
            fix_tests = with_tree(pr["branch"], fixed, lambda t: run_pytest(t, "tests"))
            fix_oracle = with_tree(pr["branch"], fixed, lambda t: run_pytest(t, oracle))
            status += [f"fixed-tests={'pass' if fix_tests else 'FAIL'}",
                       f"fixed-oracle={'pass' if fix_oracle else 'FAIL'}"]
            if not fix_tests:
                problems.append(f"{pr['id']}: tests fail after the gold fix")
            if not fix_oracle:
                problems.append(f"{pr['id']}: oracle still fails after the gold fix")
        print("  ".join(status))
    sizes = sorted(pr_size(pr) for pr in PRS)
    median = sizes[len(sizes) // 2]
    print(f"changed .py+test lines per PR: min {sizes[0]}, median {median}, max {sizes[-1]}")
    small = sum(1 for s in sizes if s < 10)
    if small:
        print(f"note: {small} PRs change fewer than 10 lines (spec FR-19 says 10 to 500)")
    if sizes[0] < 3 or sizes[-1] > 500 or median > 150:
        problems.append("PR sizes outside 3..500 lines or median > 150")
    if problems:
        print("\nPROBLEMS:")
        print("\n".join(" - " + p for p in problems))
        raise SystemExit(1)
    print("\nall labels verified")


def pr_size(pr: dict) -> int:
    out = git("diff", "--numstat", f"main...{pr['branch']}")
    total = 0
    for line in out.splitlines():
        added, deleted, _ = line.split("\t")
        total += int(added) + int(deleted)
    return total


def cmd_dataset(out_path: str) -> None:
    main_sha = git("rev-parse", "main")
    entries = []
    toggle = 0
    by_cat = sorted(PRS, key=lambda p: (p["category"], p["id"]))
    split = {}
    for pr in by_cat:
        split[pr["id"]] = "fit" if toggle % 2 == 0 else "heldout"
        toggle += 1
    for pr in PRS:
        files = head_files(pr)
        bugs = []
        for bug in pr["bugs"]:
            start, end = locate(files[bug["path"]], bug["snippet"])
            bugs.append(
                {
                    "file": bug["path"],
                    "line_start": start,
                    "line_end": end,
                    "root_cause": bug["root_cause"],
                    "outside_diff": bug.get("outside_diff", []),
                }
            )
        numstat = git("diff", "--numstat", f"main...{pr['branch']}")
        changed = [ln.split("\t")[2] for ln in numstat.splitlines()]
        entries.append(
            {
                "id": pr["id"],
                "branch": pr["branch"],
                "pr_number": None,
                "title": pr["title"],
                "label": pr["label"],
                "category": pr["category"],
                "subcategory": pr["subcategory"],
                "security_relevant": pr["category"] == "security"
                or pr["subcategory"].startswith("sql-injection"),
                "base_sha": main_sha,
                "head_sha": git("rev-parse", pr["branch"]),
                "changed_files": changed,
                "changed_lines": pr_size(pr),
                "bugs": bugs,
                "oracle": f"oracles/test_{pr['id'].replace('-', '_')}.py",
                "split": split[pr["id"]],
            }
        )
    manifest = {
        "repo": None,
        "description": "20 planted-defect PRs for the multi-agent PR reviewer evaluation.",
        "base_branch": "main",
        "counts": {
            "total": len(entries),
            "buggy": sum(e["label"] == "buggy" for e in entries),
            "clean": sum(e["label"] == "clean" for e in entries),
            "planted_bugs": sum(len(e["bugs"]) for e in entries),
        },
        "prs": entries,
    }
    Path(out_path).write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {out_path}: {manifest['counts']}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "oracles":
        cmd_oracles()
    elif command == "build":
        cmd_build()
    elif command == "verify":
        cmd_verify()
    elif command == "dataset" and len(sys.argv) == 3:
        cmd_dataset(sys.argv[2])
    else:
        raise SystemExit(__doc__)
