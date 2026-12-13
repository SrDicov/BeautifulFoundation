#!/usr/bin/env python3
"""Regression tests for the BeautifulFoundation validators and plugin manifests.

Run from BeautifulFoundation/:

    python3 -m unittest discover -s tests -v

Compiler-backed tests read FOUNDATIONC or PATH; they skip when no compiler is
available. Negative tests copy the tree beside the repository so the README's
`../docs` links still resolve.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from _common import foundationc_path as foundationc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PARENT = ROOT.parent
SKILL = ROOT / "scripts" / "check-skill.py"
EXAMPLES = ROOT / "scripts" / "check-examples.py"
LINTS = ROOT / "scripts" / "check-lints.sh"


def run(args, cwd=ROOT, env=None):
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(args, cwd=cwd, env=merged, capture_output=True, text=True, timeout=300)




class Workspace:
    """A disposable copy of the tree, beside the repository for relative links."""

    def __enter__(self):
        self.path = Path(tempfile.mkdtemp(prefix=".bf-test-", dir=str(PARENT)))
        target = self.path / "BeautifulFoundation"
        shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
        return target

    def __exit__(self, *exc):
        shutil.rmtree(self.path, ignore_errors=True)


class ManifestInstallTests(unittest.TestCase):
    def load(self, relative):
        return json.loads((ROOT / relative).read_text(encoding="utf-8"))

    def test_claude_plugin_and_marketplace_agree(self):
        plugin = self.load(".claude-plugin/plugin.json")
        market = self.load(".claude-plugin/marketplace.json")
        self.assertEqual(plugin["name"], market["name"])
        self.assertEqual(len(market["plugins"]), 1)
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual(entry["source"], "./")
        self.assertTrue((ROOT / entry["source"]).resolve().is_dir())

    def test_agents_marketplace_resolves_to_this_plugin(self):
        plugin = self.load(".claude-plugin/plugin.json")
        market = self.load(".agents/plugins/marketplace.json")
        self.assertEqual(market["name"], plugin["name"])
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        source = entry["source"]
        self.assertEqual(source["source"], "local")
        self.assertTrue((ROOT / source["path"]).resolve().is_dir())
        self.assertTrue((ROOT / source["path"] / ".claude-plugin" / "plugin.json").is_file())

    def test_every_skill_directory_is_discoverable(self):
        plugin = self.load(".claude-plugin/plugin.json")
        skills = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skills), 3)
        for skill in skills:
            text = (skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("name: %s" % skill.name, text, skill)
            self.assertTrue(text.startswith("---\n"), skill)
        self.assertTrue(plugin["name"])
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")


class BeautifulRustMappingTests(unittest.TestCase):
    """Keep docs/beautifulrust-mapping.md in step with the vendored Rust package."""

    def test_mapping_names_every_skill_reference_and_eval(self):
        rust = PARENT / "BeautifulRust"
        if not rust.is_dir():
            self.skipTest("BeautifulRust is not present beside this repository")
        mapping = (ROOT / "docs" / "beautifulrust-mapping.md").read_text(encoding="utf-8")

        for skill in (rust / "skills").iterdir():
            if (skill / "SKILL.md").is_file():
                self.assertIn(skill.name, mapping, "skill %s is not mapped" % skill.name)
                for reference in (skill / "references").glob("*.md"):
                    self.assertIn(reference.name, mapping, "reference %s is not mapped" % reference.name)
                for case in (skill / "evals").iterdir():
                    if (case / "case.yaml").is_file():
                        self.assertIn(case.name, mapping, "eval %s is not mapped" % case.name)

        for component in (".claude-plugin", ".agents", ".github", "assets", "benchmarks",
                          "docs", "examples", "lints", "mcp", "scripts", "tests"):
            self.assertIn(component, mapping, "component %s is not mapped" % component)


class CheckSkillTests(unittest.TestCase):
    def test_clean_tree_passes(self):
        result = run([sys.executable, str(SKILL), str(ROOT)])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("0 errors", result.stdout)

    def test_broken_reference_fails(self):
        with Workspace() as tree:
            skill = tree / "skills" / "foundation-best-practices" / "SKILL.md"
            skill.write_text(
                skill.read_text(encoding="utf-8").replace(
                    "`references/errors.md`", "`references/missing.md`"
                ),
                encoding="utf-8",
            )
            result = run([sys.executable, str(tree / "scripts" / "check-skill.py"), str(tree)])
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("references/missing.md", result.stdout)


class CheckSkillExtraTests(unittest.TestCase):
    def test_duplicate_flow_key_fails(self):
        with Workspace() as tree:
            skill = tree / "skills" / "foundation-best-practices" / "SKILL.md"
            skill.write_text(
                skill.read_text(encoding="utf-8").replace(
                    "name: foundation-best-practices", "name: {name: a, name: b}"
                ),
                encoding="utf-8",
            )
            result = run([sys.executable, str(tree / "scripts" / "check-skill.py"), str(tree)])
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("duplicate key", result.stdout)

    def test_broken_agents_marketplace_fails(self):
        with Workspace() as tree:
            market = tree / ".agents" / "plugins" / "marketplace.json"
            data = json.loads(market.read_text(encoding="utf-8"))
            data["plugins"][0]["source"]["path"] = "./missing"
            market.write_text(json.dumps(data, indent=2), encoding="utf-8")
            result = run([sys.executable, str(tree / "scripts" / "check-skill.py"), str(tree)])
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("does not resolve", result.stdout)

    def test_huge_integer_scalar_is_a_typed_error_not_a_crash(self):
        with Workspace() as tree:
            skill = tree / "skills" / "foundation-review" / "SKILL.md"
            skill.write_text(
                "---\nname: " + "9" * 5000 + "\ndescription: x\n---\nbody\n",
                encoding="utf-8",
            )
            result = run([sys.executable, str(tree / "scripts" / "check-skill.py"), str(tree)])
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("SKILL.md", result.stdout)

    def test_invalid_utf8_is_a_typed_error_not_a_crash(self):
        with Workspace() as tree:
            skill = tree / "skills" / "foundation-review" / "SKILL.md"
            data = bytearray(skill.read_bytes())
            data[143] = 0xA7
            skill.write_bytes(bytes(data))
            result = run([sys.executable, str(tree / "scripts" / "check-skill.py"), str(tree)])
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("invalid UTF-8", result.stdout)

    def test_oversized_skill_body_fails(self):
        with Workspace() as tree:
            skill = tree / "skills" / "foundation-review" / "SKILL.md"
            skill.write_text(
                skill.read_text(encoding="utf-8") + "\n" + ("x" * 20000),
                encoding="utf-8",
            )
            result = run([sys.executable, str(tree / "scripts" / "check-skill.py"), str(tree)])
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("24000", result.stdout)


class CheckExamplesTests(unittest.TestCase):
    def setUp(self):
        self.compiler = foundationc()
        if not self.compiler:
            self.skipTest("foundationc not found; set FOUNDATIONC")

    def test_clean_tree_passes(self):
        result = run(
            [sys.executable, str(EXAMPLES), str(ROOT), "--foundationc", self.compiler, "--lint"]
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("0 errors", result.stdout)
        self.assertIn("blocks compiled", result.stdout)

    def test_syntax_error_reports_markdown_line(self):
        with Workspace() as tree:
            skill = tree / "skills" / "foundation-best-practices" / "SKILL.md"
            skill.write_text(
                skill.read_text(encoding="utf-8").replace(
                    "replace slot with 2", "replace slot wyth 2"
                ),
                encoding="utf-8",
            )
            result = run(
                [
                    sys.executable,
                    str(tree / "scripts" / "check-examples.py"),
                    str(tree),
                    "--foundationc",
                    self.compiler,
                ]
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("SKILL.md", result.stdout)
            self.assertIn("1 error", result.stdout)

    def test_strict_lint_failure_fails(self):
        with Workspace() as tree:
            source = tree / "examples" / "ownership.fn"
            source.write_text(
                "struct Undocumented {\n    value i32\n}\n\n"
                + source.read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            result = run(
                [
                    sys.executable,
                    str(tree / "scripts" / "check-examples.py"),
                    str(tree),
                    "--foundationc",
                    self.compiler,
                    "--lint",
                ]
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("FCS2001", result.stdout)
            self.assertIn("lint:", result.stdout)

    def test_strict_lint_maps_markdown_line_on_inlined_block(self):
        with Workspace() as tree:
            doc = tree / "skills" / "foundation-best-practices" / "references" / "errors.md"
            text = doc.read_text(encoding="utf-8")
            anchor = (
                "        None: { return .Err(.MissingPort) }\n"
                "    }\n"
                "    .Ok(port)\n"
                "}\n"
                "```"
            )
            self.assertEqual(text.count(anchor), 1, "anchor must be unique")
            text = text.replace(
                anchor,
                anchor.replace("\n```", "\n\nfn UndocumentedForTest() i32 {\n    0\n}\n```"),
            )
            doc.write_text(text, encoding="utf-8")
            expected = next(
                number
                for number, line in enumerate(text.splitlines(), 1)
                if "fn UndocumentedForTest" in line
            )
            result = run(
                [
                    sys.executable,
                    str(tree / "scripts" / "check-examples.py"),
                    str(tree),
                    "--foundationc",
                    self.compiler,
                    "--lint",
                ]
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("references/errors.md:%d:" % expected, result.stdout)
            self.assertIn("FCS2001", result.stdout)
            self.assertIn("lint:", result.stdout)


class CheckExamplesUtf8Tests(unittest.TestCase):
    def setUp(self):
        self.compiler = foundationc()
        if not self.compiler:
            self.skipTest("foundationc not found; set FOUNDATIONC")

    def test_invalid_utf8_example_is_a_typed_error_not_a_crash(self):
        with Workspace() as tree:
            source = tree / "examples" / "hello.fn"
            data = bytearray(source.read_bytes())
            data[2] = 0xF4
            source.write_bytes(bytes(data))
            result = run(
                [
                    sys.executable,
                    str(tree / "scripts" / "check-examples.py"),
                    str(tree),
                    "--foundationc",
                    self.compiler,
                ]
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("invalid UTF-8", result.stdout)


class CheckLintsTests(unittest.TestCase):
    def setUp(self):
        self.compiler = foundationc()
        if not self.compiler:
            self.skipTest("foundationc not found; set FOUNDATIONC")

    def test_clean_fixture_passes(self):
        result = run(
            ["bash", str(LINTS)],
            env={"FOUNDATIONC": self.compiler},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("9 recommended rules proven", result.stdout)
        self.assertIn("9 recommended rules promoted to error", result.stdout)

    def test_missing_marker_fails(self):
        with Workspace() as tree:
            source = tree / "lints" / "check" / "src" / "main.fn"
            source.write_text(
                source.read_text(encoding="utf-8").replace("    // expect: FCS4001\n", ""),
                encoding="utf-8",
            )
            result = run(
                ["bash", str(tree / "scripts" / "check-lints.sh")],
                env={"FOUNDATIONC": self.compiler},
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("FCS4001", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class DirectValidatorUnitTests(unittest.TestCase):
    """Direct unit tests for validator helpers (coverage L3)."""

    def _load(self, name):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            name.replace("-", "_"), ROOT / "scripts" / name
        )
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        return mod

    def test_common_helpers(self):
        m = self._load("_common.py")
        self.assertEqual(m.plural(1, "error"), "1 error")
        self.assertEqual(m.plural(2, "error"), "2 errors")
        self.assertEqual(m.plural(0, "error"), "0 errors")
        outside = Path("/etc/hostname")
        self.assertEqual(m.rel(ROOT, outside), "/etc/hostname")
        self.assertEqual(
            m.format_problem(m.Problem("a.md", 3, "warning", "x")), "a.md:3: warning: x"
        )
        self.assertTrue(m.foundationc_path())
        with unittest.mock.patch.dict(os.environ, {"FOUNDATIONC": ""}):
            self.assertIsNone(m.foundationc_path("/nonexistent/fc-x"))
            self.assertIsNone(m.foundationc_path("fc-nonexistent-xyz"))
        self.assertEqual(m.foundationc_path("/bin/true"), "/bin/true")
        # mutant-killers: is_file branch and which() branch must return the path, not None/skip
        with unittest.mock.patch.dict(os.environ, {"FOUNDATIONC": "/bin/true"}, clear=False):
            self.assertEqual(m.foundationc_path(), "/bin/true")
        self.assertEqual(m.foundationc_path("true"), shutil.which("true"))
        self.assertEqual(m.foundationc_path("sh"), shutil.which("sh"))
        # is_file branch proper: non-executable regular file is returned by is_file, not by which()
        with tempfile.TemporaryDirectory() as td:
            plain = Path(td) / "plain-file"
            plain.write_text("x", encoding="utf-8")
            self.assertEqual(m.foundationc_path(str(plain)), str(plain))

    def test_mutation_killers_examples(self):
        m = self._load("check-examples.py")
        # first_code_line returns the FIRST non-empty line
        self.assertEqual(m.first_code_line("a\nb\n"), "a")
        self.assertEqual(m.first_code_line("\n  x  \ny\n"), "x")
        # find_blocks: non-foundation fences are ignored
        with tempfile.TemporaryDirectory() as td:
            doc = Path(td) / "d.md"
            doc.write_text("```python\nprint(1)\n```\n\n```foundation\nfn main() i32 { 0 }\n```\n", encoding="utf-8")
            blocks, problems = m.find_blocks(Path(td), doc)
            self.assertEqual(problems, [])
            self.assertEqual(len(blocks), 1)
            self.assertIn("fn main", blocks[0].code)
            # invalid UTF-8 in a full example -> typed problem + skip
            bad = Path(td) / "bad.fn"
            bad.write_bytes(b"\xff\xfe fn main() {}")
            block, problems = m.full_example(Path(td), bad)
            self.assertEqual(block.skip, "invalid UTF-8")
            self.assertTrue(any("invalid UTF-8" in p.message for p in problems))

    def test_check_examples_helpers(self):
        m = self._load("check-examples.py")
        self.assertEqual(m.as_text(["a", 1]), "a\n1")
        self.assertEqual(m.as_text(None), "")
        self.assertEqual(m.as_text(""), "")
        self.assertEqual(m.first_code_line("\n\n  fn x() {}\n"), "fn x() {}")
        self.assertEqual(m.first_code_line(""), "")
        self.assertEqual(m.first_code_line("   \n\n"), "")

        def blk(code, path="a.md", line=5, template="{code}", prelude=""):
            return m.Block(path=path, line=line, index=1, code=code, template=template, prelude=prelude)

        rendered = m.render(blk("fn main() i32 { 0 }"), "scripts/examples.json")
        self.assertEqual(rendered, "fn main() i32 { 0 }\n")
        with_main = m.render(blk("fn f() i32 { 1 }\nfn main() i32 { 0 }"), "scripts/examples.json")
        self.assertEqual(with_main, "fn f() i32 { 1 }\nfn main() i32 { 0 }\n")
        with_prelude = m.render(blk("fn f() i32 { 1 }", prelude="// p\n", template="T\n{code}\nA"), "scripts/examples.json")
        self.assertEqual(with_prelude, "// p\nT\nfn f() i32 { 1 }\nA\nfn main() i32 {\n    0\n}\n")
        problems = m.map_errors(
            "/tmp/x/main.fn:1:1: error[FDN0001]: bad\n/tmp/x/main.fn:1:1: error[FDN0001]: bad\nnoise\n/other/main.fn:1:1: error[FDN0002]: nope\n",
            Path("/tmp/x/main.fn"), blk("fn f() i32 { 1 }"),
        )
        blk_lines = blk("fn f() i32 { 1 }"); blk_lines.lines = {1: ("a.md", 5)}
        problems = m.map_errors(
            "/tmp/x/main.fn:1:1: error[FDN0001]: bad\n/tmp/x/main.fn:1:1: error[FDN0001]: bad\nnoise\n/other/main.fn:1:1: error[FDN0002]: nope\n",
            Path("/tmp/x/main.fn"), blk_lines,
        )
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0].path, "a.md")
        self.assertEqual(problems[0].line, 5)

        bad = m.load_harness_for_test if hasattr(m, "load_harness_for_test") else None
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            harness_dir = root / "scripts"; harness_dir.mkdir()
            target = harness_dir / "examples.json"
            target.write_text('{"files": {"missing.md": {"blocks": {"1": {}}}}}', encoding="utf-8")
            data, problems2 = m.load_harness(root)
            self.assertEqual(data["files"]["missing.md"]["blocks"]["1"], {})
            self.assertEqual(problems2, [])
            target.write_bytes(b"\xff\xfe{}")
            data, problems2 = m.load_harness(root)
            self.assertEqual(data, {})
            self.assertIn("invalid UTF-8", problems2[0].message)
            target.write_text("{not json", encoding="utf-8")
            data, problems2 = m.load_harness(root)
            self.assertEqual(data, {})
            self.assertIn("invalid JSON", problems2[0].message)
            target.write_text("[1,2]", encoding="utf-8")
            data, problems2 = m.load_harness(root)
            self.assertEqual(data, {})
            self.assertIn("top level must be an object", problems2[0].message)
            empty, empty_problems = m.load_harness(root / "nope")
            self.assertEqual((empty, empty_problems), ({}, []))

    def test_apply_harness_branches(self):
        m = self._load("check-examples.py")

        def blk(code, path="a.md", line=5):
            return m.Block(path=path, line=line, index=1, code=code)

        base = [blk("fn f() i32 { 1 }")]
        problems = m.apply_harness(ROOT, base, {"files": {"gone.md": {"blocks": {}}}})
        self.assertTrue(any("no Foundation blocks" in p.message for p in problems))

        harness = {"files": {"a.md": {"blocks": {
            "x": {"first_line": "z"},
            "9": {"first_line": "z"},
            "1": {"first_line": "fn f() i32 { 1 }", "skip": ""},
        }}}}
        blocks = [blk("fn f() i32 { 1 }")]
        problems = m.apply_harness(ROOT, blocks, harness)
        self.assertTrue(any("is not a number" in p.message for p in problems))
        self.assertTrue(any("no Foundation block #9" in p.message for p in problems))
        self.assertTrue(any("skip needs a reason" in p.message for p in problems))
        self.assertEqual(blocks[0].skip, "no reason")

        harness2 = {"files": {"a.md": {"prelude": "// pre", "blocks": {
            "1": {"first_line": "different"},
        }}}}
        blocks2 = [blk("fn f() i32 { 1 }")]
        problems = m.apply_harness(ROOT, blocks2, harness2)
        self.assertTrue(any("does not match" in p.message for p in problems))
        self.assertEqual(blocks2[0].skip, "harness out of date")
        self.assertEqual(blocks2[0].prelude, "// pre")

        harness3 = {"files": {"a.md": {"blocks": {
            "1": {"first_line": "fn f() i32 { 1 }", "template": "no placeholder"},
        }}}}
        blocks3 = [blk("fn f() i32 { 1 }")]
        problems = m.apply_harness(ROOT, blocks3, harness3)
        self.assertTrue(any("template has no {code}" in p.message for p in problems))
        self.assertEqual(blocks3[0].template, "{code}")

        harness4 = {"files": {"a.md": {"blocks": {
            "1": {"first_line": "fn f() i32 { 1 }", "template": "X{code}Y", "prelude": "PRE"},
        }}}}
        blocks4 = [blk("fn f() i32 { 1 }")]
        problems = m.apply_harness(ROOT, blocks4, harness4)
        self.assertEqual(problems, [])
        self.assertEqual(blocks4[0].template, "X{code}Y")
        self.assertEqual(blocks4[0].prelude, "PRE")

    def test_mutation_killers_skill(self):
        m = self._load("check-skill.py")
        # bool spellings
        for spelling in ("true", "True", "TRUE"):
            v, _ = m.parse_yaml(f"k: {spelling}\n")
            self.assertIs(v["k"], True, spelling)
        for spelling in ("false", "False", "FALSE"):
            v, _ = m.parse_yaml(f"k: {spelling}\n")
            self.assertIs(v["k"], False, spelling)
        # empty value -> None
        v, _ = m.parse_yaml("k:\n")
        self.assertIsNone(v["k"])
        v, _ = m.parse_yaml("k: ~\n")
        self.assertIsNone(v["k"])
        # trailing comment stripped
        v, _ = m.parse_yaml("k: val # comment\n")
        self.assertEqual(v["k"], "val")
        v, _ = m.parse_yaml("k: 'a # not comment'\n")
        self.assertEqual(v["k"], "a # not comment")
        # folded block: consecutive blank lines become empty paragraphs
        v, _ = m.parse_yaml("k: >\n  a\n\n\n  b\n")
        self.assertEqual(v["k"], "a\n\nb\n")
        # direct scalar: empty and ~ are None (map route bypasses this, flow route hits it)
        parser0 = m.YamlParser("")
        self.assertIsNone(parser0._parse_scalar("", 1))
        self.assertIsNone(parser0._parse_scalar("~", 1))
        self.assertIsNone(parser0._parse_scalar("null", 1))
        # huge int via direct scalar (covered end-to-end by CheckSkillExtraTests too)
        parser = m.YamlParser("")
        with self.assertRaises(m.YamlError):
            parser._parse_scalar("9" * 5000, 1)
        # trailing empty lines are skipped (last-line guard)
        v, _ = m.parse_yaml("k: 1\n\n\n")
        self.assertEqual(v["k"], 1)

    def test_yaml_parser_scalars_and_blocks(self):
        m = self._load("check-skill.py")
        value, _ = m.parse_yaml('a: "x\\n y"\nb: \'q\'\'r\'\nc: 42\nd: -7\ne: true\nf: False\ng: ~\nh: null\ni: [1, two]\nj: {k: v, k2: 2}\n')
        self.assertEqual(value["a"], "x\n y")
        self.assertEqual(value["b"], "q'r")
        self.assertEqual(value["c"], 42)
        self.assertEqual(value["d"], -7)
        self.assertIs(value["e"], True)
        self.assertIs(value["f"], False)
        self.assertIsNone(value["g"])
        self.assertIsNone(value["h"])
        self.assertEqual(value["i"], [1, "two"])
        self.assertEqual(value["j"], {"k": "v", "k2": 2})
        lit, _ = m.parse_yaml("a: |\n  one\n  two\nb: 1\n")
        self.assertEqual(lit["a"], "one\ntwo\n")
        folded, _ = m.parse_yaml("a: >\n  one\n  two\n\n  three\n  ind\nb: 1\n")
        self.assertEqual(folded["a"], "one two\nthree ind\n")
        strip, _ = m.parse_yaml("a: |-\n  x\n")
        self.assertEqual(strip["a"], "x")
        keep, _ = m.parse_yaml("a: |+\n  x\n\n")
        self.assertEqual(keep["a"], "x\n")
        seq, _ = m.parse_yaml("- a\n- \n")
        self.assertEqual(seq, ["a", None])
        with self.assertRaises(m.YamlError):
            m.parse_yaml("a: \"unterminated\n")
        with self.assertRaises(m.YamlError):
            m.parse_yaml("\ta: 1\n")
        with self.assertRaises(m.YamlError):
            m.parse_yaml("a: 1\na: 2\n")
        with self.assertRaises(m.YamlError):
            m.parse_yaml("  a: 1\n b: 2\n")
        with self.assertRaises(m.YamlError):
            m.parse_yaml("a: {k: 1, k: 2}\n")
        empty_val, _ = m.parse_yaml("")
        self.assertIsNone(empty_val)
