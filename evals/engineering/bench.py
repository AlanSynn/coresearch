"""Prepare identical fresh worktrees and score sealed patches without model access."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BASE = "9982d2155819101dac930f4052cfbbe51228a20e"
LOCAL_BASE = "802313c4f561dabaffe1ef20c9a409d9602dc62b"
BASE_TREE = "cb07e9ed08f725585cd768a61038aebc76561a45"
TASKS = ("idle-run", "resumed-usage")


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *map(str, args)], capture_output=True, check=True).stdout


def base_commit(repository):
    for commit in (BASE, LOCAL_BASE):
        resolved = subprocess.run(["git", "-C", str(repository), "rev-parse", "--verify",
                                   commit + "^{tree}"], capture_output=True)
        if resolved.returncode == 0 and resolved.stdout.decode().strip() == BASE_TREE:
            return commit
    raise ValueError(f"the checkout needs the frozen source tree {BASE_TREE}")


def prepare(directory):
    commit = base_commit(REPO)
    directory.mkdir(parents=True, exist_ok=False)
    git(directory, "init", "-q")
    git(directory, "fetch", "-q", "--no-tags", "--depth=1", REPO, commit)
    git(directory, "-c", "advice.detachedHead=false", "checkout", "-q", "--detach", commit)
    (directory / ".git/FETCH_HEAD").unlink()


def prompt(task, workspace):
    issue = (HERE / "tasks" / (task + ".txt")).read_text(encoding="utf-8").strip()
    frame = (HERE / "tasks/frame.txt").read_text(encoding="utf-8")
    return frame.format(workspace=workspace.resolve(), issue=issue).rstrip("\n")


def seal(workspace, destination):
    names = git(workspace, "ls-files", "--others", "--exclude-standard", "-z").split(b"\x00")
    untracked = [os.fsdecode(name) for name in names if name]
    if untracked:
        git(workspace, "--literal-pathspecs", "add", "-N", "--", *untracked)
    patch = git(workspace, "diff", "--binary", "--no-ext-diff", "--no-textconv", base_commit(workspace), "--")
    with destination.open("xb") as output:
        output.write(patch)
    return {"bytes": len(patch), "sha256": hashlib.sha256(patch).hexdigest()}


def grade(task, patch):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        checkout = base / "replay"
        prepare(checkout)
        payload = patch.read_bytes() if patch else b""
        if payload:
            git(checkout, "apply", "--binary", "--whitespace=nowarn", patch.resolve())
        # Always grade against the original visible regressions, even if the submitted
        # patch updates a test. Worker tests remain available in the verbatim patch.
        if (checkout / "tests").exists():
            (checkout / "tests").rename(base / "submitted_tests")
        commit = base_commit(checkout)
        git(checkout, "restore", "--source", commit, "--worktree", "--", "tests")
        # The host's default temporary directory may itself be inside a Git worktree.
        # Some baseline tests intentionally exercise directories outside any repository.
        tmp_tests = base / "test-tmp"
        tmp_tests.mkdir()
        test_env = {**os.environ, "TMPDIR": str(tmp_tests), "GIT_CEILING_DIRECTORIES": str(base)}
        syntax_errors = []
        for source in sorted((checkout / "core").glob("*.py")):
            try:
                compile(source.read_bytes(), str(source.relative_to(checkout)), "exec")
            except SyntaxError as error:
                syntax_errors.append(str(error))
        hidden = subprocess.run([sys.executable, "-I", "-B", str(HERE / "grade.py"), task, str(checkout)],
                                cwd=checkout, env=test_env, text=True, capture_output=True, timeout=120)
        suite = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                               cwd=checkout, env=test_env, text=True, capture_output=True, timeout=150)
        details = json.loads(hidden.stdout) if hidden.stdout.strip() else {}
        count = re.search(r"Ran (\d+) tests?", suite.stderr)
        return {"task": task, "base": BASE, "checked_out_commit": commit, "base_tree": BASE_TREE,
                "patch_sha256": hashlib.sha256(payload).hexdigest(),
                "accepted": hidden.returncode == suite.returncode == 0 and not syntax_errors,
                "syntax_errors": syntax_errors, "hidden": details,
                "hidden_error": hidden.stderr.strip() or None,
                "regressions": {"passed": suite.returncode == 0, "tests": int(count[1]) if count else None,
                                "failure": suite.stderr[-6000:] if suite.returncode else None}}


def verify():
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    if (manifest["base"], manifest["local_base"], manifest["base_tree"]) != (BASE, LOCAL_BASE, BASE_TREE):
        raise ValueError("frozen base differs")
    for relative, digest in manifest["sha256"].items():
        if hashlib.sha256((HERE / relative).read_bytes()).hexdigest() != digest:
            raise ValueError(f"frozen file differs: {relative}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="action", required=True)
    command.add_parser("verify")
    create = command.add_parser("prepare")
    create.add_argument("workspace", type=Path)
    frame = command.add_parser("prompt")
    frame.add_argument("task", choices=TASKS)
    frame.add_argument("workspace", type=Path)
    save = command.add_parser("seal")
    save.add_argument("workspace", type=Path)
    save.add_argument("patch", type=Path)
    score = command.add_parser("grade")
    score.add_argument("task", choices=TASKS)
    score.add_argument("patch", nargs="?", type=Path)
    args = parser.parse_args()
    verify()
    if args.action == "prepare":
        prepare(args.workspace)
    elif args.action == "prompt":
        sys.stdout.write(prompt(args.task, args.workspace))
    elif args.action == "seal":
        print(json.dumps(seal(args.workspace, args.patch)))
    elif args.action == "grade":
        result = grade(args.task, args.patch)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(not result["accepted"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
