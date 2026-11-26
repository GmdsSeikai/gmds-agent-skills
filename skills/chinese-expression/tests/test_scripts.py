import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_facts = load_script("check_facts")
find_candidates = load_script("find_candidates")


class CheckFactsTests(unittest.TestCase):
    def test_number_units_match_longest_with_latin_boundaries(self):
        facts = check_facts.extract("长度3 mm，保修10 months，延迟4 ms，投入2亿元。")
        self.assertEqual(facts["数字"], Counter({"3mm": 1, "10": 1, "4ms": 1, "2亿元": 1}))

    def test_signs_on_numbers_and_percentages(self):
        facts = check_facts.extract("延迟-5 ms，偏移+2 ms，变化−1.5 %。")
        self.assertEqual(facts["数字"], Counter({"-5ms": 1, "+2ms": 1, "−1.5%": 1}))
        self.assertEqual(facts["百分比"], Counter({"−1.5%": 1}))

    def test_latin_terms_next_to_chinese(self):
        facts = check_facts.extract("调用API和SDK，保留 C++ 与 OpenAI API，不拆分 mySDK。")
        self.assertEqual(facts["术语缩写"], Counter({"API": 1, "SDK": 1, "C++": 1, "OpenAIAPI": 1}))

    def test_latin_terms_stay_separate_across_paragraphs(self):
        original = check_facts.extract("方案含 TCP\n\nUDP 用于报警")
        revised = check_facts.extract("方案含 TCP\n\n补充说明。UDP 用于报警")
        self.assertEqual(original["术语缩写"], Counter({"TCP": 1, "UDP": 1}))
        self.assertEqual(original, revised)

    def test_prose_spacing_dates_and_units(self):
        before = "发布于 2026-11-26，调用 API，容量 5 GB，延迟 2 ms，测得 42 %。"
        after = "发布于2026-11-26，调用API，容量5GB，延迟2ms，测得42%。"
        facts = check_facts.extract(before)
        self.assertIn("2026-11-26", facts["日期"])
        self.assertEqual(facts, check_facts.extract(after))

    def test_code_whitespace_and_fences_are_literal(self):
        text = "运行 `a b`。\n```python\n  f(`a b`)\n```"
        bags = check_facts.extract(text)
        self.assertEqual(bags["代码块"], Counter({"`a b`": 1, "```python\n  f(`a b`)\n```": 1}))
        changed = check_facts.extract(text.replace("  f(", " f("))
        self.assertNotEqual(bags["代码块"], changed["代码块"])

    def test_existing_fact_categories_and_idiom_filter(self):
        facts = check_facts.extract(
            '2026年11月26日更新 v1.2。用两小时。十分顺利。网址 https://example.org/a3，见 [12]。"quoted"'
        )
        for category, token in (
            ("日期", "2026年11月26日"),
            ("版本号", "v1.2"),
            ("数字", "两小时"),
            ("URL", "https://example.org/a3"),
            ("引用标记", "[12]"),
            ("引文", '"quoted"'),
        ):
            with self.subTest(category=category):
                self.assertIn(token, facts[category])
        self.assertNotIn("十分", facts["数字"])
        self.assertNotIn("12", facts["数字"])


class FindCandidatesTests(unittest.TestCase):
    def test_reference_type_whitelist(self):
        text = "论文[J/OL]\n书目［M/OL］\n预印本[PP]\n旧类型[P]\n网址[EB/OL]\n[12]\n[说明]\n[XYZ]\n`[J]`"
        hits = find_candidates.scan(text, only={"参考文献（需核验）"})
        self.assertEqual([item["line"] for item in hits], [1, 2, 3, 4, 5])


class ScriptCliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.original = Path(temp.name) / "before.md"
        self.revised = Path(temp.name) / "after.md"

    def run_script(self, name, *args):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / f"{name}.py"), *map(str, args)],
            capture_output=True,
            encoding="utf-8",
            check=False,
        )

    def test_quiet_reports_four_hard_deltas(self):
        cases = (
            ("厚度3 mm。", "厚度3 m。", "[数字]", "3mm", "3m"),
            ("延迟-5 ms。", "延迟5 ms。", "[数字]", "-5ms", "5ms"),
            ("调用API。", "调用SDK。", "[术语缩写]", "API", "SDK"),
            ("运行 `a b`。", "运行 `ab`。", "[代码块]", "`a b`", "`ab`"),
        )
        for before, after, category, missing, added in cases:
            with self.subTest(category=category, before=before):
                self.original.write_text(before, encoding="utf-8-sig")
                self.revised.write_text(after, encoding="utf-8")
                result = self.run_script("check_facts", self.original, self.revised, "--quiet")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(category, result.stdout)
                self.assertIn(f"缺失 ×1: {missing}\n", result.stdout)
                self.assertIn(f"新增 ×1: {added}\n", result.stdout)
                self.assertEqual(result.stderr, "")

    def test_quiet_reports_semantic_delta_and_suppresses_no_delta(self):
        self.original.write_text("可能按时收到。", encoding="utf-8")
        self.revised.write_text("必须按时收到。", encoding="utf-8")
        changed = self.run_script("check_facts", self.original, self.revised, "--quiet")
        self.assertEqual(changed.returncode, 0, changed.stderr)
        self.assertIn("少了 可能×1", changed.stdout)
        self.assertIn("多了 必须×1", changed.stdout)
        self.revised.write_text("可能按时送达。", encoding="utf-8")
        unchanged = self.run_script("check_facts", self.original, self.revised, "--quiet")
        self.assertEqual(unchanged.returncode, 0, unchanged.stderr)
        self.assertEqual(unchanged.stdout, "")

    def test_explicit_legacy_encoding_for_both_scripts(self):
        self.original.write_text("容量3 GB。论文[J/OL]", encoding="gbk")
        self.revised.write_text("容量 3 GB。论文[J/OL]", encoding="gbk")
        facts = self.run_script("check_facts", "--input-encoding", "gbk", self.original, self.revised)
        self.assertEqual(facts.returncode, 0, facts.stderr)
        self.assertIn("硬信息：", facts.stdout)
        candidates = self.run_script(
            "find_candidates", self.original, "--input-encoding", "gbk", "--json", "--only", "参考文献（需核验）"
        )
        self.assertEqual(candidates.returncode, 0, candidates.stderr)
        self.assertEqual([item["frag"] for item in json.loads(candidates.stdout)], ["容量3 GB。论文[J/OL]"])

    def test_candidates_keeps_existing_options_and_default_bom_support(self):
        self.original.write_text("# 标题\n当然可以。\n论文[J]", encoding="utf-8-sig")
        result = self.run_script("find_candidates", self.original, "--plain", "--only", "Markdown 残骸", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([item["line"] for item in json.loads(result.stdout)], [1])
        counts = self.run_script("find_candidates", self.original, "--only", "参考文献（需核验）", "--counts")
        self.assertEqual(counts.returncode, 0, counts.stderr)
        self.assertIn("[参考文献（需核验）]", counts.stdout)
        self.assertNotIn("第3行", counts.stdout)

    def test_both_commands_put_input_errors_on_stderr(self):
        root = self.original.parent
        invalid = root / "invalid.md"
        invalid.write_bytes(b"\xff")
        directory = root / "directory"
        directory.mkdir()
        self.original.write_text("原稿", encoding="utf-8")
        self.revised.write_text("改稿", encoding="utf-8")
        cases = (
            (root / "missing.md", ()),
            (invalid, ()),
            (directory, ()),
            (self.original, ("--input-encoding", "invalid-encoding")),
        )
        for path, options in cases:
            commands = (("check_facts", path, self.revised), ("find_candidates", path))
            for command in commands:
                with self.subTest(script=command[0], path=path.name):
                    result = self.run_script(*command, *options)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(str(path), result.stderr)
                    self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
