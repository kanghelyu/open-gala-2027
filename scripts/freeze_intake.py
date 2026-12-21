#!/usr/bin/env python3
"""Trusted freeze job for 2027 AI 村晚.

Run only from the default branch's trusted code (scheduled workflow or manual
workflow_dispatch). It reads PR metadata through the GitHub REST API, fetches
candidate YAML files immutably by commit SHA, validates them in-process with
``validate_entry``, applies the one-account / 120-slot rules, and writes:

    review/queue.json
    review/freeze-manifest.json
    review/STATUS.md

before the freeze: no write (scheduled job is a no-op, exit 0). The 00:00
Asia/Shanghai boundary is a gate for running the freeze, not an eligibility
timestamp: eligibility is decided ONLY by each PR's immutable server
``created_at`` compared with 2027-01-09 23:59:59 +08:00. Freeze is one-shot:
an existing manifest is never overwritten; use a reviewed code fix and a
transparent correction if a published artifact is wrong.

Network failures while listing PRs/files or fetching raw YAML abort the run
without writing anything, so a transient outage cannot quietly mark an entry
invalid. Only a definitive "unavailable" answer (missing/deleted fork, 404,
file > 64 KiB) is recorded as an invalid entry.

Exit codes: 0 success / not-yet / already frozen; 1 fatal error (nothing written);
2 usage/refused invocation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from classify_pr import (
    CAPACITY,
    DEADLINE_ISO,
    DEADLINE_UTC,
    INTAKE_OPENS_ISO,
    REVIEW_START_ISO,
    REVIEW_START_UTC,
    format_utc,
    inspect_pr,
    parse_utc_iso8601,
)
from validate_entry import (
    MAX_FILE_BYTES,
    _err,
    parse_yaml_bytes,
    safe_label,
    validate_entry,
)

SCRIPT_VERSION = "1.0.0"
QUEUE_SCHEMA_VERSION = 1
MANIFEST_SCHEMA_VERSION = 1
MAX_PR_PAGES = 500
MAX_FILE_PAGES = 100
REST_TIMEOUT = 30
RAW_TIMEOUT = 30
USER_AGENT = "open-gala-2027-freeze/1.0 (trusted scheduled intake freeze)"

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
RAW_BASE = "https://raw.githubusercontent.com"
DEFAULT_API = "https://api.github.com"


class SubmissionUnavailable(Exception):
    """Definitive reason the YAML cannot be fetched (recorded as invalid)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class GitHubAPIError(RuntimeError):
    """Transient/fatal GitHub failure; aborts the freeze without writing."""

    def __init__(self, message: str, status: int | None = None, url: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.url = url


# --------------------------------------------------------------------------
# Pure queue builder
# --------------------------------------------------------------------------


def _entry_record(
    pr: dict[str, Any],
    *,
    status: str,
    reasons: list[dict[str, str]],
    entry: dict[str, Any] | None = None,
    filename: str | None = None,
    file_sha256: str | None = None,
    pr_author: str | None = None,
    pr_created_at: str | None = None,
    rank: int | None = None,
    waitlist_rank: int | None = None,
) -> dict[str, Any]:
    """Build one whitelisted public queue record. Never includes contact_email."""
    number = pr.get("number") if isinstance(pr.get("number"), int) else None
    head = pr.get("head") if isinstance(pr.get("head"), dict) else {}
    head_sha = head.get("sha") if isinstance(head.get("sha"), str) and SHA_RE.fullmatch(head["sha"]) else None
    head_repo_obj = head.get("repo") if isinstance(head.get("repo"), dict) else None
    head_repo = None
    if head_repo_obj and isinstance(head_repo_obj.get("full_name"), str) and REPO_RE.fullmatch(head_repo_obj["full_name"]):
        head_repo = head_repo_obj["full_name"]
    if entry is not None:
        title = entry["title"]
        declared = entry["declared_duration_seconds"]
        video_url = entry["video_url"]
        download_url = entry["download_url"]
        language = entry["language"]
        excerpt_permission = entry["excerpt_permission"]
        excerpt_length = entry["excerpt_length_seconds"]
    else:
        title = safe_label(pr.get("title", ""), 200)
        declared = None
        video_url = None
        download_url = None
        language = None
        excerpt_permission = None
        excerpt_length = None
    return {
        "pr_number": number,
        "pr_created_at": pr_created_at,
        "author_login": pr_author,
        "pr_url": f"https://github.com/{{repo}}/pull/{number}" if number is not None else None,
        "head_sha": head_sha,
        "head_repo": head_repo,
        "filename": filename,
        "file_sha256": file_sha256,
        "title": title,
        "declared_duration_seconds": declared,
        "video_url": video_url,
        "download_url": download_url,
        "language": language,
        "excerpt_permission": excerpt_permission,
        "excerpt_length_seconds": excerpt_length,
        "status": status,
        "rank": rank,
        "waitlist_rank": waitlist_rank,
        "reasons": reasons,
    }


def _reason(code: str, field: str, message: str) -> dict[str, str]:
    return _err(code, field, message)


def _sort_key(pr: dict[str, Any]) -> tuple[datetime, int]:
    """created_at ascending, then PR number; unparseable metadata sorts last."""
    try:
        dt = parse_utc_iso8601(pr.get("created_at")) if isinstance(pr, dict) else None
    except ValueError:
        dt = None
    number = pr.get("number") if isinstance(pr, dict) and isinstance(pr.get("number"), int) else 10**12
    return (dt or datetime(9999, 12, 31, tzinfo=timezone.utc), number)


def evaluate_intake(
    pulls: list[dict[str, Any]],
    *,
    files_for: Callable[[dict[str, Any]], list[dict[str, Any]]],
    content_for: Callable[[dict[str, Any], str], bytes],
    now: datetime,
    repo: str,
    source_commit: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build (queue, manifest) from GitHub-shaped data without touching disk.

    ``files_for(pr)`` returns the full ``/pulls/{n}/files`` list (all pages).
    ``content_for(pr, filename)`` returns raw YAML bytes or raises
    ``SubmissionUnavailable`` for a definitive unavailable answer; any other
    exception aborts the evaluation (caller must not write artifacts).
    ``now`` must be timezone-aware and at/after review_start; it becomes
    ``frozen_at`` and does not influence eligibility.
    """
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    if now < REVIEW_START_UTC:
        raise ValueError("freeze cannot run before review_start 2027-01-09T16:00:00Z")
    if not isinstance(repo, str) or not REPO_RE.fullmatch(repo):
        raise ValueError("repo must look like owner/name")
    if source_commit is not None and not SHA_RE.fullmatch(source_commit):
        raise ValueError("source_commit must be a 40-character lowercase hex SHA")

    ordered_pulls = sorted([p for p in pulls if isinstance(p, dict)], key=_sort_key)
    pending_valid: list[dict[str, Any]] = []
    entries: list[dict[str, Any]] = []

    def add_record(record_fields: dict[str, Any], sort_pr: dict[str, Any]) -> None:
        record = _entry_record(sort_pr, **record_fields)
        entries.append(record)

    for pr in ordered_pulls:
        meta = inspect_pr(pr, files=None)
        pr_number = pr.get("number") if isinstance(pr.get("number"), int) else None
        pr_author = meta.get("pr_author")
        created_iso = meta.get("pr_created_at")
        state = meta["state"]
        if state != "eligible":
            # late / pre_intake / draft / closed / merged / invalid metadata.
            status = state  # these names are also queue entry statuses
            add_record(
                {
                    "status": status,
                    "reasons": meta["errors"],
                    "pr_author": pr_author,
                    "pr_created_at": created_iso,
                },
                pr,
            )
            continue

        # Confirm the changed-file rule before touching file contents.
        try:
            files = files_for(pr)
        except Exception as exc:  # noqa: BLE001 - classify unexpected client failures
            if isinstance(exc, (GitHubAPIError, KeyboardInterrupt)):
                raise
            raise GitHubAPIError(f"cannot list files for PR #{pr_number}: {exc}") from exc
        checked = inspect_pr(pr, files=files)
        if checked["state"] != "eligible":
            add_record(
                {
                    "status": checked["state"],
                    "reasons": checked["errors"],
                    "filename": checked.get("filename"),
                    "pr_author": pr_author,
                    "pr_created_at": created_iso,
                },
                pr,
            )
            continue

        filename = checked["filename"]
        try:
            raw = content_for(pr, filename)
        except SubmissionUnavailable as exc:
            add_record(
                {
                    "status": "invalid",
                    "reasons": [_reason(exc.code, "file", exc.message)],
                    "filename": filename,
                    "pr_author": pr_author,
                    "pr_created_at": created_iso,
                },
                pr,
            )
            continue

        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if not isinstance(raw, (bytes, bytearray)):
            raise GitHubAPIError(f"content_for returned non-bytes for PR #{pr_number}")
        raw = bytes(raw)
        file_digest = hashlib.sha256(raw).hexdigest()

        if len(raw) > MAX_FILE_BYTES:
            add_record(
                {
                    "status": "invalid",
                    "reasons": [_reason("file_too_large", "file", f"报名表文件超过 {MAX_FILE_BYTES // 1024} KiB 上限。")],
                    "filename": filename,
                    "file_sha256": file_digest,
                    "pr_author": pr_author,
                    "pr_created_at": created_iso,
                },
                pr,
            )
            continue

        data, parse_errors = parse_yaml_bytes(raw)
        if parse_errors:
            add_record(
                {
                    "status": "invalid",
                    "reasons": parse_errors,
                    "filename": filename,
                    "file_sha256": file_digest,
                    "pr_author": pr_author,
                    "pr_created_at": created_iso,
                },
                pr,
            )
            continue
        validation = validate_entry(data, filename=filename, pr_author=pr_author)
        if not validation["ok"]:
            reasons = validation["errors"][:25]
            if len(validation["errors"]) > 25:
                reasons.append(_reason("more_errors", "", f"另有 {len(validation['errors']) - 25} 项错误未逐条列出；请运行校验脚本查看全部。"))
            add_record(
                {
                    "status": "invalid",
                    "reasons": reasons,
                    "filename": filename,
                    "file_sha256": file_digest,
                    "pr_author": pr_author,
                    "pr_created_at": created_iso,
                },
                pr,
            )
            continue

        entry = validation["entry"]
        pending_valid.append(
            {
                "pr": pr,
                "entry": entry,
                "filename": filename,
                "file_sha256": file_digest,
                "pr_author": pr_author,
                "pr_created_at": created_iso,
                "status": "pending",
                "reasons": [],
                "rank": None,
                "waitlist_rank": None,
            }
        )

    # One account = one entry. "earliest valid PR at freeze counts": validity was
    # decided above, so an earlier invalid/closed/draft PR does NOT consume the
    # account's slot; the first valid PR in (created_at, number) order does.
    seen_accounts: set[str] = set()
    entered_count = 0
    waitlist_count = 0
    for item in pending_valid:
        account = item["pr_author"].lower()
        if account in seen_accounts:
            item["status"] = "duplicate"
            item["reasons"] = [
                _reason(
                    "duplicate_account",
                    "author",
                    "同一 GitHub 账号在冻结时已有更早的有效投稿；一个账号只计一个有效节目，本 PR 按重复投稿处理。",
                )
            ]
        else:
            seen_accounts.add(account)
            if entered_count < CAPACITY:
                entered_count += 1
                item["status"] = "entered_review"
                item["rank"] = entered_count
            else:
                waitlist_count += 1
                item["status"] = "waitlist"
                item["waitlist_rank"] = waitlist_count

    # Pending-valid records are appended after excluded ones; rebuild all in global
    # (created_at, pr_number) order so queue order is deterministic and transparent.
    all_items: list[tuple[tuple[datetime, int], dict[str, Any]]] = []
    valid_by_number: dict[int, dict[str, Any]] = {}
    for item in pending_valid:
        valid_by_number[item["pr"].get("number")] = item

    # entries currently holds excluded records in sorted order; assign queue-level
    # ranks later, then sort the final list by the same sort key.
    excluded_iter = iter(entries)
    final_entries: list[tuple[tuple[datetime, int], dict[str, Any]]] = []
    # Re-walk ordered pulls and consume either the valid pending record or the
    # already-built excluded record for that PR, preserving global ordering.
    excluded_by_number: dict[Any, list[dict[str, Any]]] = {}
    for rec in entries:
        excluded_by_number.setdefault(rec["pr_number"], []).append(rec)
    for pr in ordered_pulls:
        number = pr.get("number") if isinstance(pr.get("number"), int) else None
        if number in valid_by_number and number is not None:
            item = valid_by_number[number]
            rec = _entry_record(
                pr,
                status=item["status"],
                reasons=item["reasons"],
                entry=item["entry"],
                filename=item["filename"],
                file_sha256=item["file_sha256"],
                pr_author=item["pr_author"],
                pr_created_at=item["pr_created_at"],
                rank=item["rank"],
                waitlist_rank=item["waitlist_rank"],
            )
        else:
            bucket = excluded_by_number.get(number)
            if not bucket:
                # Extremely defensive: should not happen because every PR yielded
                # exactly one record above. Skip rather than invent data.
                continue
            rec = bucket.pop(0)
        final_entries.append((_sort_key(pr), rec))
    final_entries.sort(key=lambda pair: pair[0])
    entries = [rec for _, rec in final_entries]

    # Fill canonical PR URLs now that repo is known.
    for rec in entries:
        number = rec.get("pr_number")
        rec["pr_url"] = f"https://github.com/{repo}/pull/{number}" if isinstance(number, int) else None

    invalid_count = sum(
        1 for rec in entries if rec["status"] not in ("entered_review", "waitlist", "late")
    )
    late_count = sum(1 for rec in entries if rec["status"] == "late")
    received_total = len(entries)
    eligible_count = entered_count + waitlist_count
    if received_total != eligible_count + invalid_count + late_count:
        raise AssertionError("internal count invariant violated")

    entered_prs = [rec["pr_number"] for rec in entries if rec["status"] == "entered_review"]
    waitlist_prs = [rec["pr_number"] for rec in entries if rec["status"] == "waitlist"]
    excluded_prs = [
        rec["pr_number"] for rec in entries if rec["status"] not in ("entered_review", "waitlist")
    ]
    counts = {
        "received_total": received_total,
        "eligible_count": eligible_count,
        "entered_review_count": entered_count,
        "waitlist_count": waitlist_count,
        "invalid_count": invalid_count,
        "late_count": late_count,
        "excluded_count": invalid_count + late_count,
    }
    frozen_at = format_utc(now.astimezone(timezone.utc))
    queue: dict[str, Any] = {
        "schema_version": QUEUE_SCHEMA_VERSION,
        "status": "frozen",
        "repo": repo,
        "frozen_at": frozen_at,
        "intake_opens": INTAKE_OPENS_ISO,
        "cutoff": DEADLINE_ISO,
        "review_start": REVIEW_START_ISO,
        "intake_opens_local": "2026-12-20 00:00:00 Asia/Shanghai",
        "cutoff_local": "2027-01-09 23:59:59 Asia/Shanghai",
        "review_start_local": "2027-01-10 00:00:00 Asia/Shanghai",
        "terms_version": "1.1",
        "capacity": CAPACITY,
        "source_commit": source_commit,
        "script": "scripts/freeze_intake.py",
        "script_version": SCRIPT_VERSION,
        "counts": counts,
        "entered_review_prs": entered_prs,
        "waitlist_prs": waitlist_prs,
        "excluded_prs": excluded_prs,
        "entries": entries,
    }
    queue_bytes = serialize_queue(queue)
    manifest: dict[str, Any] = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "status": "frozen",
        "repo": repo,
        "frozen_at": frozen_at,
        "intake_opens": INTAKE_OPENS_ISO,
        "cutoff": DEADLINE_ISO,
        "review_start": REVIEW_START_ISO,
        "queue_path": "review/queue.json",
        "queue_sha256": hashlib.sha256(queue_bytes).hexdigest(),
        "queue_bytes": len(queue_bytes),
        "counts": counts,
        "capacity": CAPACITY,
        "terms_version": "1.1",
        "source_commit": source_commit,
        "script": "scripts/freeze_intake.py",
        "script_version": SCRIPT_VERSION,
    }
    return queue, manifest


def serialize_queue(queue: dict[str, Any]) -> bytes:
    """Canonical bytes used for both writing and the manifest hash."""
    return (json.dumps(queue, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def serialize_manifest(manifest: dict[str, Any]) -> bytes:
    return (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def render_status_md(queue: dict[str, Any], manifest: dict[str, Any], *, queue_path: str = "review/queue.json") -> str:
    counts = queue["counts"]
    lines = [
        "# 审核队列状态",
        "",
        "**已冻结 · 审核队列已锁定**",
        "",
        f"- 冻结时间（UTC）：`{queue['frozen_at']}`",
        f"- 截止时间：`{queue['cutoff']}`（2027-01-09 23:59:59 Asia/Shanghai）",
        f"- 审核开始：`{queue['review_start']}`（2027-01-10 00:00:00 Asia/Shanghai）",
        "- 资格时间戳：PR 的 GitHub 服务器 `created_at`；不使用本地时间、运行时间或 `updated_at`。",
        "- 冻结后不再接收新报名，也不会自动改动本队列。若确需更正，须按 TERMS.md 与 docs/RULES.md 的透明更正流程，由维护者复核并公告。",
        "",
        "## 冻结计数",
        "",
        "| 项目 | 数量 |",
        "| --- | ---: |",
        f"| 收到的 PR 总数 | {counts['received_total']} |",
        f"| 有效投稿（进入审核 + 候补） | {counts['eligible_count']} |",
        f"| 进入审核（上限 {CAPACITY}） | {counts['entered_review_count']} |",
        f"| 候补（按 created_at 排序） | {counts['waitlist_count']} |",
        f"| 不合格（不含逾期） | {counts['invalid_count']} |",
        f"| 逾期（`created_at` 晚于截止） | {counts['late_count']} |",
        "",
        "## 下一步",
        "",
        "1. 三名评委按 [docs/REVIEW.md](../docs/REVIEW.md) 独立评审；评委只看匿名评审副本，不看本队列中的作者字段。",
        "2. 2027-02-03 发布正式节目单与公开评分表。",
        "3. 2027-02-05 20:00（Asia/Shanghai）线上放映；目标时长 4:00:00。",
        "4. 放映目标与补位规则见 [docs/BROADCAST.md](../docs/BROADCAST.md) 与 [TERMS.md](../TERMS.md)。",
        "",
        "## 数据文件",
        "",
        f"- 透明队列：[{queue_path}](queue.json)",
        "- 冻结清单：[review/freeze-manifest.json](freeze-manifest.json)",
        f"- 队列 SHA-256：`{manifest['queue_sha256']}`",
        "- 机器校验：`python scripts/audit_frozen.py --output-dir .`",
        "",
        "> 说明：队列包含公开 PR 的作者登录名与公开视频链接，仅用于透明记录；评委评分时应使用去除作者身份的匿名评审副本，不能直接依据本队列评分。",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# GitHub REST client (stdlib urllib only)
# --------------------------------------------------------------------------


def _quote_path(path: str) -> str:
    return "/".join(urllib.parse.quote(segment, safe="") for segment in path.split("/"))


class GitHubClient:
    """Minimal GitHub REST/raw reader. Token is sent only to the API origin."""

    def __init__(
        self,
        repo: str,
        token: str | None = None,
        *,
        api_base: str | None = None,
        raw_base: str = RAW_BASE,
        timeout: float = REST_TIMEOUT,
        sleep: Callable[[float], None] = time.sleep,
        logger: Callable[[str], None] | None = None,
    ) -> None:
        if not REPO_RE.fullmatch(repo):
            raise ValueError("repo must look like owner/name")
        self.repo = repo
        self.token = token or None
        base = (api_base or os.environ.get("GITHUB_API_URL") or DEFAULT_API).rstrip("/")
        parsed = urllib.parse.urlsplit(base)
        if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost")):
            raise ValueError("api base must be https URL")
        self.api_base = base
        self.raw_base = raw_base.rstrip("/")
        self.timeout = timeout
        self.sleep = sleep
        self.log = logger or (lambda _msg: None)

    # -- low level ---------------------------------------------------------

    def _headers(self, *, raw: bool = False) -> dict[str, str]:
        headers = {"User-Agent": USER_AGENT, "Accept": "*/*" if raw else "application/vnd.github+json"}
        if not raw:
            headers["X-GitHub-Api-Version"] = "2022-11-28"
        if self.token and not raw:
            # Never send the token to raw.githubusercontent.com.
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _read_url(self, url: str, *, raw: bool = False, limit: int | None = None) -> tuple[bytes, Any]:
        headers = self._headers(raw=raw)
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                request = urllib.request.Request(url, headers=headers, method="GET")
                with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310 - fixed GitHub hosts
                    body = response.read(limit + 1) if limit is not None else response.read()
                    if limit is not None and len(body) > limit:
                        return body, response.headers
                    self.log(f"GET {url.split('?')[0]} -> {response.status}")
                    return body, response.headers
            except urllib.error.HTTPError as exc:
                last_error = exc
                code = exc.code
                if raw and code in (404, 410, 451):
                    raise SubmissionUnavailable(
                        "yaml_unavailable",
                        f"无法从公开的 PR head 提交读取报名表（HTTP {code}）；Fork 可能已删除、设为私有，或文件不可访问。",
                    ) from exc
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                if code in (429, 500, 502, 503, 504) and attempt < 2:
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else 2.0 * (attempt + 1)
                    self.log(f"HTTP {code} from {url.split('?')[0]}; retrying in {delay:.0f}s")
                    self.sleep(delay)
                    continue
                if code in (403, 429) and exc.headers and exc.headers.get("X-RateLimit-Remaining") == "0":
                    raise GitHubAPIError(
                        f"GitHub API rate limit exhausted (HTTP {code}); no artifacts written. Configure GITHUB_TOKEN and retry.",
                        status=code,
                        url=url,
                    ) from exc
                raise GitHubAPIError(
                    f"GitHub request failed (HTTP {code}) for {url.split('?')[0]}; no artifacts written.",
                    status=code,
                    url=url,
                ) from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = exc
                if attempt < 2:
                    delay = 2.0 * (attempt + 1)
                    self.log(f"network error ({type(exc).__name__}); retrying in {delay:.0f}s")
                    self.sleep(delay)
                    continue
                raise GitHubAPIError(
                    f"Network error while reading GitHub ({type(exc).__name__}); no artifacts written.",
                    url=url,
                ) from exc
        raise GitHubAPIError(f"GitHub request failed after retries: {last_error}", url=url)

    def _api_json(self, path_and_query: str) -> tuple[Any, Any]:
        url = self.api_base + path_and_query
        body, headers = self._read_url(url)
        try:
            return json.loads(body.decode("utf-8")), headers
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GitHubAPIError("GitHub API returned malformed JSON; no artifacts written.", url=url) from exc

    def _next_link(self, headers: Any) -> str | None:
        if headers is None:
            return None
        link = headers.get("Link") if hasattr(headers, "get") else None
        if not link:
            return None
        match = re.search(r'<([^>]+)>\s*;\s*rel="next"', link)
        if not match:
            return None
        next_url = match.group(1)
        # Safety: never send the token to a host other than the configured API origin.
        a = urllib.parse.urlsplit(self.api_base)
        b = urllib.parse.urlsplit(next_url)
        if (a.scheme, a.netloc) != (b.scheme, b.netloc):
            raise GitHubAPIError("Refusing pagination link to a different origin; no artifacts written.")
        return next_url

    # -- public API --------------------------------------------------------

    def list_pull_requests(self) -> list[dict[str, Any]]:
        """List all PRs (open + closed) sorted by created_at ascending, paginated."""
        pulls: list[dict[str, Any]] = []
        seen_numbers: set[int] = set()
        url: str | None = (
            f"{self.api_base}/repos/{_quote_path(self.repo)}/pulls"
            f"?state=all&sort=created&direction=asc&per_page=100&page=1"
        )
        pages = 0
        while url is not None:
            pages += 1
            if pages > MAX_PR_PAGES:
                raise GitHubAPIError("PR pagination exceeded safety limit; no artifacts written.")
            payload, headers = self._api_json(url[len(self.api_base):])
            if not isinstance(payload, list):
                raise GitHubAPIError("Unexpected /pulls response shape; no artifacts written.")
            for pr in payload:
                if isinstance(pr, dict) and isinstance(pr.get("number"), int):
                    if pr["number"] in seen_numbers:
                        raise GitHubAPIError("Duplicate PR number during pagination; no artifacts written.")
                    seen_numbers.add(pr["number"])
                    pulls.append(pr)
            nxt = self._next_link(headers)
            if nxt is None and len(payload) == 100:
                # Link header may be stripped by a proxy; fall back to page increment.
                nxt = (
                    f"{self.api_base}/repos/{_quote_path(self.repo)}/pulls"
                    f"?state=all&sort=created&direction=asc&per_page=100&page={pages + 1}"
                )
            url = nxt
            if pages >= MAX_PR_PAGES and url is not None:
                raise GitHubAPIError("PR pagination exceeded safety limit; no artifacts written.")
        return pulls

    def list_pr_files(self, pr_number: int) -> list[dict[str, Any]]:
        """List every changed file of one PR (all pages, up to 3000 files)."""
        if not isinstance(pr_number, int):
            raise GitHubAPIError("Invalid PR number while listing files.")
        files: list[dict[str, Any]] = []
        url: str | None = (
            f"{self.api_base}/repos/{_quote_path(self.repo)}/pulls/{pr_number}/files"
            f"?per_page=100&page=1"
        )
        pages = 0
        while url is not None:
            pages += 1
            if pages > MAX_FILE_PAGES:
                raise GitHubAPIError(f"File pagination exceeded safety limit for PR #{pr_number}.")
            payload, headers = self._api_json(url[len(self.api_base):])
            if not isinstance(payload, list):
                raise GitHubAPIError(f"Unexpected files response for PR #{pr_number}.")
            files.extend(item for item in payload if isinstance(item, dict))
            nxt = self._next_link(headers)
            if nxt is None and len(payload) == 100 and pages < MAX_FILE_PAGES:
                nxt = (
                    f"{self.api_base}/repos/{_quote_path(self.repo)}/pulls/{pr_number}/files"
                    f"?per_page=100&page={pages + 1}"
                )
            url = nxt
        return files

    def fetch_submission(self, pr: dict[str, Any], filename: str) -> bytes:
        """Fetch raw YAML at the immutable head commit from the PR's head repo.

        The URL host is fixed to raw.githubusercontent.com and every path segment
        is validated or URL-quoted. No token is attached to this request.
        """
        head = pr.get("head") if isinstance(pr.get("head"), dict) else {}
        sha = head.get("sha")
        if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
            raise SubmissionUnavailable("head_sha_unavailable", "PR head 提交 SHA 缺失或不合法，无法读取报名表。")
        head_repo = head.get("repo")
        if not isinstance(head_repo, dict):
            raise SubmissionUnavailable(
                "head_repo_unavailable",
                "PR 的 head 仓库不可用（Fork 可能已删除）；无法读取报名表。",
            )
        if head_repo.get("private") is True:
            raise SubmissionUnavailable(
                "head_repo_private",
                "PR 的 head 仓库为私有，无法公开读取报名表；本活动只接受公开 Fork 中的公开 YAML。",
            )
        full_name = head_repo.get("full_name")
        if not isinstance(full_name, str) or not REPO_RE.fullmatch(full_name):
            raise SubmissionUnavailable("head_repo_unavailable", "PR 的 head 仓库名称不合法，无法读取报名表。")
        if not isinstance(filename, str) or not filename.startswith("submissions/") or "/" in filename[len("submissions/"):]:
            raise SubmissionUnavailable("yaml_unavailable", "报名表路径不合法，无法读取。")
        url = f"{self.raw_base}/{_quote_path(full_name)}/{sha}/{_quote_path(filename)}"
        body, _headers = self._read_url(url, raw=True, limit=MAX_FILE_BYTES)
        if len(body) > MAX_FILE_BYTES:
            raise SubmissionUnavailable("file_too_large", f"报名表文件超过 {MAX_FILE_BYTES // 1024} KiB 上限。")
        return body


# --------------------------------------------------------------------------
# Filesystem operations
# --------------------------------------------------------------------------


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def check_existing_freeze(output_dir: Path) -> tuple[bool, str]:
    """Return (exists, message). If manifest exists it must match queue bytes."""
    manifest_path = output_dir / "review" / "freeze-manifest.json"
    queue_path = output_dir / "review" / "queue.json"
    if not manifest_path.exists():
        return False, "not frozen yet"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        queue_bytes = queue_path.read_bytes()
    except (OSError, json.JSONDecodeError) as exc:
        return True, f"ERROR: freeze artifacts exist but are unreadable ({type(exc).__name__}). Refusing to overwrite."
    if hashlib.sha256(queue_bytes).hexdigest() != manifest.get("queue_sha256"):
        return True, "ERROR: freeze manifest exists but queue.json SHA-256 does not match. Refusing to overwrite; investigate before any correction."
    return True, "already frozen"


def write_freeze_artifacts(
    output_dir: Path,
    queue: dict[str, Any],
    manifest: dict[str, Any],
) -> list[Path]:
    """Write queue -> manifest -> STATUS atomically. Manifest is the commit marker."""
    review = output_dir / "review"
    review.mkdir(parents=True, exist_ok=True)
    queue_path = review / "queue.json"
    manifest_path = review / "freeze-manifest.json"
    status_path = review / "STATUS.md"
    queue_bytes = serialize_queue(queue)
    manifest_bytes = serialize_manifest(manifest)
    status_bytes = render_status_md(queue, manifest).encode("utf-8")
    _atomic_write(queue_path, queue_bytes)
    _atomic_write(manifest_path, manifest_bytes)
    _atomic_write(status_path, status_bytes)
    return [queue_path, manifest_path, status_path]


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _print_summary(queue: dict[str, Any], manifest: dict[str, Any], *, dry_run: bool) -> None:
    c = queue["counts"]
    print(("DRY-RUN · " if dry_run else "") + "2027 AI 村晚 · 冻结结果")
    print(f"repo: {queue['repo']}  frozen_at: {queue['frozen_at']}")
    print(f"收到 PR: {c['received_total']}；有效: {c['eligible_count']}；进入审核: {c['entered_review_count']}/{queue['capacity']}；候补: {c['waitlist_count']}；不合格: {c['invalid_count']}；逾期: {c['late_count']}")
    for rec in queue["entries"]:
        rank = f"#{rec['rank']}" if rec["rank"] is not None else (
            f"候补{rec['waitlist_rank']}" if rec["waitlist_rank"] is not None else "-"
        )
        reasons = "; ".join(r["code"] for r in rec["reasons"])
        print(f"  PR #{rec['pr_number']} {rec['status']:<15} {rank:<6} {rec['pr_created_at']} {rec['author_login'] or '?'} {('[' + reasons + ']') if reasons else ''}")
    print(f"queue_sha256: {manifest['queue_sha256']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="2027 AI 村晚可信冻结脚本（默认只读检查；到点后写入 review/ 冻结产物）。")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"), help="owner/name；默认读取 GITHUB_REPOSITORY")
    parser.add_argument("--now", default=None, help="模拟当前 UTC 时间（ISO-8601，结尾 Z）；仅用于测试/演练，不参与资格判断")
    parser.add_argument("--dry-run", action="store_true", help="抓取并计算，但绝不写文件；需要 --now（可模拟审核开始后）")
    parser.add_argument("--json", action="store_true", help="把完整队列 JSON 打印到 stdout（不写文件除外）")
    parser.add_argument("--output-dir", default=os.environ.get("FREEZE_OUT_DIR") or str(Path(__file__).resolve().parent.parent), help="仓库根目录；默认脚本上级目录或 FREEZE_OUT_DIR")
    parser.add_argument("--source-sha", default=None, help="运行本脚本的可信默认分支提交 SHA（由 workflow 传入）")
    parser.add_argument("--no-network", action="store_true", help="只做本地冻结产物完整性检查，不访问网络")
    args = parser.parse_args(argv)

    try:
        effective_now = parse_utc_iso8601(args.now) if args.now else datetime.now(timezone.utc)
    except ValueError:
        print("错误：--now 必须是 UTC ISO-8601 时间，例如 2027-01-09T16:00:00Z。", file=sys.stderr)
        return 2

    output_dir = Path(args.output_dir).resolve()
    existing, message = check_existing_freeze(output_dir)
    if existing:
        if message == "already frozen":
            print("已冻结（already frozen）；不会覆盖 review/queue.json、freeze-manifest.json 或 STATUS.md。")
            return 0
        print(message, file=sys.stderr)
        return 1
    if args.no_network:
        print("尚未冻结；--no-network 不执行抓取，退出。")
        return 0

    # Gate #1: the freeze job only runs at/after 2027-01-10 00:00 +08. Before the
    # cutoff, scheduled runs are a quiet no-op. An explicit --now before the review
    # start is a refusal for a real run; dry-run needs a simulated time >= review_start.
    review_started = effective_now >= REVIEW_START_UTC
    if not review_started:
        if args.dry_run or args.now:
            print(
                "拒绝执行：冻结只能在 2027-01-10 00:00:00 Asia/Shanghai（2027-01-09T16:00:00Z）及之后运行；"
                "dry-run 演练请使用 --now 指定不早于 review_start 的模拟时间。",
                file=sys.stderr,
            )
            return 2
        print(
            "尚未到冻结时间：当前 UTC "
            f"{format_utc(effective_now)}，早于 review_start {REVIEW_START_ISO}（2027-01-10 00:00 Asia/Shanghai）。"
            "本次定时运行不做任何修改，等待下次运行。"
        )
        return 0

    if args.dry_run and not args.now:
        print("错误：--dry-run 必须同时提供 --now（模拟冻结时刻），以免把演练误当成真实冻结。", file=sys.stderr)
        return 2

    repo = args.repo
    if not repo or not REPO_RE.fullmatch(repo):
        print("错误：需要 --repo owner/name 或环境变量 GITHUB_REPOSITORY。", file=sys.stderr)
        return 2

    source_sha = args.source_sha or os.environ.get("GITHUB_SHA") or None
    if source_sha is not None and not SHA_RE.fullmatch(source_sha):
        print("错误：--source-sha 必须是 40 位小写十六进制 SHA。", file=sys.stderr)
        return 2

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
    if not token:
        print("提示：未设置 GITHUB_TOKEN，将使用 GitHub 匿名只读额度（公开仓库可用，但限额更低）。", file=sys.stderr)

    def logger(msg: str) -> None:
        print(msg, file=sys.stderr)

    try:
        client = GitHubClient(
            repo,
            token,
            api_base=os.environ.get("GITHUB_API_URL") or DEFAULT_API,
            logger=logger,
        )
        pulls = client.list_pull_requests()
        queue, manifest = evaluate_intake(
            pulls,
            files_for=lambda pr: client.list_pr_files(pr["number"]),
            content_for=lambda pr, filename: client.fetch_submission(pr, filename),
            now=effective_now,
            repo=repo,
            source_commit=source_sha,
        )
    except GitHubAPIError as exc:
        print(f"冻结失败（未写入任何文件）：{exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"冻结失败（参数/数据问题，未写入任何文件）：{exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - never write partial artifacts on unknown failure
        print(f"冻结失败（未写入任何文件）：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    _print_summary(queue, manifest, dry_run=args.dry_run)
    if args.json:
        print(json.dumps(queue, ensure_ascii=False, indent=2))
    if args.dry_run:
        print("DRY-RUN 完成：未写入任何文件。")
        return 0

    written = write_freeze_artifacts(output_dir, queue, manifest)
    print("已写入冻结产物：")
    for path in written:
        print(f"  - {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
