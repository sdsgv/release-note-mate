"""Regression tests for API errors, command exit codes, and untrusted text."""

import contextlib
import io
import json
import tempfile
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from unittest.mock import patch

from release_note_mate.cli import main, _write_output
from release_note_mate.github import GitHubClient, GitHubError
from release_note_mate.notes import render_release_notes, filter_pull_requests


def response(value):
    return io.BytesIO(json.dumps(value).encode("utf-8"))


def http_error(code, headers=None):
    message = Message()
    for key, value in (headers or {}).items():
        message[key] = value
    return urllib.error.HTTPError(
        "https://api.github.com/test", code, "failure", message,
        io.BytesIO(b'{"message":"simulated failure"}'),
    )


class ApiTests(unittest.TestCase):
    def test_transient_error_retries_then_succeeds(self):
        with patch("release_note_mate.github.urllib.request.urlopen", side_effect=[http_error(503), response({"ok": True})]) as request, patch("release_note_mate.github.time.sleep") as sleep:
            self.assertEqual(GitHubClient(token="fake").get("/test"), {"ok": True})
        self.assertEqual(request.call_count, 2)
        sleep.assert_called_once_with(0.5)

    def test_network_failure_has_bounded_retries(self):
        with patch("release_note_mate.github.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")) as request, patch("release_note_mate.github.time.sleep"):
            with self.assertRaisesRegex(GitHubError, "Could not reach"):
                GitHubClient(token="fake").get("/test")
        self.assertEqual(request.call_count, 4)

    def test_authentication_failure_is_not_retried(self):
        with patch("release_note_mate.github.urllib.request.urlopen", side_effect=http_error(401)) as request, patch("release_note_mate.github.time.sleep") as sleep:
            with self.assertRaisesRegex(GitHubError, "HTTP 401"):
                GitHubClient(token="fake").get("/test")
        self.assertEqual(request.call_count, 1)
        sleep.assert_not_called()

    def test_long_retry_after_does_not_retry_early(self):
        with patch("release_note_mate.github.urllib.request.urlopen", side_effect=http_error(429, {"Retry-After": "60"})) as request, patch("release_note_mate.github.time.sleep") as sleep:
            with self.assertRaisesRegex(GitHubError, "60 seconds"):
                GitHubClient(token="fake").get("/test")
        self.assertEqual(request.call_count, 1)
        sleep.assert_not_called()

    def test_http_date_and_reset_time(self):
        with patch("release_note_mate.github.time.time", return_value=0):
            self.assertEqual(GitHubClient._retry_delay({"Retry-After": "Thu, 01 Jan 1970 00:00:05 GMT"}, 0, False), 5)
            self.assertEqual(GitHubClient._retry_delay({"X-RateLimit-Reset": "8"}, 0, True), 8)

    def test_invalid_json_has_clear_error(self):
        with patch("release_note_mate.github.urllib.request.urlopen", return_value=io.BytesIO(b"not json")):
            with self.assertRaisesRegex(GitHubError, "invalid JSON"):
                GitHubClient(token="fake").get("/test")

    def test_repeated_comparison_pages_fail(self):
        client = GitHubClient(token="fake")
        with patch.object(client, "get", return_value={"status": "ahead", "total_commits": 101, "commits": [{"sha": "same"}]}) as request:
            with self.assertRaisesRegex(GitHubError, "Repeated commits"):
                client.compare("owner/repo", "base", "head")
        self.assertEqual(request.call_count, 2)

    def test_repeated_pr_pages_fail(self):
        client = GitHubClient(token="fake")
        with patch.object(client, "get", return_value=[{"number": n} for n in range(1, 101)]):
            with self.assertRaisesRegex(GitHubError, "Repeated pull requests"):
                client.associated_pull_requests("owner/repo", "sha")

    def test_identical_refs_return_empty_comparison(self):
        client = GitHubClient(token="fake")
        with patch.object(client, "get", return_value={"status": "identical", "total_commits": 0, "commits": []}):
            self.assertEqual(client.compare("owner/repo", "v1", "v1")["commits"], [])


class CliTests(unittest.TestCase):
    def test_invalid_arguments_fail_before_network(self):
        for args in (["bad", "v1", "v2"], ["owner/repo", "", "v2"], ["owner/repo", "v1", "v2", "--timeout", "nan"], ["owner/repo", "v1\n", "v2"]):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), patch("release_note_mate.cli.GitHubClient") as client:
                with self.assertRaises(SystemExit) as error:
                    main(args)
                self.assertEqual(error.exception.code, 2)
                client.assert_not_called()

    def test_api_failure_exit_code(self):
        with contextlib.redirect_stderr(io.StringIO()) as stderr, patch("release_note_mate.cli.collect_pull_requests", side_effect=GitHubError("offline")):
            self.assertEqual(main(["owner/repo", "v1", "v2"]), 1)
        self.assertIn("offline", stderr.getvalue())

    def test_main_writes_filtered_utf8_file(self):
        pulls = [
            {"number": 1, "title": "修复", "labels": [{"name": "bug"}]},
            {"number": 2, "title": "skip this", "labels": [{"name": "skip-changelog"}]},
        ]
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "notes.md"
            with patch("release_note_mate.cli.collect_pull_requests", return_value=pulls):
                self.assertEqual(main(["owner/repo", "v1", "v2", "--exclude-label", "skip-changelog", "-o", str(target)]), 0)
            content = target.read_text(encoding="utf-8")
            self.assertIn("修复", content)
            self.assertNotIn("skip this", content)
            self.assertNotIn(b"\r\n", target.read_bytes())

    def test_successful_atomic_write_and_missing_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "notes.md"
            _write_output(str(target), "中文\n")
            self.assertEqual(target.read_bytes(), "中文\n".encode())
            with self.assertRaises(OSError):
                _write_output(str(Path(directory) / "missing" / "notes.md"), "new")

    def test_html_titles_are_escaped(self):
        markdown = render_release_notes("owner/repo", "v1", "v2", [{"number": 1, "title": '<img src=x onerror="bad"> &copy;', "labels": []}])
        self.assertNotIn("<img", markdown)
        self.assertIn("&lt;img", markdown)
        self.assertIn("&amp;copy;", markdown)

    def test_title_fallback_and_ref_backticks(self):
        markdown = render_release_notes("owner/repo", "base`ref", "v2", [{"number": 1, "title": " \n\x00", "labels": []}])
        self.assertIn("Untitled pull request", markdown)
        self.assertIn("`` base`ref ``", markdown)

    def test_exclusion_wins_over_inclusion(self):
        pulls = [{"labels": [{"name": "feat"}, {"name": "skip-changelog"}]}]
        self.assertEqual(filter_pull_requests(pulls, ["feat"], ["skip-changelog"]), [])


if __name__ == "__main__":
    unittest.main()
