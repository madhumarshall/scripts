import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


class GitAccountPreflightTests(unittest.TestCase):
    def setUp(self):
        self.bash = shutil.which("bash")
        if not self.bash:
            self.skipTest("Bash required")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.script = Path(__file__).resolve().parents[1] / "shell" / "git_account.sh"

    def run_workflow(self, scenario):
        env = os.environ.copy()
        env.update(SCRIPT=str(self.script), TEST_HOME=str(self.directory), SCENARIO=scenario,
                   GH_TOKEN="parent-environment-token")
        harness = r'''
source "$SCRIPT"
git() {
  case "$1" in
    --version) echo 'git version test' ;;
    rev-parse) echo '/tmp/example' ;;
    symbolic-ref) echo 'main' ;;
    *) echo "Unexpected git command: $*" >&2; return 99 ;;
  esac
}
gh() {
  printf '%s\n' "$*" >> "$TEST_HOME/calls"
  case "$1 $2" in
    "--version ") echo 'gh version test' ;;
    "auth status")
      [[ -z ${GH_TOKEN+x} ]] || return 98
      [[ $SCENARIO != still-invalid ]] &&
        [[ $SCENARIO == existing || $SCENARIO == missing-account || -f "$TEST_HOME/logged-in" ]]
      ;;
    "auth login")
      [[ $SCENARIO != cancelled ]] || return 1
      touch "$TEST_HOME/logged-in"
      ;;
    "auth token")
      [[ -z ${GH_TOKEN+x} ]] || return 98
      [[ $SCENARIO != missing-account || -f "$TEST_HOME/logged-in" ]] || return 1
      echo 'inert-test-credential'
      ;;
    "api --hostname")
      if [[ $SCENARIO == mismatch ]]; then echo wrong-user; else echo alice; fi
      ;;
    *) echo "Unexpected gh command: $*" >&2; return 99 ;;
  esac
}
_gitacct_select_files() { echo selected-files; }
_gitacct_run --no-push
result=$?
[[ $GH_TOKEN == parent-environment-token ]] || exit 97
exit "$result"
'''
        raw = subprocess.run(
            [self.bash, "-c", harness], input=b"github.com\nalice\nowner\nrepo\n",
            env=env, capture_output=True,
        )
        result = subprocess.CompletedProcess(
            raw.args, raw.returncode, raw.stdout.decode(), raw.stderr.decode()
        )
        calls = (self.directory / "calls").read_text().splitlines()
        self.assertNotIn("inert-test-credential", result.stdout + result.stderr)
        return result, calls

    def test_valid_login_checks_versions_and_status_without_login(self):
        result, calls = self.run_workflow("existing")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("git version test", result.stdout)
        self.assertIn("gh version test", result.stdout)
        self.assertIn("auth status --hostname github.com", calls)
        self.assertFalse(any(call.startswith("auth login") for call in calls))

    def test_unauthenticated_uses_official_login_and_rechecks(self):
        result, calls = self.run_workflow("new")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("auth login --hostname github.com --git-protocol https", calls)
        self.assertEqual(calls.count("auth status --hostname github.com"), 2)
        self.assertIn("may save", result.stdout)

    def test_cancelled_login_stops_before_token_or_file_operations(self):
        result, calls = self.run_workflow("cancelled")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cancelled", result.stderr)
        self.assertFalse(any(call.startswith("auth token") for call in calls))
        self.assertNotIn("selected-files", result.stdout)

    def test_wrong_account_stops_before_file_operations(self):
        result, _ = self.run_workflow("mismatch")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("verification failed", result.stderr)
        self.assertNotIn("selected-files", result.stdout)

    def test_missing_requested_account_logs_in_once(self):
        result, calls = self.run_workflow("missing-account")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls.count("auth login --hostname github.com --git-protocol https"), 1)
        self.assertEqual(calls.count("auth token --hostname github.com --user alice"), 2)

    def test_login_that_remains_invalid_stops_without_reading_token(self):
        result, calls = self.run_workflow("still-invalid")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("remains unauthenticated", result.stderr)
        self.assertFalse(any(call.startswith("auth token") for call in calls))

    def test_missing_tools_print_ubuntu_commands_without_authentication(self):
        env = os.environ.copy()
        env["SCRIPT"] = str(self.script)
        harness = r'''
source "$SCRIPT"
command() {
  if [[ $1 == -v && ( $2 == git || $2 == gh ) ]]; then return 1; fi
  builtin command "$@"
}
gh() { echo "AUTH_MUST_NOT_RUN"; return 99; }
_gitacct_check_tools
'''
        result = subprocess.run([self.bash, "-c", harness], env=env, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sudo apt update && sudo apt install -y gh", result.stderr)
        self.assertIn("sudo apt update && sudo apt install -y git", result.stderr)
        self.assertNotIn("AUTH_MUST_NOT_RUN", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
