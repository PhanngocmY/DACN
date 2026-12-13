"""Check publishable paths, archived evidence and isolated evaluation output."""

import csv
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.verification import support

ROOT = Path(__file__).resolve().parents[1]


class RepositoryLayoutTests(unittest.TestCase):
    def test_retained_evidence_matches_manifest(self):
        archive = ROOT / "reports/evidence"
        manifest = archive / "SHA256SUMS"
        expected = manifest.read_text(encoding="utf-8").splitlines()
        actual = [
            f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(archive).as_posix()}"
            for path in archive.rglob("*")
            if path.is_file() and path not in {manifest, archive / "README.md"}
        ]
        self.assertTrue(actual)
        self.assertCountEqual(actual, expected, "Review evidence changes before updating SHA256SUMS")

    def test_documentation_links_are_portable(self):
        files = [ROOT / "README.md"]
        for folder in ("data", "docs", "infrastructure", "policies", "src", "tests", "scripts", "reports"):
            for directory, children, names in os.walk(ROOT / folder):
                children[:] = [d for d in children if d not in {".runtime", "backups", "target", "runs", "private"}]
                files.extend(Path(directory) / name for name in names if name.endswith(".md"))

        broken = []
        for document in files:
            for number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1):
                for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', line):
                    if link.startswith(("http://", "https://", "mailto:", "#")):
                        continue
                    path = link.split("#", 1)[0]
                    target = (document.parent / path).resolve()
                    if (Path(path).is_absolute() or not target.is_relative_to(ROOT)
                            or not target.exists() or target.is_relative_to(support.RUNS_ROOT)):
                        broken.append(f"{document.relative_to(ROOT)}:{number} -> {link}")
        self.assertFalse(broken, "\n".join(broken))

    def test_traceability_covers_sources_tests_and_evidence(self):
        matrix = ROOT / "docs/verification/requirements-traceability.csv"
        with matrix.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        expected = [f"{group}-{n:02d}" for group, count in
                    (("FR", 8), ("NFR", 4), ("IF", 5), ("DR", 4)) for n in range(1, count + 1)]
        self.assertCountEqual([row["Requirement_ID"] for row in rows], expected)
        for row in rows:
            for column in ("Implementation_Files", "Test_Files", "Evidence_Path"):
                for entry in row[column].split(";"):
                    # Test paths may carry a method name or a case list.
                    path = entry.strip().split(" (", 1)[0].split("::", 1)[0]
                    with self.subTest(requirement=row["Requirement_ID"], column=column, path=path):
                        if column == "Evidence_Path" and row["Requirement_ID"] == "NFR-03":
                            # Clean-machine rehearsal is still pending. Keep its reserved path explicit.
                            self.assertEqual(path, "reports/evidence/NFR-03/rebuild_log.md")
                            continue
                        self.assertTrue(path and ".." not in Path(path).parts)
                        self.assertTrue(any(file.is_file() for file in ROOT.glob(path)))

    @unittest.skipUnless((ROOT / ".git").exists() and shutil.which("git"), "requires a Git working tree")
    def test_git_keeps_sources_and_excludes_private_state(self):
        private = {
            "infrastructure/keycloak/.env", "infrastructure/moodle/.env",
            "infrastructure/keycloak/.runtime/import/k6-lab-realm.json",
            "infrastructure/moodle/backups/example.tar.gz",
            "docs/specifications/originals/example.docx", "reports/runs/example/FR-07/decisions.jsonl",
            "reports/private/notes.md",
        }
        shared = {
            "docs/architecture/system-overview.md", "docs/guides/configuration.md",
            "docs/specifications/originals/SHA256SUMS", "docs/verification/requirements-traceability.csv",
            "reports/reviews/cedar-architecture-review.md", "reports/evidence/FR-08/summary.json",
            "infrastructure/keycloak/.env.example",
        }
        ignored = subprocess.run(
            ["git", "check-ignore", "--no-index", "--stdin"], cwd=ROOT, text=True,
            input="\n".join(sorted(shared | private)) + "\n", capture_output=True, check=True,
        )
        self.assertEqual(set(ignored.stdout.splitlines()), private)
        for path in shared:
            self.assertTrue((ROOT / path).is_file(), path)

    def test_export_directories_keep_runs_separate(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(support, "RUNS_ROOT", Path(tmp) / "runs"):
            with patch.dict(os.environ, AUTHZ_RUN_DIR=""):
                first = support.export_directory()
                second = support.export_directory()
                self.assertNotEqual(first, second)
                self.assertTrue(first.is_dir() and second.is_dir())
            with patch.dict(os.environ, AUTHZ_RUN_DIR=str(first)):
                self.assertEqual(support.export_directory(), first)
            with patch.dict(os.environ, AUTHZ_RUN_DIR=str(ROOT / "reports/evidence")):
                with self.assertRaises(ValueError):
                    support.export_directory()
