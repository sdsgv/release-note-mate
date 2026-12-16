from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from release_note_mate.cli import _write_output, collect_pull_requests
from release_note_mate.github import GitHubClient, GitHubError
from release_note_mate.notes import filter_pull_requests, render_release_notes


class FakePagedClient(GitHubClient):
    def __init__(self) -> None:
        super().__init__(token="test-token", timeout=1)
        self.paths: list[str] = []

    def get(self, path: str):
        self.paths.append(path)
        query = parse_qs(urlparse(path).query)
        page = int(query["page"][0])
        if "/compare/" in path:
            self.assert_page_size(query)
            if page == 1:
                return {
                    "status": "ahead",
                    "total_commits": 101,
                    "commits": [{"sha": f"sha-{i}"} for i in range(100)],
                }
            return {"status": "ahead", "total_commits": 101, "commits": [{"sha": "sha-100"}]}
        self.assert_page_size(query)
        if page == 1:
            return [{"number": i + 1} for i in range(100)]
        return [{"number": 101}]

    @staticmethod
    def assert_page_size(query):
        if query.get("per_page") != ["100"]:
            raise AssertionError("expected page size 100")


class ReleaseNoteMateTests(unittest.TestCase):
    def test_compare_and_associated_pr_pagination(self):
        client = FakePagedClient()
        comparison = client.compare("owner/repo", "v1", "v2")
        self.assertEqual(len(comparison["commits"]), 101)
        pulls = client.associated_pull_requests("owner/repo", "sha-1")
        self.assertEqual(len(pulls), 101)
        self.assertTrue(any("page=2" in path for path in client.paths))

    def test_compare_rejects_incomplete_and_invalid_ranges(self):
        class ResponseClient(FakePagedClient):
            def get(self, path):
                return {"status": "behind", "total_commits": 1, "commits": [{"sha": "x"}]}

        with self.assertRaisesRegex(GitHubError, "ahead"):
            ResponseClient().compare("owner/repo", "v2", "v1")

        class IncompleteClient(FakePagedClient):
            def get(self, path):
                commits = [{"sha": "x"}] if parse_qs(urlparse(path).query)["page"] == ["1"] else []
                return {"status": "ahead", "total_commits": 2, "commits": commits}

        with self.assertRaisesRegex(GitHubError, "only 1"):
            IncompleteClient().compare("owner/repo", "v1", "v2")

    def test_collect_only_merged_prs_whose_merge_commit_is_in_range(self):
        class Client:
            def compare(self, *args):
                return {"commits": [{"sha": "merge-in"}, {"sha": "other"}, {"sha": "merge-in"}]}

            def associated_pull_requests(self, repository, sha):
                if sha == "merge-in":
                    return [
                        {"number": 8, "merged_at": "now", "merge_commit_sha": "merge-in", "base": {"repo": {"full_name": repository}}, "title": "in range"},
                        {"number": 9, "merged_at": "now", "merge_commit_sha": "outside", "base": {"repo": {"full_name": repository}}, "title": "outside"},
                    ]
                return [
                    {"number": 10, "merged_at": "now", "merge_commit_sha": "other", "base": {"repo": {"full_name": "fork/other"}}, "title": "wrong base"}
                ]

        pulls = collect_pull_requests("owner/repo", "v1", "v2", Client())
        self.assertEqual([pull["number"] for pull in pulls], [8])

    def test_label_filters_and_safe_markdown_rendering(self):
        pulls = [
            {"number": 2, "title": "Feature **text**\n## injected", "labels": [{"name": " feat "}]},
            {"number": 1, "title": "Bug", "labels": [{"name": "BUG"}]},
        ]
        self.assertEqual(len(filter_pull_requests(pulls, ["  "])), 2)
        selected = filter_pull_requests(pulls, [" FEAT "])
        self.assertEqual(len(selected), 1)
        markdown = render_release_notes("owner/repo", "base`x", "head", selected)
        self.assertIn("## Features / 新功能", markdown)
        self.assertNotIn("## injected", markdown)
        self.assertIn("&amp;", render_release_notes("owner/repo", "base", "A & B", []))

    def test_atomic_write_preserves_existing_file_on_replace_error(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "release.md"
            target.write_text("original", encoding="utf-8")
            with patch("release_note_mate.cli.os.replace", side_effect=OSError("simulated")):
                with self.assertRaises(OSError):
                    _write_output(str(target), "new")
            self.assertEqual(target.read_text(encoding="utf-8"), "original")
            self.assertEqual(list(Path(directory).glob("*.tmp")), [])

    def test_reject_invalid_timeouts(self):
        for timeout in (0, -1, math.nan, math.inf):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                GitHubClient(timeout=timeout)


if __name__ == "__main__":
    unittest.main()
