"""Render a reviewable bilingual Markdown release note."""

from __future__ import annotations

import re
from collections import OrderedDict
from html import escape
from typing import Any
from urllib.parse import quote

CATEGORIES = [
    ("Features / 新功能", {"feature", "enhancement", "feat"}),
    ("Fixes / 修复", {"bug", "fix", "bugfix"}),
    ("Documentation / 文档", {"documentation", "docs"}),
    ("Maintenance / 维护", {"maintenance", "dependencies", "chore"}),
    ("Other changes / 其他变更", set()),
]


def _labels(pull: dict[str, Any]) -> set[str]:
    values = pull.get("labels", [])
    if not isinstance(values, list):
        return set()
    return {
        str(label.get("name", "")).strip().casefold()
        for label in values
        if isinstance(label, dict) and label.get("name")
    }


def _category(pull: dict[str, Any]) -> str:
    labels = _labels(pull)
    for name, recognized in CATEGORIES[:-1]:
        if labels & recognized:
            return name
    return CATEGORIES[-1][0]


def _markdown_text(value: str) -> str:
    """Escape Markdown control characters and keep contributor text on one line."""
    single_line = " ".join(value.splitlines())
    single_line = "".join(char for char in single_line if char.isprintable())
    single_line = escape(single_line, quote=False)
    return re.sub(r"([\\`*_{}\[\]()#+.!|>~-])", r"\\\1", single_line).strip()


def _code_span(value: str) -> str:
    """Render a short identifier without allowing it to break out of code spans."""
    safe = " ".join(value.splitlines())
    safe = "".join(char for char in safe if char.isprintable())
    runs = [len(match.group()) for match in re.finditer(r"`+", safe)]
    fence = "`" * (max(runs, default=0) + 1)
    return f"{fence} {safe} {fence}"


def _pull_url(repository: str, number: Any) -> str:
    repo = "/".join(quote(part, safe="") for part in repository.split("/"))
    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        return f"https://github.com/{repo}"
    return f"https://github.com/{repo}/pull/{number}"


def render_release_notes(
    repository: str,
    base: str,
    head: str,
    pulls: list[dict[str, Any]],
) -> str:
    groups: OrderedDict[str, list[dict[str, Any]]] = OrderedDict(
        (name, []) for name, _ in CATEGORIES
    )
    for pull in pulls:
        groups[_category(pull)].append(pull)

    safe_head = _markdown_text(head)
    safe_repository = _code_span(repository)
    safe_base = _code_span(base)
    safe_head_ref = _code_span(head)
    lines = [
        f"# Release notes: {safe_head} / 发布说明：{safe_head}",
        "",
        f"Changes from {safe_base} to {safe_head_ref} in {safe_repository}.",
        "",
    ]
    populated = False
    for category, items in groups.items():
        if not items:
            continue
        populated = True
        lines.extend((f"## {category}", ""))
        for pull in sorted(
            items,
            key=lambda item: (
                item.get("number") if isinstance(item.get("number"), int) and not isinstance(item.get("number"), bool) else 0,
                str(item.get("title") or "").casefold(),
            ),
        ):
            number = pull.get("number", "?")
            number_label = (
                str(number)
                if isinstance(number, int) and not isinstance(number, bool) and number > 0
                else "?"
            )
            title = _markdown_text(str(pull.get("title") or "")) or "Untitled pull request"
            url = _pull_url(repository, number)
            lines.append(f"- {title} ([#{number_label}]({url}))")
        lines.append("")
    if not populated:
        lines.extend(("No matching merged pull requests found. / 没有找到匹配的已合并 Pull Request。", ""))
    return "\n".join(lines).rstrip() + "\n"


def filter_pull_requests(
    pulls: list[dict[str, Any]],
    include_labels: list[str] | None = None,
    exclude_labels: list[str] | None = None,
) -> list[dict[str, Any]]:
    include = {label.strip().casefold() for label in (include_labels or []) if label.strip()}
    exclude = {label.strip().casefold() for label in (exclude_labels or []) if label.strip()}
    selected = []
    for pull in pulls:
        labels = _labels(pull)
        if include and not (labels & include):
            continue
        if labels & exclude:
            continue
        selected.append(pull)
    return selected
