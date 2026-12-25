"""Tests for checks/check_skills.py. Run: python -m unittest discover -s checks/tests"""
import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_skills as cs  # noqa: E402

GOOD_DESC = "Profile a CSV file and summarize its shape and missing values. Use when handed a CSV."


class SkillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg, self.allow = cs.load_config(cs.DEFAULT_CONFIG)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, files: dict, name="demo-skill", frontmatter=None, body="# Demo\n"):
        d = self.root / name
        d.mkdir(parents=True, exist_ok=True)
        fm = frontmatter if frontmatter is not None else f"name: {name}\ndescription: {GOOD_DESC}\n"
        (d / "SKILL.md").write_text(f"---\n{fm}---\n{body}", encoding="utf-8")
        for path, content in files.items():
            p = d / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        return d

    def checks(self, d, allow=None):
        findings, _ = cs.check_skill(d, self.cfg, allow if allow is not None else {})
        return [f.check for f in findings]

    def evals(self, n=3, **overrides):
        evals = [{"id": i, "prompt": "p", "expected_output": "o", "files": [], "expectations": ["e"]}
                 for i in range(1, n + 1)]
        for e in evals:
            e.update(overrides)
        return json.dumps({"skill_name": "demo-skill", "evals": evals})


class TestChecks(SkillTest):
    def test_clean_skill_passes(self):
        d = self.make({"evals/evals.json": self.evals()})
        self.assertEqual(self.checks(d), [])

    def test_unparseable_frontmatter_stops(self):
        d = self.make({}, frontmatter="name: [oops\n")
        self.assertEqual(self.checks(d), ["frontmatter"])

    def test_frontmatter_keys(self):
        d = self.make({"evals/evals.json": self.evals()},
                      frontmatter=f"name: demo-skill\ndescription: {GOOD_DESC}\ntags: [a, b]\n")
        self.assertEqual(self.checks(d), ["frontmatter-keys"])

    def test_optional_fields(self):
        fm = (f"name: demo-skill\ndescription: {GOOD_DESC}\ncompatibility: {'x' * 501}\n"
              "metadata:\n  tags: [a, b]\n  version: 1.0\n  owner: data-team\n")
        d = self.make({"evals/evals.json": self.evals()}, frontmatter=fm)
        self.assertEqual(self.checks(d), ["optional-fields"] * 3)

    def test_body_tokens(self):
        d = self.make({"evals/evals.json": self.evals()}, body="word " * 5000)
        self.assertIn("body-tokens", self.checks(d))

    def test_description_length(self):
        d = self.make({"evals/evals.json": self.evals()},
                      frontmatter="name: demo-skill\ndescription: Helps with documents.\n")
        self.assertEqual(self.checks(d), ["description-length"])

    def test_broken_links_ignore_web_links_and_code(self):
        body = ("See [ref](references/missing.md), [web](https://example.com), [top](#top).\n"
                "```\n[not a link](nope.md)\n```\n")
        d = self.make({"evals/evals.json": self.evals()}, body=body)
        self.assertEqual(self.checks(d), ["broken-links"])

    def test_nested_references(self):
        d = self.make({"evals/evals.json": self.evals(),
                       "references/a.md": "See [b](b.md).\n", "references/b.md": "Details.\n"},
                      body="See [a](references/a.md).\n")
        found = self.checks(d)
        self.assertIn("nested-references", found)

    def test_table_of_contents(self):
        long_doc = "# Ref\n" + "line\n" * 120
        with_toc = "# Ref\n## Contents\n- [One](#one)\n" + "line\n" * 120
        d = self.make({"evals/evals.json": self.evals(), "references/long.md": long_doc,
                       "references/toc.md": with_toc},
                      body="See [l](references/long.md) and [t](references/toc.md).\n")
        self.assertEqual(self.checks(d), ["table-of-contents"])

    def test_backslash_paths(self):
        body = "Run `scripts\\helper.py`. A regex like `\\d+` is fine.\n```\nC:\\fine\\in\\code.py\n```\n"
        d = self.make({"evals/evals.json": self.evals()}, body=body)
        self.assertEqual(self.checks(d), ["backslash-paths"])

    def test_unreferenced_files(self):
        d = self.make({"evals/evals.json": self.evals(), "scripts/used.py": '"""Doc."""\n',
                       "assets/orphan.txt": "x"}, body="Run `scripts/used.py`.\n")
        self.assertEqual(self.checks(d), ["unreferenced-files"])

    def test_script_compiles(self):
        d = self.make({"evals/evals.json": self.evals(), "scripts/bad.py": "def (:\n",
                       "scripts/nodoc.py": "print('hi')\n"},
                      body="Run scripts/bad.py and scripts/nodoc.py.\n")
        self.assertEqual(self.checks(d), ["script-compiles", "script-compiles"])

    def test_evals_present(self):
        self.assertEqual(self.checks(self.make({})), ["evals-present"])
        self.assertEqual(self.checks(self.make({"evals/evals.json": self.evals(n=2)})), ["evals-present"])

    def test_evals_format(self):
        bad = json.dumps({"skill_name": "other", "evals": [
            {"id": 1, "prompt": "p", "expected_output": "o", "expectations": ["e"], "files": ["missing.csv"]},
            {"id": 1, "prompt": "", "expected_output": "o", "expectations": []},
            {"id": "3", "prompt": "p", "expected_output": "o", "expectations": ["e"]},
        ]})
        found = self.checks(self.make({"evals/evals.json": bad}))
        self.assertEqual(found.count("evals-format"), 6)
        self.assertEqual(self.checks(self.make({"evals/evals.json": "{not json"})), ["evals-format"])

    def test_time_sensitive_skips_old_patterns(self):
        body = textwrap.dedent("""\
            Before August 2025, use the old API.

            ## Old patterns

            Until 2024 the v1 endpoint worked.

            ## Current method

            Use v2.
            """)
        d = self.make({"evals/evals.json": self.evals()}, body=body)
        self.assertEqual(self.checks(d), ["time-sensitive"])


class TestReport(SkillTest):
    def test_every_check_has_fix_and_source(self):
        for name, c in cs.CHECKS.items():
            self.assertTrue(c.fix, name)
            self.assertTrue(c.source.startswith("https://"), name)

    def test_report_includes_fix_and_source(self):
        f = cs.Finding("demo", "evals-present", cs.WARNING, "has no evals", self.root / "SKILL.md")
        text = cs.report(f, github=False)
        self.assertIn("Fix: ", text)
        self.assertIn(cs.CHECKS["evals-present"].source, text)
        annotation = cs.report(f, github=True)
        self.assertTrue(annotation.startswith("::warning "))
        self.assertIn("%0AFix: ", annotation)


class TestAllowlist(SkillTest):
    def write_config(self, text):
        p = self.root / "config.toml"
        p.write_text(textwrap.dedent(text), encoding="utf-8")
        return p

    def test_allowed_warning_is_skipped(self):
        cfg = self.write_config("""\
            [[allow]]
            skill = "demo-skill"
            check = "evals-present"
            reason = "Sample skill"
            """)
        _, allow = cs.load_config(cfg)
        d = self.make({})
        findings, allowed = cs.check_skill(d, self.cfg, allow)
        self.assertEqual([f.check for f in findings], [])
        self.assertEqual([f.check for f in allowed], ["evals-present"])

    def test_errors_cannot_be_allowed(self):
        cfg = self.write_config('[[allow]]\nskill = "x"\ncheck = "broken-links"\nreason = "r"\n')
        with self.assertRaises(SystemExit):
            cs.load_config(cfg)

    def test_reason_and_known_check_required(self):
        with self.assertRaises(SystemExit):
            cs.load_config(self.write_config('[[allow]]\nskill = "x"\ncheck = "evals-present"\n'))
        with self.assertRaises(SystemExit):
            cs.load_config(self.write_config('[[allow]]\nskill = "x"\ncheck = "typo"\nreason = "r"\n'))

    def test_settings_override(self):
        cfg, _ = cs.load_config(self.write_config("[settings]\nmin_evals = 1\n"))
        self.assertEqual(cfg["min_evals"], 1)
        with self.assertRaises(SystemExit):
            cs.load_config(self.write_config("[settings]\nmin_eval = 1\n"))


if __name__ == "__main__":
    unittest.main()
