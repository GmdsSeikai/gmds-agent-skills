from pathlib import Path
import unittest


class ReviewScopeTest(unittest.TestCase):
    def test_verify_only_request_does_not_enter_writing_or_build(self):
        skill = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## Verify only\n", skill)
        verify = skill.split("## Verify only\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Keep this mode read-only", verify)
        self.assertIn("Report the findings and stop", verify)
        self.assertIn("For draft or revision requests", skill.split("## Build and hand off\n", 1)[1])


if __name__ == "__main__":
    unittest.main()
