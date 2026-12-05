import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("alias_tool", ROOT / "python" / "aliasAnyProgramOrScipt.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class AliasTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.aliases = self.home / "aliases"
        self.rc = self.home / "bashrc"
        self.enterContext(patch.object(tool.menu, "ALIAS_FILE", self.aliases))
        self.enterContext(patch.object(tool.menu, "BASHRC", self.rc))

    def register(self, path, answers):
        output = io.StringIO()
        with patch("builtins.input", side_effect=answers), contextlib.redirect_stdout(output):
            tool.menu.make_alias(tool.menu.Script(path, "", ""), tool.command_for(path), prompt=tool.ask)
        return output.getvalue()

    def test_confirmation_cancellation_and_quit_leave_startup_unchanged(self):
        path = self.home / "script.py"
        path.write_text("print('hello')")
        self.register(path, ["sample", "n"])
        self.assertFalse(self.aliases.exists())
        self.assertFalse(self.rc.exists())
        with self.assertRaises(tool.Quit):
            self.register(path, ["q"])
        self.assertFalse(self.rc.exists())

    def test_saved_alias_runs_from_another_directory_with_arguments(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("Bash unavailable")
        path = self.home / "program with spaces.py"
        path.write_text("import sys; print('ARG=' + sys.argv[1])", encoding="utf-8")
        output = self.register(path, ["sample", "y"])
        self.assertIn(str(self.aliases), output)
        self.assertIn(str(self.rc), output)
        self.assertIn("source ~/.my_scripts_aliases", output)
        self.register(path, ["sample", "y"])
        self.assertEqual(self.rc.read_text().count("# my-scripts aliases"), 1)
        self.assertEqual(len(self.aliases.read_text().splitlines()), 1)
        other = self.home / "another"
        other.mkdir()
        result = subprocess.run(
            [bash, "--noprofile", "--rcfile", str(self.rc), "-ic", "sample 'two words'"],
            cwd=other, capture_output=True, text=True, check=True,
        )
        self.assertIn("ARG=two words", result.stdout)

    def test_shebang_requires_approval_and_preserves_existing_content(self):
        path = self.home / "sample.sh"
        original = b"echo hello\r\n"
        path.write_bytes(original)
        with patch("builtins.input", return_value="n"), contextlib.redirect_stdout(io.StringIO()):
            tool.prepare(path)
        self.assertEqual(path.read_bytes(), original)
        with patch("builtins.input", return_value="y"), contextlib.redirect_stdout(io.StringIO()):
            tool.prepare(path)
            tool.prepare(path)
        self.assertEqual(path.read_bytes(), b"#!/usr/bin/env bash\n" + original)

    def test_unknown_file_needs_a_runner_and_python_prefers_target_venv(self):
        path = self.home / "file.txt"
        path.write_text("data")
        with self.assertRaisesRegex(ValueError, "No safe default runner"):
            tool.command_for(path)
        venv = self.home / ".venv" / ("Scripts" if os.name == "nt" else "bin")
        venv.mkdir(parents=True)
        python = venv / ("python.exe" if os.name == "nt" else "python")
        python.write_bytes(b"")
        script = self.home / "sample.py"
        script.write_text("pass")
        self.assertIn(str(python), tool.command_for(script))

    def test_browse_back_and_main_quit(self):
        with patch("builtins.input", side_effect=["1", "b", "q"]), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(tool.Quit):
                tool.main()
        self.assertFalse(self.aliases.exists())

    @unittest.skipUnless(os.name == "nt", "Windows batch runner")
    def test_batch_alias_with_spaces_and_arguments(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("Bash unavailable")
        path = self.home / "program with spaces.bat"
        path.write_bytes(b"@echo off\r\necho ARG=%~1\r\n")
        self.register(path, ["batch-test", "y"])
        result = subprocess.run(
            [bash, "--noprofile", "--rcfile", str(self.rc), "-ic", "batch-test 'two words'"],
            capture_output=True, text=True, check=True,
        )
        self.assertIn("ARG=two words", result.stdout)

    def test_launcher_creates_missing_venv(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("Bash unavailable")
        root = self.home / "portable tools"
        (root / "shell").mkdir(parents=True)
        (root / "python").mkdir()
        launcher = root / "shell" / "aliasAnyProgramOrScipt.sh"
        shutil.copyfile(ROOT / "shell" / launcher.name, launcher)
        (root / "python" / "aliasAnyProgramOrScipt.py").write_text(
            "import sys; print('VENV=' + sys.prefix); print('ARG=' + sys.argv[1])"
        )
        result = subprocess.run(
            [bash, str(launcher), "two words"], capture_output=True, text=True, check=True,
        )
        self.assertIn("Create/repair environment:", result.stdout)
        self.assertIn("VENV=", result.stdout)
        self.assertIn("ARG=two words", result.stdout)
        self.assertTrue((root / ".venv" / "pyvenv.cfg").exists())


if __name__ == "__main__":
    unittest.main()
