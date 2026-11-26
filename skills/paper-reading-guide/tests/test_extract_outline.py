"""Exercise the outline CLI with generated PDFs and legacy stdout encodings."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import fitz


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "extract_outline.py"


class ExtractOutlineTests(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory(prefix="extract-outline-test-")
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name)

    def run_cli(self, pdf, *options, pipe_encoding="utf-8"):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(pdf), *options],
            capture_output=True, timeout=30,
            env=dict(os.environ, PYTHONUTF8="0", PYTHONIOENCODING=pipe_encoding),
        )
        result.stdout = result.stdout.decode("utf-8")
        result.stderr = result.stderr.decode(pipe_encoding)
        return result

    def test_utf8_stdout_preserves_pdf_text_and_path(self):
        source = self.root / "原文 ﬁ.pdf"
        with fitz.open() as document:
            first = document.new_page()
            writer = fitz.TextWriter(first.rect)
            font = fitz.Font("cjk")
            writer.append((36, 60), "Abstract", font=font)
            writer.append((36, 80), "测试 ﬁ results", font=font)
            writer.write_text(first)
            second = document.new_page()
            second.insert_text((36, 60), "图 1 结果", fontname="china-s")
            document.save(source)

        for pipe_encoding in ("gbk", "cp1252"):
            with self.subTest(pipe_encoding=pipe_encoding):
                result = self.run_cli(source, "--max-chars", "10", pipe_encoding=pipe_encoding)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"File: {source}  (2 pages)", result.stdout)
                lines = result.stdout.splitlines()
                self.assertEqual(lines[lines.index("[Abstract excerpt]") + 1], "测试 ﬁ resu")
                self.assertIn("  - Abstract", lines)
                self.assertIn("p2: 图 1 结果", result.stdout)

    def test_empty_text_layer_reports_that_outline_evidence_is_unavailable(self):
        source = self.root / "empty-text-layer.pdf"
        with fitz.open() as document:
            document.new_page()
            document.save(source)

        result = self.run_cli(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Abstract not located", result.stdout)
        self.assertIn("No headings extracted; possible scan or unusual layout", result.stdout)
        self.assertIn("No caption lines extracted", result.stdout)

    def test_render_hint_selects_script_and_explicit_output(self):
        source = self.root / "source with spaces.pdf"
        with fitz.open() as document:
            page = document.new_page()
            page.insert_text((36, 60), "Figure 1 Example")
            document.save(source)

        result = self.run_cli(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            f'python "<skill-dir>/scripts/render_page.py" "{source}" <page> '
            '--no-annots --out "<task-output-dir>"',
            result.stdout,
        )

    def test_password_protected_pdf_reports_failure(self):
        source = self.root / "protected.pdf"
        with fitz.open() as document:
            document.new_page()
            document.save(source, encryption=fitz.PDF_ENCRYPT_AES_256,
                          owner_pw="fixture-owner", user_pw="fixture-reader")

        result = self.run_cli(source)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("a password is required", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
