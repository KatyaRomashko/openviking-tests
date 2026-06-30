"""
Unit tests for TaskFlow Lite (app.py).

Each test class is annotated with the review finding it covers,
sourced from review_20260329.md (reviewer: code-review agent, 2026-06-29).

Run with:  python -m pytest tests/test_app.py -v
"""

import hashlib
import inspect
import os
import pickle
import sys
import tempfile
import unittest
from unittest.mock import patch

# Make `import app` work when tests run from the project/tests/ directory.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app


def _reset_globals():
    """Clear all module-level mutable state so tests don't bleed into each other."""
    app.users.clear()
    app.tasks.clear()
    app.cache.clear()


# ===========================================================================
# CRITICAL findings
# ===========================================================================


class TestHardcodedSecrets(unittest.TestCase):
    """[CRITICAL] Hardcoded secrets committed to source — finding #1 (lines 12-14)."""

    def test_live_api_key_present_in_source(self):
        src = inspect.getsource(app)
        self.assertIn("sk-live-", src,
                      "Live API key is hardcoded in source — must be rotated and removed")

    def test_admin_password_present_in_source(self):
        src = inspect.getsource(app)
        self.assertIn("admin123", src,
                      "ADMIN_PASSWORD is hardcoded in source")

    def test_database_credentials_present_in_source(self):
        src = inspect.getsource(app)
        self.assertIn("postgresql://root:secret", src,
                      "Database URL with password is hardcoded in source")


class TestSQLInjection(unittest.TestCase):
    """[CRITICAL] SQL injection in search_tasks — finding #2 (lines 83-84)."""

    def setUp(self):
        _reset_globals()

    def test_user_input_interpolated_without_escaping(self):
        """Raw user input lands in the SQL string — no parameterisation."""
        payload = "' OR '1'='1"
        captured = []
        with patch.object(app, "run_sql", side_effect=lambda q: captured.append(q) or ""):
            app.search_tasks(payload)
        self.assertTrue(captured, "run_sql was never called")
        self.assertIn(payload, captured[0],
                      "User payload not sanitised before SQL interpolation")

    def test_destructive_payload_passes_through(self):
        """DROP TABLE payload reaches run_sql unescaped."""
        payload = "'; DROP TABLE tasks; --"
        captured = []
        with patch.object(app, "run_sql", side_effect=lambda q: captured.append(q) or ""):
            app.search_tasks(payload)
        self.assertIn("DROP TABLE tasks", captured[0])

    def test_benign_query_reaches_run_sql(self):
        """Positive: a clean search term is forwarded to run_sql."""
        captured = []
        with patch.object(app, "run_sql", side_effect=lambda q: captured.append(q) or ""):
            app.search_tasks("release")
        self.assertTrue(captured)
        self.assertIn("release", captured[0])


class TestCommandInjection(unittest.TestCase):
    """[CRITICAL] Command injection via shell=True in run_sql — finding #3 (lines 87-89)."""

    def test_subprocess_uses_shell_true(self):
        """run_sql calls subprocess with shell=True — confirms injection surface."""
        with patch("subprocess.check_output", return_value=b"") as mock_proc:
            try:
                app.run_sql("SELECT 1")
            except Exception:
                pass
            _, kwargs = mock_proc.call_args
            self.assertTrue(kwargs.get("shell"),
                            "shell=True is set — metacharacters in query reach the shell")

    def test_shell_metacharacters_not_escaped(self):
        """Semicolon and subcommands in a query pass through to the shell command string."""
        payload = "x; echo INJECTED"
        captured_cmd = []

        def fake_output(cmd, **kw):
            captured_cmd.append(cmd)
            return b""

        with patch("subprocess.check_output", side_effect=fake_output):
            try:
                app.run_sql(payload)
            except Exception:
                pass
        self.assertTrue(captured_cmd)
        self.assertIn("echo INJECTED", captured_cmd[0])


class TestArbitraryCodeViaEval(unittest.TestCase):
    """[CRITICAL] Arbitrary code execution via eval() in eval_filter — finding #4 (lines 97-98)."""

    def setUp(self):
        _reset_globals()

    def _task(self):
        return {"id": 1, "title": "t", "done": False, "priority": 0, "tags": []}

    def test_eval_executes_arbitrary_import(self):
        """Caller can import arbitrary modules — proof of unrestricted code execution."""
        result = app.eval_filter("__import__('sys').version_info.major >= 3", self._task())
        self.assertTrue(result,
                        "Arbitrary __import__ executed inside eval_filter — RCE confirmed")

    def test_eval_exposes_users_global(self):
        """The users dict is readable via the eval namespace — data exfiltration vector."""
        app.users["victim"] = {"password": "h", "role": "admin"}
        result = app.eval_filter("'victim' in users", self._task())
        self.assertTrue(result, "Global users dict accessible from eval expression")

    def test_eval_filter_positive_match(self):
        """Positive: expression matching a task attribute returns True."""
        task = self._task()
        task["priority"] = 5
        self.assertTrue(app.eval_filter("task['priority'] > 3", task))

    def test_eval_filter_negative_match(self):
        """Negative: non-matching expression returns False."""
        task = self._task()
        task["priority"] = 1
        self.assertFalse(app.eval_filter("task['priority'] > 3", task))


class TestPickleDeserialization(unittest.TestCase):
    """[CRITICAL] Insecure pickle deserialization from world-writable /tmp — finding #5 (lines 26-31)."""

    def setUp(self):
        _reset_globals()

    def test_default_load_path_is_world_writable_tmp(self):
        """Default state path is /tmp — world-writable on Linux/macOS."""
        src = inspect.getsource(app.load_state)
        self.assertIn("/tmp/", src,
                      "Default pickle path is in world-writable /tmp")

    def test_load_state_deserialises_pickle_file(self):
        """load_state uses pickle.load — a malicious file in /tmp achieves RCE."""
        state = {"users": {"planted": {"password": "h", "role": "admin"}}, "tasks": []}
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pkl") as f:
            pickle.dump(state, f)
            tmp = f.name
        try:
            app.load_state(path=tmp)
            self.assertIn("planted", app.users,
                          "Pickle state was loaded — malicious payload would execute here")
        finally:
            os.unlink(tmp)

    def test_save_state_writes_pickle(self):
        """save_state serialises with pickle — confirms the deserialisable format."""
        app.users["u"] = {"password": "h", "role": "user"}
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pkl") as f:
            tmp = f.name
        try:
            app.save_state(path=tmp)
            with open(tmp, "rb") as fh:
                data = pickle.load(fh)
            self.assertIn("u", data["users"])
        finally:
            os.unlink(tmp)


# ===========================================================================
# HIGH findings
# ===========================================================================


class TestMD5PasswordHashing(unittest.TestCase):
    """[HIGH] MD5 used for password hashing with no salt — finding #6 (lines 21-22)."""

    def test_hash_password_produces_md5_digest(self):
        pw = "hunter2"
        self.assertEqual(app.hash_password(pw), hashlib.md5(pw.encode()).hexdigest())

    def test_hash_password_has_no_salt_same_output_every_call(self):
        """Deterministic output with no salt — trivially rainbow-table attackable."""
        self.assertEqual(app.hash_password("abc"), app.hash_password("abc"))

    def test_hardcoded_passwords_match_known_md5(self):
        """admin123 and password1 are in every public rainbow table."""
        self.assertEqual(app.hash_password("admin123"),
                         hashlib.md5(b"admin123").hexdigest())
        self.assertEqual(app.hash_password("password1"),
                         hashlib.md5(b"password1").hexdigest())


class TestMutableDefaultArgument(unittest.TestCase):
    """[HIGH] Mutable default argument tags=[] in create_task — finding #7 (line 55)."""

    def setUp(self):
        _reset_globals()
        # Reset the mutable default to a known-clean empty list.
        app.create_task.__defaults__ = (0, [])
        with patch.object(app, "save_state"):
            app.register_user("alice", "pw")

    def test_tasks_without_explicit_tags_share_same_list_object(self):
        """Two tasks created without tags reference the same list — mutation corrupts both."""
        with patch.object(app, "save_state"):
            t1 = app.create_task("Task 1", "alice")
            t2 = app.create_task("Task 2", "alice")

        t1["tags"].append("bug")
        self.assertIn("bug", t2["tags"],
                      "Mutating t1 tags silently corrupted t2 tags — mutable default bug")
        self.assertIs(t1["tags"], t2["tags"],
                      "Both tasks point to the exact same list object")

    def test_explicit_tags_argument_avoids_sharing(self):
        """Positive: passing an explicit list keeps tasks independent."""
        with patch.object(app, "save_state"):
            t1 = app.create_task("Task 1", "alice", tags=["a"])
            t2 = app.create_task("Task 2", "alice", tags=["b"])

        t1["tags"].append("x")
        self.assertNotIn("x", t2["tags"])


class TestIndexBasedTaskAccessAfterDeletion(unittest.TestCase):
    """[HIGH] Index-based task access breaks after any deletion — finding #8 (lines 68-76)."""

    def setUp(self):
        _reset_globals()
        with patch.object(app, "save_state"):
            app.register_user("alice", "pw")

    def _create(self, title):
        with patch.object(app, "save_state"):
            return app.create_task(title, "alice", priority=1)

    def test_complete_task_operates_on_wrong_task_after_deletion(self):
        """After deleting task id=1, complete_task(1) silently marks task id=2 done."""
        t1 = self._create("First")   # id=1, index 0
        t2 = self._create("Second")  # id=2, index 1

        with patch.object(app, "save_state"):
            app.delete_task(t1["id"])   # tasks = [t2]; t2 is now at index 0
            result = app.complete_task(1)  # tasks[0] = t2 — wrong task completed

        self.assertEqual(result["id"], t2["id"],
                         "complete_task(1) silently completed t2 after t1 was deleted")
        self.assertTrue(result["done"])

    def test_complete_task_raises_on_out_of_range_id(self):
        """No bounds check — out-of-range id raises IndexError instead of a friendly error."""
        self._create("Only task")
        with self.assertRaises(IndexError):
            with patch.object(app, "save_state"):
                app.complete_task(999)

    def test_delete_task_raises_on_out_of_range_id(self):
        """delete_task with an invalid id raises IndexError — no error handling."""
        self._create("Only task")
        with self.assertRaises(IndexError):
            with patch.object(app, "save_state"):
                app.delete_task(999)


class TestAPIKeyLeakInReport(unittest.TestCase):
    """[HIGH] API key leaked in export_user_report return value — finding #9 (lines 92-100)."""

    def setUp(self):
        _reset_globals()
        with patch.object(app, "save_state"):
            app.register_user("bob", "pw")
            app.create_task("Work", "bob", priority=2)

    def test_report_exposes_live_api_key(self):
        report = app.export_user_report("bob")
        self.assertIn("api_key", report,
                      "api_key field must not appear in user-facing report")
        self.assertEqual(report["api_key"], app.API_KEY)

    def test_report_contains_correct_task_stats(self):
        """Positive: report returns accurate task_count and avg_priority."""
        report = app.export_user_report("bob")
        self.assertEqual(report["task_count"], 1)
        self.assertEqual(report["avg_priority"], 2.0)

    def test_report_unknown_user_raises_value_error(self):
        with self.assertRaises(ValueError):
            app.export_user_report("nobody")


class TestBackupToPathWorldWritable(unittest.TestCase):
    """[HIGH] backup_to_path uses 0o777 permissions and embeds ADMIN_PASSWORD — finding #10 (lines 109-112)."""

    def setUp(self):
        _reset_globals()

    def test_chmod_called_with_world_writable_permissions(self):
        """os.chmod is invoked with 0o777 — file is readable/writable by all users."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "bak.txt")
            open(path, "w").close()
            with patch("os.chmod") as mock_chmod:
                app.backup_to_path(path)
            mock_chmod.assert_called_once_with(path, 0o777)

    def test_backup_writes_admin_password_in_plaintext(self):
        """ADMIN_PASSWORD is written in plaintext to the world-accessible backup file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "bak.txt")
            # patch chmod so the pre-open chmod call doesn't fail on the not-yet-created file
            with patch("os.chmod"):
                app.backup_to_path(path)
            content = open(path).read()
        self.assertIn(app.ADMIN_PASSWORD, content)

    def test_no_path_validation_in_backup(self):
        """Caller-supplied path has no allowlist check — path-traversal writes are possible."""
        src = inspect.getsource(app.backup_to_path)
        self.assertNotIn("os.path.realpath", src)
        self.assertNotIn("allowlist", src)


# ===========================================================================
# MEDIUM findings
# ===========================================================================


class TestDivisionByZeroInReport(unittest.TestCase):
    """[MEDIUM] ZeroDivisionError in export_user_report for users with no tasks — finding #11 (lines 95-96)."""

    def setUp(self):
        _reset_globals()
        with patch.object(app, "save_state"):
            app.register_user("newuser", "pw")

    def test_report_raises_zero_division_for_taskless_user(self):
        """User with zero tasks triggers ZeroDivisionError — unguarded division."""
        with self.assertRaises(ZeroDivisionError):
            app.export_user_report("newuser")


class TestTaskIDCollisionAfterDeletion(unittest.TestCase):
    """[MEDIUM] Task ID collision after deletion — finding #12 (line 59)."""

    def setUp(self):
        _reset_globals()
        with patch.object(app, "save_state"):
            app.register_user("alice", "pw")

    def test_new_task_receives_duplicate_id_after_deletion(self):
        """ID counter regresses after a deletion, producing duplicate IDs."""
        with patch.object(app, "save_state"):
            t1 = app.create_task("First", "alice")   # id=1
            t2 = app.create_task("Second", "alice")  # id=2
            app.delete_task(t1["id"])                # tasks=[t2]; len=1
            t3 = app.create_task("Third", "alice")   # id = len([t2])+1 = 2 — collision

        self.assertEqual(t2["id"], t3["id"],
                         f"Duplicate IDs: t2.id={t2['id']}, t3.id={t3['id']} after t1 deleted")


# ===========================================================================
# Positive-path smoke tests (auth + task CRUD)
# ===========================================================================


class TestAuthFlow(unittest.TestCase):
    """Positive and negative authentication flows."""

    def setUp(self):
        _reset_globals()

    def test_register_and_login_success(self):
        with patch.object(app, "save_state"):
            app.register_user("charlie", "secret")
        self.assertEqual(app.authenticate("charlie", "secret"), "charlie")

    def test_login_wrong_password_returns_none(self):
        with patch.object(app, "save_state"):
            app.register_user("charlie", "secret")
        self.assertIsNone(app.authenticate("charlie", "wrong"))

    def test_login_unknown_user_returns_none(self):
        self.assertIsNone(app.authenticate("ghost", "pw"))

    def test_duplicate_registration_returns_false(self):
        with patch.object(app, "save_state"):
            app.register_user("dave", "pw")
            result = app.register_user("dave", "other")
        self.assertFalse(result)


class TestTaskCRUD(unittest.TestCase):
    """Positive and negative task CRUD flows."""

    def setUp(self):
        _reset_globals()
        with patch.object(app, "save_state"):
            app.register_user("eve", "pw")
            app.register_user("frank", "pw")

    def test_create_task_returns_correct_fields(self):
        with patch.object(app, "save_state"):
            t = app.create_task("Ship it", "eve", priority=3, tags=["release"])
        self.assertEqual(t["title"], "Ship it")
        self.assertEqual(t["owner"], "eve")
        self.assertEqual(t["priority"], 3)
        self.assertEqual(t["tags"], ["release"])
        self.assertFalse(t["done"])

    def test_assign_task_changes_owner(self):
        with patch.object(app, "save_state"):
            t = app.create_task("Reassign me", "eve")
            result = app.assign_task(t["id"], "frank")
        self.assertEqual(result["owner"], "frank")

    def test_assign_task_unknown_id_returns_none(self):
        with patch.object(app, "save_state"):
            result = app.assign_task(9999, "frank")
        self.assertIsNone(result)

    def test_complete_task_sets_done_flag(self):
        with patch.object(app, "save_state"):
            t = app.create_task("Finish me", "eve")
            completed = app.complete_task(t["id"])
        self.assertTrue(completed["done"])


if __name__ == "__main__":
    unittest.main()
