import hashlib
import importlib.util
import io
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "dependency_policy", ROOT / "scripts/check-dependency-policy.py"
)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


class DependencyPolicyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / ".github").mkdir()
        shutil.copy(ROOT / "Dockerfile", self.root)
        shutil.copy(ROOT / checker.POLICY_PATH, self.root / checker.POLICY_PATH)
        shutil.copytree(ROOT / ".github/workflows", self.root / ".github/workflows")
        self.policy = checker.load_policy(self.root)

    def change(self, relpath, old, new):
        path = self.root / relpath
        content = path.read_text(encoding="utf-8")
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, 1), encoding="utf-8")

    def test_accepts_current_dockerfile_and_workflows(self):
        checker.verify_dockerfile(self.root, self.policy)
        self.assertGreaterEqual(checker.verify_workflows(self.root, self.policy), 1)

    def test_rejects_unapproved_docker_base(self):
        self.change("Dockerfile", self.policy["docker_images"][0], "alpine:latest")
        with self.assertRaisesRegex(ValueError, "unapproved image"):
            checker.verify_dockerfile(self.root, self.policy)

    def test_rejects_unapproved_action_revision(self):
        self.change(
            ".github/workflows/app-build.yml",
            "11d5960a326750d5838078e36cf38b85af677262",
            "1111111111111111111111111111111111111111",
        )
        with self.assertRaisesRegex(ValueError, "unapproved action"):
            checker.verify_workflows(self.root, self.policy)

    def test_rejects_unapproved_runner(self):
        self.change(".github/workflows/app-build.yml", "ubuntu-latest", "self-hosted")
        with self.assertRaisesRegex(ValueError, "unapproved runner"):
            checker.verify_workflows(self.root, self.policy)

    def test_rejects_unapproved_scanner_tool_version(self):
        self.change(".github/workflows/pipeline-io.yml", "v1.54.0", "v1.54.1")
        with self.assertRaisesRegex(ValueError, "unapproved action input"):
            checker.verify_workflows(self.root, self.policy)

    def test_rejects_an_inline_download(self):
        self.change(
            ".github/workflows/app-build.yml",
            "mkdir -p dist",
            "wget -q https://example.invalid/input\n          mkdir -p dist",
        )
        with self.assertRaisesRegex(ValueError, "unapproved direct download"):
            checker.verify_workflows(self.root, self.policy)

    def test_only_verified_download_bytes_are_exposed(self):
        content = b"fake gitleaks archive for an offline test"
        self.policy["downloads"]["gitleaks"]["sha256"] = hashlib.sha256(content).hexdigest()
        destination = self.root / "gitleaks.tar.gz"
        with patch.object(checker, "urlopen", return_value=io.BytesIO(b"wrong archive")):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                checker.fetch_tool(self.policy, "gitleaks", destination)
        self.assertFalse(destination.exists())
        with patch.object(checker, "urlopen", return_value=io.BytesIO(content)):
            checker.fetch_tool(self.policy, "gitleaks", destination)
        self.assertEqual(destination.read_bytes(), content)


if __name__ == "__main__":
    unittest.main()
