"""Shared helpers for the validators. Imported by check-skill.py and check-examples.py."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence


@dataclass(frozen=True)
class Problem:
    path: str
    line: int
    level: str
    message: str


def rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def format_problem(problem: Problem) -> str:
    prefix = "warning: " if problem.level == "warning" else ""
    return "%s:%d: %s%s" % (problem.path, problem.line, prefix, problem.message)


def foundationc_path(explicit: Optional[str] = None) -> Optional[str]:
    for candidate in (explicit, os.environ.get("FOUNDATIONC"), shutil.which("foundationc")):
        if candidate and Path(candidate).is_file():
            return str(candidate)
        if candidate and shutil.which(candidate):
            return shutil.which(candidate)
    return None


def plural(count: int, word: str) -> str:
    return "%d %s%s" % (count, word, "" if count == 1 else "s")
