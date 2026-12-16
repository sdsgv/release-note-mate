"""Minimal GitHub API client used by ReleaseNote Mate."""

from __future__ import annotations

import json
import math
import os
import time
from datetime import timezone
from email.utils import parsedate_to_datetime
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from . import __version__


class GitHubError(RuntimeError):
    """Raised when GitHub returns an error or an unexpected response."""


class GitHubClient:
    def __init__(self, token: str | None = None, timeout: float = 20.0) -> None:
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be a finite number greater than zero")
        self.token = token or os.environ.get("GITHUB_TOKEN")
        self.timeout = timeout

    def get(self, path: str) -> Any:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"release-note-mate/{__version__}",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = urllib.request.Request(
            f"https://api.github.com{path}", headers=headers
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                try:
                    message = json.loads(detail).get("message", detail)
                except (json.JSONDecodeError, AttributeError):
                    message = detail or exc.reason
                retryable = exc.code in {429, 500, 502, 503, 504}
                rate_limited = exc.code == 403 and (
                    exc.headers.get("X-RateLimit-Remaining") == "0"
                    or exc.headers.get("Retry-After") is not None
                )
                if attempt < 3 and (retryable or rate_limited):
                    delay = self._retry_delay(exc.headers, attempt, rate_limited)
                    if delay > 10:
                        raise GitHubError(
                            f"GitHub requires waiting {math.ceil(delay)} seconds before "
                            "retrying; automatic waits are limited to 10 seconds. Try later."
                        ) from exc
                    time.sleep(delay)
                    continue
                raise GitHubError(f"GitHub API returned HTTP {exc.code}: {message}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt < 3:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise GitHubError(f"Could not reach GitHub: {exc}") from exc
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise GitHubError("GitHub returned invalid JSON or text encoding") from exc
        raise GitHubError("GitHub request failed after retries")

    @staticmethod
    def _retry_delay(headers: Any, attempt: int, rate_limited: bool) -> float:
        """Honor server retry guidance without shortening the requested wait."""
        delays = [0.5 * (2**attempt)]
        retry_after = headers.get("Retry-After")
        if retry_after:
            try:
                delay = float(retry_after)
            except ValueError:
                try:
                    when = parsedate_to_datetime(retry_after)
                    if when.tzinfo is None:
                        when = when.replace(tzinfo=timezone.utc)
                    delay = when.timestamp() - time.time()
                except (ValueError, TypeError, OverflowError):
                    delay = 0.0
            if math.isfinite(delay):
                delays.append(max(0.0, delay))
        if rate_limited:
            try:
                reset = float(headers.get("X-RateLimit-Reset", "0"))
            except (TypeError, ValueError):
                reset = 0.0
            if math.isfinite(reset):
                delays.append(max(0.0, reset - time.time()))
        return max(delays)

    def compare(self, repository: str, base: str, head: str) -> dict[str, Any]:
        repo = urllib.parse.quote(repository, safe="/")
        refs = f"{urllib.parse.quote(base, safe='')}...{urllib.parse.quote(head, safe='')}"
        commits: list[dict[str, Any]] = []
        seen_shas: set[str] = set()
        page = 1
        total: int | None = None
        while total is None or len(commits) < total:
            query = urllib.parse.urlencode({"per_page": 100, "page": page})
            result = self.get(f"/repos/{repo}/compare/{refs}?{query}")
            if not isinstance(result, dict) or not isinstance(result.get("commits"), list):
                raise GitHubError("GitHub returned an unexpected compare response")
            page_commits = result["commits"]
            status = result.get("status")
            if status not in {"ahead", "identical"}:
                raise GitHubError(
                    "The head ref must be identical to or ahead of base; "
                    "behind or diverged release ranges are not supported"
                )
            reported_total = result.get("total_commits")
            if type(reported_total) is not int or reported_total < 0:
                raise GitHubError("GitHub returned an invalid commit count")
            if total is None:
                total = reported_total
            elif total != reported_total:
                raise GitHubError("The comparison changed while commits were being fetched")
            if not page_commits:
                break
            for commit in page_commits:
                if not isinstance(commit, dict) or not isinstance(commit.get("sha"), str) or not commit["sha"]:
                    raise GitHubError("GitHub returned a commit without a valid SHA")
                if commit["sha"] in seen_shas:
                    raise GitHubError("Repeated commits in comparison pages; refs may have moved")
                seen_shas.add(commit["sha"])
                commits.append(commit)
            if len(commits) > total:
                raise GitHubError("GitHub returned more commits than the reported total")
            page += 1
        if total is not None and len(commits) < total:
            raise GitHubError(
                f"The comparison contains {total} commits, but only {len(commits)} "
                "were returned across all pages. Try a smaller release range."
            )
        return {"commits": commits, "total_commits": total or 0}

    def associated_pull_requests(
        self, repository: str, commit_sha: str
    ) -> list[dict[str, Any]]:
        repo = urllib.parse.quote(repository, safe="/")
        sha = urllib.parse.quote(commit_sha, safe="")
        query_base = f"/repos/{repo}/commits/{sha}/pulls"
        pulls: list[dict[str, Any]] = []
        page = 1
        seen_numbers: set[int] = set()
        while True:
            query = urllib.parse.urlencode({"per_page": 100, "page": page})
            result = self.get(f"{query_base}?{query}")
            if not isinstance(result, list):
                raise GitHubError("GitHub returned an unexpected pull request response")
            for item in result:
                if not isinstance(item, dict) or type(item.get("number")) is not int:
                    raise GitHubError("GitHub returned a pull request without a valid number")
                if item["number"] in seen_numbers:
                    raise GitHubError("Repeated pull requests in paginated GitHub response")
                seen_numbers.add(item["number"])
                pulls.append(item)
            if len(result) < 100:
                break
            page += 1
        return pulls
