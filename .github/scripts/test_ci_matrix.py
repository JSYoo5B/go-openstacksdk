"""Exercise the runner plan against real Go build constraints."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class MatrixTest(unittest.TestCase):
    def test_product_coverage(self):
        script = Path(__file__).resolve().with_name("ci_matrix.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "go.mod").write_text("module example.org/sdk\n\ngo 1.25\n")
            for directory, constraint in [
                (".", ""),
                ("common", ""),
                ("shared", ""),
                ("newservice/v1", ""),
                ("newservice/v2", "race"),
                ("raceonly", "race"),
                ("vetonly", "!race"),
            ]:
                package = root / directory
                package.mkdir(parents=True, exist_ok=True)
                tag = f"//go:build {constraint}\n\n" if constraint else ""
                (package / "pkg.go").write_text(tag + "package sdk\n")
            output = subprocess.check_output([sys.executable, script], cwd=root)

        jobs = json.loads(output)["include"]
        self.assertCountEqual(
            [(job["product"], job["vet"], job["test"]) for job in jobs],
            [
                ("shared packages", "example.org/sdk example.org/sdk/common",
                 "example.org/sdk example.org/sdk/common"),
                ("shared", "example.org/sdk/shared", "example.org/sdk/shared"),
                ("newservice", "example.org/sdk/newservice/v1",
                 "example.org/sdk/newservice/v1 example.org/sdk/newservice/v2"),
                ("raceonly", "", "example.org/sdk/raceonly"),
                ("vetonly", "example.org/sdk/vetonly", ""),
            ],
        )


if __name__ == "__main__":
    unittest.main()
