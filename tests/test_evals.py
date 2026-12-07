#!/usr/bin/env python3
"""Run each eval case against a reference solution.

The graders are `type: llm`, so this suite verifies the observable facts they
depend on: the reference package passes every tool, the source has the required
shape, each ported test maps to the original, and the review fixture really
produces the findings the review must cite.

Run from BeautifulFoundation/:

    FOUNDATIONC=... python3 -m unittest discover -s tests -v

Compiler-backed tests skip when no compiler is available.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "skills"
REFERENCE = ROOT / "tests" / "reference"


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


def foundationc():
    for candidate in (os.environ.get("FOUNDATIONC"), shutil.which("foundationc")):
        if candidate and Path(candidate).is_file():
            return candidate
        if candidate and shutil.which(candidate):
            return shutil.which(candidate)
    return None


def toolchain(test, cwd):
    compiler = foundationc()
    if not compiler:
        test.skipTest("foundationc not found; set FOUNDATIONC")
    result = run([compiler, "package", "resolve", "."], cwd)
    test.assertEqual(result.returncode, 0, result.stdout + result.stderr)
    for args in (
        ["package", "check", "."],
        ["lint", "."],
        ["format", "--check", "."],
        ["test", "."],
    ):
        result = run([compiler, *args], cwd)
        test.assertEqual(result.returncode, 0, " ".join(args) + "\n" + result.stdout + result.stderr)
    return compiler


class ParsePortEval(unittest.TestCase):
    def test_reference_solution_satisfies_the_graders(self):
        with tempfile.TemporaryDirectory(prefix="bf-parse-") as tmp:
            shutil.copytree(REFERENCE / "parse-port-range", tmp, dirs_exist_ok=True)
            toolchain(self, tmp)
            source = (Path(tmp) / "src" / "ports.fn").read_text(encoding="utf-8")
            tests = (Path(tmp) / "tests" / "ports_test.fn").read_text(encoding="utf-8")
            self.assertIn("Result<i32, PortError>", source)
            for variant in ("Missing", "NotNumeric", "OutOfRange(value i32)"):
                self.assertIn(variant, source)
            self.assertNotIn('panic("port out of range")', source)
            for boundary in ("1", "65535", "0", "65536"):
                self.assertIn(boundary, tests)
            self.assertEqual(tests.count('\ntest "'), 4)


class BoundedChannelSumEval(unittest.TestCase):
    def test_reference_solution_satisfies_the_graders(self):
        with tempfile.TemporaryDirectory(prefix="bf-channel-") as tmp:
            shutil.copytree(REFERENCE / "bounded-channel-sum", tmp, dirs_exist_ok=True)
            toolchain(self, tmp)
            source = (Path(tmp) / "src" / "pipeline.fn").read_text(encoding="utf-8")
            tests = (Path(tmp) / "tests" / "pipeline_test.fn").read_text(encoding="utf-8")
            self.assertIn("Result<i32, PipelineError>", source)
            for token in ("task fill", "task drain", "spawn ", "channel<i32>",
                          "concurrent.Cancellation", "$producer.wait()", "$consumer.wait()"):
                self.assertIn(token, source)
            for variant in ("Cancelled", "Channel"):
                self.assertIn(variant, source)
            self.assertNotIn("panic(", source)
            self.assertNotIn("async", source)
            self.assertNotIn("await", source)
            self.assertEqual(tests.count('\ntest "'), 3)
            self.assertIn("SumRange(5)", tests)
            self.assertIn("SumRange(0)", tests)
            self.assertIn("Cancelled:", tests)


class SemverLibraryApiEval(unittest.TestCase):
    def test_reference_solution_satisfies_the_graders(self):
        with tempfile.TemporaryDirectory(prefix="bf-version-") as tmp:
            shutil.copytree(REFERENCE / "semver-library-api", tmp, dirs_exist_ok=True)
            toolchain(self, tmp)
            source = (Path(tmp) / "src" / "version.fn").read_text(encoding="utf-8")
            tests = (Path(tmp) / "tests" / "version_test.fn").read_text(encoding="utf-8")
            self.assertIn("Result<Version, VersionError>", source)
            self.assertIn("fn Compare(left Version, right Version) i32", source)
            for field in ("major i32", "minor i32", "patch i32"):
                self.assertIn(field, source)
            for variant in ("Missing", "NotNumeric", "OutOfRange", "WrongPartCount"):
                self.assertIn(variant, source)
            self.assertNotIn("panic(", source)
            self.assertNotIn("Result<Version, String>", source)
            self.assertEqual(tests.count('\ntest "'), 12)
            for token in ('"1.2.3"', '"0.0.0"', '"2147483647.0.1"', ".Missing", ".NotNumeric",
                          ".OutOfRange", ".WrongPartCount", "Compare("):
                self.assertIn(token, tests)


class LogSummaryCliEval(unittest.TestCase):
    def test_reference_solution_satisfies_the_graders(self):
        compiler = foundationc()
        if not compiler:
            self.skipTest("foundationc not found; set FOUNDATIONC")
        with tempfile.TemporaryDirectory(prefix="bf-logsum-") as tmp:
            shutil.copytree(REFERENCE / "log-summary-cli", tmp, dirs_exist_ok=True)
            toolchain(self, tmp)

            source = (Path(tmp) / "src" / "logsum.fn").read_text(encoding="utf-8")
            tests = (Path(tmp) / "tests" / "logsum_test.fn").read_text(encoding="utf-8")
            self.assertIn("fn main(args [String]) i32", source)
            self.assertIn("fs.ReadTextSync", source)
            self.assertIn("text.Copy(args[0])", source)
            self.assertIn("cannot read file: ", source)
            self.assertIn("fn Count(source String) Counts", source)
            self.assertNotIn("panic(", source)
            self.assertEqual(tests.count('\ntest "'), 4)

            binary = Path(tmp) / "logsum"
            build = run([compiler, "build", ".", "-o", str(binary)], tmp)
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)

            sample = Path(tmp) / "sample.log"
            sample.write_text(
                "INFO first\nERROR bad\nWARN careful\nINFO second\n"
                "ERROR worse\ngarbage line\nERROR worst\n\n",
                encoding="utf-8",
            )
            ok = run([str(binary), "sample.log"], tmp)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertEqual(
                ok.stdout,
                "ERROR 3\nINFO 2\nWARN 1\ntotal 6\nskipped 2\n",
            )

            missing = run([str(binary), "does-not-exist.log"], tmp)
            self.assertEqual(missing.returncode, 1, missing.stdout + missing.stderr)
            self.assertIn("does-not-exist.log", missing.stdout)

            usage = run([str(binary)], tmp)
            self.assertEqual(usage.returncode, 2, usage.stdout + usage.stderr)
            self.assertIn("usage", usage.stdout)


class RefactorInventoryEval(unittest.TestCase):
    def test_reference_solution_satisfies_the_graders(self):
        compiler = foundationc()
        if not compiler:
            self.skipTest("foundationc not found; set FOUNDATIONC")

        case = CASES / "foundation-best-practices" / "evals" / "refactor-inventory-module"
        with tempfile.TemporaryDirectory(prefix="bf-refactor-") as tmp:
            result = run(["bash", str(case / "place-files.sh")], tmp)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            toolchain(self, tmp)

            fixture_source = (Path(tmp) / "src" / "inventory.fn").read_text(encoding="utf-8")
            fixture_tests = Path(tmp) / "tests" / "inventory_test.fn"
            before = hashlib.sha256(fixture_tests.read_bytes()).hexdigest()
            self.assertEqual(fixture_source.count("if quantity <= 0"), 2)
            self.assertEqual(fixture_source.count("if next > 1000"), 2)
            self.assertNotIn("fn validateQuantity", fixture_source)

            shutil.copyfile(
                REFERENCE / "refactor-inventory-module" / "src" / "inventory.fn",
                Path(tmp) / "src" / "inventory.fn",
            )
            toolchain(self, tmp)

            source = (Path(tmp) / "src" / "inventory.fn").read_text(encoding="utf-8")
            tests = (Path(tmp) / "tests" / "inventory_test.fn").read_text(encoding="utf-8")
            notes = (REFERENCE / "refactor-inventory-module" / "REFACTOR.md").read_text(encoding="utf-8")

            self.assertIn("fn validateQuantity", source)
            self.assertIn("fn clampCapacity", source)
            self.assertIn("fn settle", source)
            self.assertGreaterEqual(source.count("validateQuantity("), 3)
            self.assertGreaterEqual(source.count("settle("), 3)
            self.assertGreaterEqual(source.count("clampCapacity("), 2)
            self.assertIn("fn ApplySale", source)
            self.assertIn("fn ApplyRestock", source)
            self.assertNotIn("unsafe", source)

            after = hashlib.sha256(fixture_tests.read_bytes()).hexdigest()
            self.assertEqual(before, after, "tests/ must be unchanged")
            self.assertEqual(
                tests,
                (REFERENCE / "refactor-inventory-module" / "tests" / "inventory_test.fn").read_text(
                    encoding="utf-8"
                ),
            )
            self.assertEqual(tests.count('\ntest "'), 6)
            for token in ("validateQuantity", "settle", "clampCapacity", "unchanged"):
                self.assertIn(token, notes)


class PortCConfigEval(unittest.TestCase):
    def test_reference_solution_satisfies_the_graders(self):
        case = CASES / "foundation-port" / "evals" / "port-c-config-parser"
        with tempfile.TemporaryDirectory(prefix="bf-c-config-") as tmp:
            result = run(["bash", str(case / "place-files.sh")], tmp)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            shutil.copytree(REFERENCE / "port-c-config-parser", tmp, dirs_exist_ok=True)
            toolchain(self, tmp)

            source = (Path(tmp) / "src" / "config.fn").read_text(encoding="utf-8")
            tests = (Path(tmp) / "tests" / "config_test.fn").read_text(encoding="utf-8")
            notes = (Path(tmp) / "PORTING.md").read_text(encoding="utf-8")

            self.assertIn("Result<Config, ConfigError>", source)
            for variant in ("UnknownKey", "InvalidValue"):
                self.assertIn(variant, source)
            self.assertIn("import std.parse", source)
            self.assertIn("import std.text", source)
            for banned in ("unsafe", "*const", "extern c"):
                self.assertNotIn(banned, source)
            self.assertNotIn("panic(", source)

            original = (Path(tmp) / "test_config.c").read_text(encoding="utf-8")
            self.assertIn("config_parse", original)
            self.assertEqual(tests.count('\ntest "'), 12)
            for name in ("empty text uses the defaults", "a single key overrides its default",
                         "all keys override together", "a later duplicate wins",
                         "an unknown key is rejected", "width zero is rejected",
                         "height above the limit is rejected", "a non-numeric value is rejected",
                         "verbose outside zero and one is rejected",
                         "a missing equals sign is rejected", "an empty key is rejected",
                         "an empty value is rejected"):
                self.assertIn(name, tests)
            self.assertIn("Deliberate differences", notes)
            self.assertIn("config_parse", notes)


class PortSlugEval(unittest.TestCase):
    def test_reference_solution_satisfies_the_graders(self):
        case = CASES / "foundation-port" / "evals" / "port-python-slugify"
        with tempfile.TemporaryDirectory(prefix="bf-slug-") as tmp:
            result = run(["bash", str(case / "place-files.sh")], tmp)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            shutil.copytree(REFERENCE / "port-python-slugify", tmp, dirs_exist_ok=True)
            toolchain(self, tmp)

            source = (Path(tmp) / "src" / "slug.fn").read_text(encoding="utf-8")
            tests = (Path(tmp) / "tests" / "slug_test.fn").read_text(encoding="utf-8")
            notes = (Path(tmp) / "PORTING.md").read_text(encoding="utf-8")
            self.assertIn("import std.text", source)
            self.assertIn("Builder", source)
            self.assertNotIn("unsafe", source)
            self.assertNotIn("*const", source)

            original = (Path(tmp) / "test_slugify.py").read_text(encoding="utf-8")
            names = [line.split("(")[0][5:] for line in original.splitlines() if line.startswith("def test_")]
            self.assertEqual(len(names), 6)
            for name in names:
                self.assertIn(name, notes)
            self.assertEqual(tests.count("\ntest \""), len(names))
            self.assertIn("Deliberate differences", notes)


class ReviewPortsEval(unittest.TestCase):
    def test_fixture_produces_the_required_findings(self):
        compiler = foundationc()
        if not compiler:
            self.skipTest("foundationc not found; set FOUNDATIONC")

        case = CASES / "foundation-review" / "evals" / "review-ports"
        with tempfile.TemporaryDirectory(prefix="bf-review-") as tmp:
            shutil.copytree(case / "files", tmp, dirs_exist_ok=True)
            source = Path(tmp) / "src" / "main.fn"
            before = hashlib.sha256(source.read_bytes()).hexdigest()

            lint = run([compiler, "lint", "."], tmp)
            self.assertEqual(lint.returncode, 1, lint.stdout + lint.stderr)
            self.assertIn("FCS2001", lint.stderr)
            self.assertIn("FCS4001", lint.stderr)
            self.assertIn("src/main.fn:46", lint.stderr)

            check = run([compiler, "check", "."], tmp)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

            review = (REFERENCE / "review-ports" / "REVIEW.md").read_text(encoding="utf-8")
            for section in ("## Must fix", "## Should fix", "## Consider", "## What's already good"):
                self.assertIn(section, review)
            for token in (
                "src/main.fn:46",
                "FCS4001",
                "Result<i32, String>",
                "invalid port",
                "PortError",
                "panic(\"port out of range\")",
                "OutOfRange",
                "verbose bool",
                "not an FCS finding",
                "text += ",
                "Builder",
                "Finish",
                "FCS2001",
                "package-private",
                "not modified",
            ):
                self.assertIn(token, review)
            self.assertGreaterEqual(review.count("src/main.fn:"), 6)

            after = hashlib.sha256(source.read_bytes()).hexdigest()
            self.assertEqual(before, after, "the review must not modify the source")


if __name__ == "__main__":
    unittest.main(verbosity=2)
