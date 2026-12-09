import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import oss_health


class TestOssHealth(unittest.TestCase):
    def test_empty_directory_scores_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            entries = oss_health.collect_local_entries(Path(tmp))
            results = oss_health.evaluate_entries(entries)
            earned = sum(r.weight for r in results if r.passed)
            self.assertEqual(earned, 0)

    def test_full_repo_scores_hundred(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo", encoding="utf-8")
            (root / "LICENSE").write_text("MIT", encoding="utf-8")
            (root / ".gitignore").write_text("__pycache__/", encoding="utf-8")
            (root / "CONTRIBUTING.md").write_text("Guide", encoding="utf-8")
            (root / "CODE_OF_CONDUCT.md").write_text("Be kind", encoding="utf-8")
            (root / ".github" / "workflows").mkdir(parents=True)

            entries = oss_health.collect_local_entries(root)
            results = oss_health.evaluate_entries(entries)
            earned = sum(r.weight for r in results if r.passed)
            self.assertEqual(earned, 100)

    def test_cli_json_and_min_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = oss_health.main([str(root), "--json", "--min-score", "50"])
            self.assertEqual(code, 1)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["percent"], 25)


if __name__ == "__main__":
    unittest.main()
