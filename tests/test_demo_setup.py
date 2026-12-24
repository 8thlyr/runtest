from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "docs" / "demo-setup.sh"


def run_setup(*arguments: str, cwd: Path, home: Path) -> subprocess.CompletedProcess[str]:
    environment = {"HOME": str(home), "PATH": "/usr/bin:/bin"}
    return subprocess.run(
        ["sh", str(SCRIPT), *arguments],
        cwd=cwd,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )


class DemoSetupGuardTests(unittest.TestCase):
    def test_refuses_unsafe_targets_without_deleting_anything(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            home = base / "home"
            home.mkdir()
            work = base / "work"
            nested = work / "nested"
            nested.mkdir(parents=True)
            sentinel = nested / "keep.txt"
            sentinel.write_text("keep\n")

            cases = [
                ("/", work),
                ("", work),
                (".", nested),
                ("..", nested),
                (str(home), work),
                (str(home) + "/", work),
            ]
            for target, cwd in cases:
                with self.subTest(target=target, cwd=cwd):
                    result = run_setup(target, cwd=cwd, home=home)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("refusing", result.stderr)

            self.assertTrue(sentinel.exists())
            self.assertEqual(sentinel.read_text(), "keep\n")

    def test_refuses_existing_directory_without_demo_marker(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            home = base / "home"
            home.mkdir()
            target = base / "real-project"
            target.mkdir()
            sentinel = target / "important.txt"
            sentinel.write_text("keep\n")

            result = run_setup(str(target), cwd=base, home=home)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn(".runtest-demo", result.stderr)
            self.assertTrue(sentinel.exists())
            self.assertEqual(sentinel.read_text(), "keep\n")

    def test_creates_and_replaces_marked_demo_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            home = base / "home"
            home.mkdir()
            target = base / "demo"

            first = run_setup(str(target), cwd=base, home=home)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertTrue((target / ".runtest-demo").is_file())
            self.assertTrue((target / "taskpolicy").is_file())
            self.assertTrue((target / "Makefile").is_file())
            self.assertTrue((target / "runtest").is_file())

            stale = target / "stale.txt"
            stale.write_text("old\n")
            second = run_setup(str(target), cwd=base, home=home)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertFalse(stale.exists())
            self.assertTrue((target / ".runtest-demo").is_file())

    def test_refuses_symlink_target(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            home = base / "home"
            home.mkdir()
            real = base / "real"
            real.mkdir()
            sentinel = real / "keep.txt"
            sentinel.write_text("keep\n")
            link = base / "demo"
            link.symlink_to(real, target_is_directory=True)

            result = run_setup(str(link), cwd=base, home=home)

            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(sentinel.exists())

    def test_refuses_symlink_target_with_trailing_slash(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            home = base / "home"
            home.mkdir()
            real = base / "real"
            real.mkdir()
            sentinel = real / "keep.txt"
            sentinel.write_text("keep\n")
            link = base / "demo"
            link.symlink_to(real, target_is_directory=True)

            result = run_setup(str(link) + "/", cwd=base, home=home)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("not a directory", result.stderr)
            self.assertTrue(sentinel.exists())
            self.assertEqual(sentinel.read_text(), "keep\n")


if __name__ == "__main__":
    unittest.main()
