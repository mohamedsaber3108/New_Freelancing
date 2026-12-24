#!/usr/bin/env python3
"""Fail a PR that leaves the scope of its step.

Usage: python3 docs/usam-pack/tools/scope_check.py --step 2.1 [--base origin/main]
Checks changed files, PR size and new dependencies against tools/steps.json.
Exit code 0 = inside the scope, 1 = outside, 2 = the check could not run.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
MANIFESTS = re.compile(r"(^|/)(package\.json|requirements[^/]*\.txt|requirements/[^/]+\.txt|pyproject\.toml)$")


def git(*args):
    run = subprocess.run(["git", *args], capture_output=True, text=True)
    if run.returncode:
        print(f"cannot run git {' '.join(args)}: {run.stderr.strip()}")
        sys.exit(2)
    return run.stdout


def matches(path, pattern):
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-2])
    return path == pattern


def python_deps(text):
    names = set()
    for line in text.splitlines():
        found = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*(==|>=|~=|<=|<|>|@|$|#|;)", line)
        if found:
            names.add(found.group(1).lower().replace("_", "-"))
    return names


def node_deps(text):
    data = json.loads(text or "{}")
    groups = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")
    return {name.lower() for group in groups for name in data.get(group, {})}


def show(ref, path):
    run = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True)
    return run.stdout if run.returncode == 0 else ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", required=True)
    parser.add_argument("--base", default="origin/main")
    args = parser.parse_args()
    config = json.loads((HERE / "steps.json").read_text(encoding="utf-8"))
    step = config["steps"].get(args.step)
    if not step:
        print(f"unknown step {args.step}. Known: {', '.join(config['steps'])}")
        return 2
    allowed = step["allowed_paths"] + config["always_allowed"]
    start = git("merge-base", args.base, "HEAD").strip()
    problems, lines, files = [], 0, 0
    # --no-renames so a moved file is checked at its old and its new path.
    for row in git("diff", "--numstat", "--no-renames", "-z", start, "HEAD").split("\0"):
        if not row:
            continue
        added, removed, path = row.split("\t", 2)
        if not any(matches(path, p) for p in allowed):
            problems.append(f"outside the step: {path}")
        if path.startswith("docs/usam-pack/tools/"):
            problems.append(f"the limits themselves were changed, owner approval needed: {path}")
        if any(matches(path, p) for p in config["not_counted"]):
            continue
        files += 1
        lines += sum(int(n) for n in (added, removed) if n.isdigit())
        if MANIFESTS.search(path):
            read = node_deps if path.endswith("package.json") else python_deps
            for name in sorted(read(show("HEAD", path)) - read(show(start, path))):
                if name not in step["allowed_new_dependencies"]:
                    problems.append(f"new dependency not approved for this step: {name} ({path})")
    limit = config["max_changed_lines"]
    if lines > limit:
        problems.append(f"PR too large: {lines} changed lines, limit {limit}. Split it by task.")
    if files > config["max_files"]:
        problems.append(f"PR too wide: {files} files, limit {config['max_files']}. Split it by task.")
    print(f"step {args.step} ({step['spec']}): {files} files, {lines} lines")
    for problem in problems:
        print(f"FAIL {problem}")
    if not problems:
        print("OK inside the scope")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
