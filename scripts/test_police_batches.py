import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import run_police_batches as runner


class BatchRunnerTests(unittest.TestCase):
    def test_resume_keeps_completed_and_interrupted_results(self):
        with tempfile.TemporaryDirectory(dir=runner.ROOT) as directory:
            root = Path(directory)
            seed_file = root / "urls.txt"
            seed_file.write_text("\n".join(f"https://example.test/{n}" for n in range(13)), encoding="utf-8")
            output = root / "output"
            calls = []

            def run(command, **kwargs):
                calls.append(command)
                Path(command[-1]).write_text('{"sourceUrl":"https://example.test/a"}\n', encoding="utf-8")
                return SimpleNamespace(returncode=1 if len(calls) == 2 else 0)

            with patch.object(runner, "SEEDS", seed_file), patch.object(runner, "OUTPUT", output), patch.object(runner.subprocess, "run", run):
                self.assertEqual(runner.main(), 1)
                self.assertTrue((output / "batch-001.jsonl").exists())
                self.assertEqual(runner.main(), 0)
            self.assertEqual(len(calls), 3)
            self.assertTrue((output / "batch-002.interrupted-001.jsonl").exists())
            self.assertTrue((output / "batch-002.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
