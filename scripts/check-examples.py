#!/usr/bin/env python3
"""Check that every Foundation code block in the skills and docs compiles.

The markdown the agent reads stays as is. Most blocks are fragments: a type
without a `main`, a function that uses a type defined in another block. A
per-block prelude and a generated `main` (added when the block has none) let a
fragment compile on its own. scripts/examples.json records a prelude or a skip
reason for each block that needs one, and guards against silent drift.

Each block is compiled independently with `foundationc check`, so two blocks may
reuse the same type name. With `--lint`, each block that compiles is also linted
under the Strict profile and any finding fails the check. Errors are reported
against the markdown line.

Stdlib only, Python 3.9+. Exit 1 on any error, 2 if foundationc is unavailable.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from _common import Problem, format_problem, foundationc_path, plural, rel
from concurrent.futures import ThreadPoolExecutor

HARNESS = Path("scripts") / "examples.json"
DOC_GLOBS = (
    "README.md",
    "CONTRIBUTING.md",
    "docs/*.md",
    "lints/*.md",
    "skills/*/SKILL.md",
    "skills/*/references/*.md",
    "examples/*.md",
    "examples/*.fn",
)
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([^`\s]*)")
CODE = "{code}"
DIAG_RE = re.compile(
    r"^(?P<path>.+?):(?P<line>\d+):(?P<col>\d+): "
    r"(?P<level>error|warning)\[(?P<code>[A-Z0-9]+)\]: (?P<message>.*)$"
)
MAIN_RE = re.compile(r"(?m)^\s*fn\s+main\s*\(")
DEFAULT_MAIN = "\nfn main() i32 {\n    0\n}"


@dataclass
class Block:
    path: str
    line: int  # line of the first code line in the markdown file
    index: int  # 1-based position among the file's foundation blocks
    code: str
    skip: Optional[str] = None
    prelude: str = ""
    template: str = CODE
    lines: Dict[int, Tuple[str, int]] = field(default_factory=dict)


def summary_line(problems: Sequence[Problem], checked: int, skipped: int) -> str:
    errors = sum(1 for p in problems if p.level == "error")
    return "%s, %d blocks compiled, %d skipped" % (plural(errors, "error"), checked, skipped)


def doc_files(root: Path) -> List[Path]:
    found = set()
    for pattern in DOC_GLOBS:
        for path in root.glob(pattern):
            if path.is_file() and "evals" not in path.parts:
                found.add(path)
    return sorted(found)


def find_blocks(root: Path, path: Path) -> Tuple[List[Block], List[Problem]]:
    """Return the ```foundation blocks in one markdown file."""
    blocks: List[Block] = []
    try:
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [], [Problem(rel(root, path), 1, "error", "invalid UTF-8: %s" % exc)]
    lines = raw.split("\n")
    fence: Optional[str] = None
    is_foundation = False
    start = 0
    body: List[str] = []
    for number, text in enumerate(lines, 1):
        match = FENCE_RE.match(text)
        if fence is None:
            if match:
                fence = match.group(2)
                lang = match.group(3).split(",")[0]
                is_foundation = lang in ("foundation", "fn")
                start = number + 1
                body = []
            continue
        if match and match.group(2).startswith(fence[0]) and len(match.group(2)) >= len(fence) and not match.group(3):
            if is_foundation:
                blocks.append(
                    Block(
                        path=rel(root, path),
                        line=start,
                        index=len(blocks) + 1,
                        code=textwrap.dedent("\n".join(body)),
                    )
                )
            fence = None
            continue
        body.append(text)
    return blocks, []


def full_example(root: Path, path: Path) -> Tuple[Block, List[Problem]]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return Block(path=rel(root, path), line=1, index=1, code="", skip="invalid UTF-8"), [
            Problem(rel(root, path), 1, "error", "invalid UTF-8: %s" % exc)
        ]
    return Block(
        path=rel(root, path),
        line=1,
        index=1,
        code=text,
        template=CODE,
    ), []


def as_text(value: Any) -> str:
    if isinstance(value, list):
        return "\n".join(str(v) for v in value)
    return str(value or "")


def first_code_line(code: str) -> str:
    for text in code.split("\n"):
        if text.strip():
            return text.strip()
    return ""


def apply_harness(
    root: Path, blocks: List[Block], harness: Dict[str, Any]
) -> List[Problem]:
    """Attach preludes, templates, and skips. Report harness drift."""
    problems: List[Problem] = []
    files = harness.get("files", {})
    by_path: Dict[str, List[Block]] = {}
    for block in blocks:
        by_path.setdefault(block.path, []).append(block)
    harness_path = HARNESS.as_posix()
    for path, entry in files.items():
        if path not in by_path:
            problems.append(
                Problem(harness_path, 1, "error", "%s: file has no Foundation blocks or does not exist" % path)
            )
            continue
        for key, spec in (entry.get("blocks") or {}).items():
            try:
                index = int(key)
            except ValueError:
                problems.append(Problem(harness_path, 1, "error", "%s: block key %r is not a number" % (path, key)))
                continue
            if index < 1 or index > len(by_path[path]):
                problems.append(
                    Problem(harness_path, 1, "error", "%s: no Foundation block #%d (file has %d)" % (path, index, len(by_path[path])))
                )
                continue
            block = by_path[path][index - 1]
            expected = (spec.get("first_line") or "").strip()
            actual = first_code_line(block.code)
            if expected != actual:
                problems.append(
                    Problem(
                        block.path,
                        block.line,
                        "error",
                        "Foundation block #%d does not match %s (expected first line %r, found %r); "
                        "blocks were added, moved, or edited, so update the harness" % (index, harness_path, expected, actual),
                    )
                )
                block.skip = "harness out of date"
                continue
            if "skip" in spec:
                reason = str(spec.get("skip") or "").strip()
                if not reason:
                    problems.append(Problem(block.path, block.line, "error", "Foundation block #%d: skip needs a reason" % index))
                block.skip = reason or "no reason"
                continue
            template = as_text(spec.get("template")) or CODE
            if CODE not in template:
                problems.append(
                    Problem(harness_path, 1, "error", "%s block #%d: template has no {code}" % (path, index))
                )
                template = CODE
            block.template = template
            if spec.get("prelude") is not None:
                block.prelude = as_text(spec.get("prelude"))
        prelude = as_text(entry.get("prelude"))
        for block in by_path[path]:
            if not block.prelude and prelude:
                block.prelude = prelude
    return problems


def render(block: Block, harness_label: str) -> str:
    """Build one file's source and record where each line came from."""
    out: List[str] = []
    origin: List[Tuple[str, int]] = []

    def add(text: str, where: Tuple[str, int]) -> None:
        for piece in text.split("\n"):
            out.append(piece)
            origin.append(where)

    if block.prelude:
        add(block.prelude.rstrip("\n"), (harness_label, 1))
    before, _, after = block.template.partition(CODE)
    if before:
        add(before.rstrip("\n"), (harness_label, 1))
    for offset, piece in enumerate(block.code.rstrip("\n").split("\n")):
        out.append(piece)
        origin.append((block.path, block.line + offset))
    if after:
        add(after.lstrip("\n"), (harness_label, 1))
    if not MAIN_RE.search(block.code):
        add(DEFAULT_MAIN.lstrip("\n"), (block.path, block.line))
    block.lines = {number: where for number, where in enumerate(origin, 1)}
    return "\n".join(out) + "\n"


def run_check(compiler: str, work: Path, block: Block, harness_label: str) -> Tuple[int, str, str]:
    source = work / "main.fn"
    source.write_text(render(block, harness_label), encoding="utf-8")
    try:
        result = subprocess.run(
            [compiler, "check", str(source)],
            cwd=work,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except OSError as exc:
        return 1, "", "cannot run %s: %s" % (compiler, exc)
    except subprocess.TimeoutExpired:
        return 1, "", "timeout running %s check" % compiler
    return result.returncode, result.stdout, result.stderr


def run_lint(compiler: str, work: Path) -> Tuple[int, str, str]:
    try:
        result = subprocess.run(
            [compiler, "lint", str(work / "main.fn"), "--profile", "strict"],
            cwd=work,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except OSError as exc:
        return 1, "", "cannot run %s: %s" % (compiler, exc)
    except subprocess.TimeoutExpired:
        return 1, "", "timeout running %s lint" % compiler
    return result.returncode, result.stdout, result.stderr


def map_errors(output: str, source: Path, block: Block) -> List[Problem]:
    """Turn foundationc diagnostics into problems at markdown lines."""
    problems: List[Problem] = []
    seen = set()
    for raw in output.splitlines():
        match = DIAG_RE.match(raw.strip())
        if not match:
            continue
        if Path(match.group("path")).resolve() != source.resolve():
            continue
        found = block.lines.get(int(match.group("line")), (block.path, block.line))
        text = "%s [%s]" % (match.group("message").strip(), match.group("code"))
        key = (found, text)
        if key in seen:
            continue
        seen.add(key)
        problems.append(Problem(found[0], found[1], match.group("level"), text))
    return problems


def check_repo(root: Path, compiler: str, lint: bool = False) -> Tuple[List[Problem], int, int]:
    """Return (problems, compiled block count, skipped block count)."""
    root = Path(root)
    harness, problems = load_harness(root)
    blocks: List[Block] = []
    full_paths = {p.resolve() for p in root.glob("examples/*.fn")}
    for path in doc_files(root):
        if path.resolve() in full_paths:
            block, found = full_example(root, path); blocks.append(block); problems.extend(found)
        else:
            found_blocks, found = find_blocks(root, path); blocks.extend(found_blocks); problems.extend(found)
    problems.extend(apply_harness(root, blocks, harness))
    to_check = [b for b in blocks if b.skip is None]
    skipped = len(blocks) - len(to_check)
    harness_label = HARNESS.as_posix()
    with tempfile.TemporaryDirectory(prefix="examples-check.") as tmp:
        for number, block in enumerate(to_check, 1):
            (Path(tmp) / ("case_%03d" % number)).mkdir()
        def check_one(number_block):
            number, block = number_block
            work = Path(tmp) / ("case_%03d" % number)
            status, stdout, stderr = run_check(compiler, work, block, harness_label)
            found = map_errors(stderr, work / "main.fn", block) or map_errors(stdout, work / "main.fn", block)
            if status != 0 and not found:
                found = [Problem(block.path, block.line, "error", "unrecognized foundationc output: " + (stderr.strip() or stdout.strip() or "foundationc check failed"))]
            if lint and status == 0:
                lint_status, lint_stdout, lint_stderr = run_lint(compiler, work)
                lint_found = map_errors(lint_stderr, work / "main.fn", block) or map_errors(
                    lint_stdout, work / "main.fn", block
                )
                for problem in lint_found:
                    found.append(Problem(problem.path, problem.line, "error", "lint: " + problem.message))
                if lint_status != 0 and not lint_found:
                    found.append(Problem(block.path, block.line, "error", "lint: unrecognized foundationc output: " + (lint_stderr.strip() or lint_stdout.strip() or "foundationc lint failed")))
            return found
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(check_one, enumerate(to_check, 1)))
        for found in results:
            problems.extend(found)
    return problems, len(to_check), skipped


def load_harness(root: Path) -> Tuple[Dict[str, Any], List[Problem]]:
    path = root / HARNESS
    if not path.exists():
        return {}, []
    try:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except UnicodeDecodeError as exc:
            return {}, [Problem(HARNESS.as_posix(), 1, "error", "invalid UTF-8: %s" % exc)]
    except ValueError as exc:
        return {}, [Problem(HARNESS.as_posix(), getattr(exc, "lineno", 1), "error", "invalid JSON: %s" % exc)]
    if not isinstance(data, dict):
        return {}, [Problem(HARNESS.as_posix(), 1, "error", "top level must be an object")]
    return data, []


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check that every Foundation code block in the skills and docs compiles."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        help="repository root (default: current directory)",
    )
    parser.add_argument(
        "--foundationc",
        default=None,
        help="foundationc executable (default: $FOUNDATIONC or PATH)",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="print findings as JSON",
    )
    parser.add_argument(
        "--lint",
        action="store_true",
        help="also lint every compiled block under the Strict profile; any finding fails",
    )
    args = parser.parse_args(argv)
    compiler = foundationc_path(args.foundationc)
    if compiler is None:
        sys.stderr.write("check-examples: foundationc not found; set FOUNDATIONC or pass --foundationc\n")
        return 2
    problems, checked, skipped = check_repo(Path(args.root), compiler, args.lint)
    errors = sum(1 for p in problems if p.level == "error")
    if args.as_json:
        json.dump(
            {
                "ok": errors == 0,
                "error_count": errors,
                "compiled": checked,
                "skipped": skipped,
                "summary": summary_line(problems, checked, skipped),
                "problems": [asdict(p) for p in problems],
            },
            sys.stdout,
            indent=2,
        )
        sys.stdout.write("\n")
    else:
        for problem in problems:
            sys.stdout.write(format_problem(problem) + "\n")
        sys.stdout.write(summary_line(problems, checked, skipped) + "\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
