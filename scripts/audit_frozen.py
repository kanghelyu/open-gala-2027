#!/usr/bin/env python3
"""Offline integrity audit of the frozen intake ledger.

Reads only local files: review/freeze-manifest.json, review/queue.json and
review/STATUS.md. It never changes the queue and never contacts GitHub. It is run
by the scheduled workflow after the freeze step, both on the freeze run and on
later scheduled runs, so a tampered/inconsistent ledger is visible.

Checks include: manifest<->queue SHA-256, count invariants, deterministic order,
120-slot capacity, ranks, URL/format sanity for entered and waitlisted entries,
file-name<->author consistency, and excerpt fields. It does NOT re-fetch PRs or
re-validate the full YAML schema (that happened at freeze; raw files stay pinned
by PR head SHA and file SHA-256 in the queue).

Exit codes: 0 valid frozen ledger OR not frozen yet; 1 integrity failure; 2 usage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from classify_pr import (
    CAPACITY,
    DEADLINE_ISO,
    INTAKE_OPENS_ISO,
    MAX_DURATION,
    MIN_DURATION,
    REVIEW_START_ISO,
)
from validate_entry import AUTHOR_GITHUB_RE, SUBMISSION_PATH_RE, _err, is_public_https_url

FROZEN_ENTRY_STATUSES = ("entered_review", "waitlist")
EXCLUDED_STATUSES = ("late", "pre_intake", "draft", "closed", "merged", "invalid", "duplicate")
ALL_STATUSES = FROZEN_ENTRY_STATUSES + EXCLUDED_STATUSES
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def audit_artifacts(output_dir: str | Path) -> dict[str, Any]:
    """Audit a repository/output directory. Returns ok/errors/summary."""
    root = Path(output_dir)
    manifest_path = root / "review" / "freeze-manifest.json"
    queue_path = root / "review" / "queue.json"
    status_path = root / "review" / "STATUS.md"
    result: dict[str, Any] = {
        "ok": False,
        "frozen": False,
        "errors": [],
        "summary": {},
        "manifest_path": str(manifest_path),
        "queue_path": str(queue_path),
    }

    manifest_exists = manifest_path.exists()
    queue_exists = queue_path.exists()

    if not manifest_exists:
        # Before the freeze there is no manifest yet, but the tracked intake
        # placeholder review/queue.json (status "intake_open") does exist.
        # That is the normal pre-freeze state, not an integrity failure.
        if queue_exists:
            try:
                pre_queue = json.loads(queue_path.read_bytes().decode("utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                result["summary"] = {"state": "not_frozen", "message": "尚未冻结；队列占位文件暂不可解析。"}
                return result
            if isinstance(pre_queue, dict) and pre_queue.get("status") != "frozen":
                result["ok"] = True
                result["summary"] = {
                    "state": "not_frozen",
                    "message": "尚未冻结（not frozen yet）；队列为征稿期占位状态。",
                    "queue_status": pre_queue.get("status"),
                }
                return result
            # A queue claiming to be frozen without its manifest is broken.
            result["errors"].append(
                {
                    "code": "manifest_missing",
                    "path": "review/freeze-manifest.json",
                    "message": "queue.json 声称已冻结，但缺少 freeze-manifest.json；冻结产物不完整或被改动。",
                }
            )
            return result
        result["ok"] = True
        result["summary"] = {"state": "not_frozen", "message": "尚未冻结（not frozen yet）。"}
        return result

    errors: list[dict[str, str]] = result["errors"]

    def err(code: str, path: str, message: str) -> None:
        errors.append({"code": code, "path": path, "message": message})

    try:
        manifest_bytes = manifest_path.read_bytes()
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        err("manifest_unreadable", "review/freeze-manifest.json", "冻结清单缺失或无法解析。")
        return result
    try:
        queue_bytes = queue_path.read_bytes()
        queue = json.loads(queue_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        err("queue_unreadable", "review/queue.json", "队列文件缺失或无法解析。")
        return result
    if not isinstance(manifest, dict) or not isinstance(queue, dict):
        err("invalid_top_level", "review/queue.json", "冻结清单与队列顶层必须是 JSON 对象。")
        return result

    result["frozen"] = True

    # --- manifest / queue binding -----------------------------------------
    actual_sha = hashlib.sha256(queue_bytes).hexdigest()
    if manifest.get("queue_sha256") != actual_sha:
        err("queue_sha_mismatch", "review/queue.json", "queue.json 的 SHA-256 与 freeze-manifest.json 不一致；冻结产物被改动或写入不完整。")
    if manifest.get("queue_bytes") != len(queue_bytes):
        err("queue_bytes_mismatch", "review/queue.json", "queue.json 字节数与冻结清单不一致。")
    if manifest.get("status") != "frozen" or queue.get("status") != "frozen":
        err("status_not_frozen", "review/queue.json", "冻结清单与队列的 status 必须均为 frozen。")
    for key in ("repo", "frozen_at", "cutoff", "review_start", "terms_version", "capacity"):
        if manifest.get(key) != queue.get(key):
            err("metadata_mismatch", f"review/queue.json.{key}", f"队列与冻结清单的 {key} 不一致。")
    if queue.get("cutoff") != DEADLINE_ISO or queue.get("review_start") != REVIEW_START_ISO:
        err("boundary_mismatch", "review/queue.json", "cutoff 或 review_start 与规则常量不一致。")
    if queue.get("intake_opens") != INTAKE_OPENS_ISO:
        err("boundary_mismatch", "review/queue.json", "intake_opens 与规则常量不一致。")
    if queue.get("capacity") != CAPACITY:
        err("capacity_mismatch", "review/queue.json", f"capacity 必须为 {CAPACITY}。")
    try:
        frozen_dt = datetime.fromisoformat(str(queue.get("frozen_at", "")).replace("Z", "+00:00"))
        review_dt = datetime.fromisoformat(REVIEW_START_ISO.replace("Z", "+00:00"))
        if frozen_dt.tzinfo is None or frozen_dt < review_dt:
            err("frozen_too_early", "review/queue.json.frozen_at", "frozen_at 必须不早于 review_start。")
    except ValueError:
        err("invalid_frozen_at", "review/queue.json.frozen_at", "frozen_at 必须是 UTC ISO-8601 时间。")

    entries = queue.get("entries")
    works = queue.get("works") if "works" in queue else None  # reserved; not part of intake queue
    if not isinstance(entries, list):
        err("entries_not_list", "review/queue.json.entries", "entries 必须是数组。")
        return result
    if works is not None:
        err("unexpected_field", "review/queue.json.works", "征稿队列不应包含 works 字段。")

    # --- counts & indices --------------------------------------------------
    counts = queue.get("counts")
    if not isinstance(counts, dict):
        err("counts_missing", "review/queue.json.counts", "counts 必须是对象。")
        counts = {}
    entered = [r for r in entries if isinstance(r, dict) and r.get("status") == "entered_review"]
    waitlist = [r for r in entries if isinstance(r, dict) and r.get("status") == "waitlist"]
    late = [r for r in entries if isinstance(r, dict) and r.get("status") == "late"]
    invalid = [r for r in entries if isinstance(r, dict) and r.get("status") not in ("entered_review", "waitlist", "late")]
    computed = {
        "received_total": len(entries),
        "eligible_count": len(entered) + len(waitlist),
        "entered_review_count": len(entered),
        "waitlist_count": len(waitlist),
        "invalid_count": len(invalid),
        "late_count": len(late),
        "excluded_count": len(invalid) + len(late),
    }
    for key, val in computed.items():
        if counts.get(key) != val:
            err("count_mismatch", f"review/queue.json.counts.{key}", f"计数 {key} 应为 {val}，实际为 {counts.get(key)!r}。")
    if len(entered) > CAPACITY:
        err("capacity_exceeded", "review/queue.json.entries", f"进入审核的条目数 {len(entered)} 超过上限 {CAPACITY}。")
    if counts.get("eligible_count", 0) != len(entered) + len(waitlist):
        err("eligible_count_mismatch", "review/queue.json.counts.eligible_count", "eligible_count 必须等于进入审核 + 候补的数量。")
    expected_indices = {
        "entered_review_prs": [r.get("pr_number") for r in entered],
        "waitlist_prs": [r.get("pr_number") for r in waitlist],
        "excluded_prs": [r.get("pr_number") for r in entries if isinstance(r, dict) and r.get("status") not in ("entered_review", "waitlist")],
    }
    for key, expected in expected_indices.items():
        if queue.get(key) != expected:
            err("index_mismatch", f"review/queue.json.{key}", f"{key} 与 entries 中对应状态条目的 PR 编号顺序不一致。")

    # --- entry-level checks -------------------------------------------------
    seen_pr: set[Any] = set()
    seen_accounts: set[str] = set()
    prev_sort: tuple[str, int] | None = None
    for index, rec in enumerate(entries):
        path = f"review/queue.json.entries[{index}]"
        if not isinstance(rec, dict):
            err("entry_not_object", path, "entries 的每一项必须是对象。")
            continue
        number = rec.get("pr_number")
        if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
            err("invalid_pr_number", path + ".pr_number", "pr_number 必须是正整数。")
        elif number in seen_pr:
            err("duplicate_pr_number", path + ".pr_number", f"PR #{number} 在队列中出现多次。")
        else:
            seen_pr.add(number)
        created = rec.get("pr_created_at")
        sort_ok = False
        if isinstance(created, str):
            try:
                created_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                if created_dt.tzinfo is not None:
                    sort_ok = True
                    current = (created, number if isinstance(number, int) else 10**12)
                    if prev_sort is not None and current < prev_sort:
                        err("queue_order", path, "entries 未按 (pr_created_at, pr_number) 升序排列。")
                    prev_sort = current
            except (ValueError, TypeError):
                sort_ok = False
        if not sort_ok:
            err("invalid_created_at", path + ".pr_created_at", "pr_created_at 必须是带时区的 ISO-8601 时间（冻结队列应使用 UTC Z 格式）。")
        status = rec.get("status")
        if status not in ALL_STATUSES:
            err("invalid_status", path + ".status", f"未知状态 {status!r}。")
            continue
        reasons = rec.get("reasons")
        if not isinstance(reasons, list) or any(not isinstance(x, dict) or "code" not in x or "message" not in x for x in reasons):
            err("invalid_reasons", path + ".reasons", "reasons 必须是 [{code, field?, message}] 数组。")
        expected_url = f"https://github.com/{queue.get('repo')}/pull/{number}" if isinstance(number, int) else None
        if rec.get("pr_url") != expected_url:
            err("pr_url_mismatch", path + ".pr_url", "pr_url 必须是由冻结仓库与 PR 编号生成的 https://github.com/... 链接。")
        author = rec.get("author_login")
        if status in FROZEN_ENTRY_STATUSES:
            if not isinstance(author, str) or not AUTHOR_GITHUB_RE.fullmatch(author):
                err("invalid_author", path + ".author_login", "有效条目的 author_login 必须是合法 GitHub 用户名。")
            else:
                key = author.lower()
                if key in seen_accounts:
                    err("duplicate_account", path + ".author_login", "同一账号在有效条目中出现多次（进入审核 + 候补合计只允许一个）。")
                seen_accounts.add(key)
            filename = rec.get("filename")
            if not isinstance(filename, str) or not SUBMISSION_PATH_RE.fullmatch(filename):
                err("invalid_filename", path + ".filename", "有效条目的 filename 必须是 submissions/<login>.yml。")
            elif isinstance(author, str) and SUBMISSION_PATH_RE.fullmatch(filename).group("login").lower() != author.lower():
                err("filename_author_mismatch", path + ".filename", "filename 中的登录名必须与 author_login 一致（不区分大小写）。")
            if not isinstance(rec.get("file_sha256"), str) or not SHA_RE.fullmatch(rec["file_sha256"]):
                err("invalid_file_sha256", path + ".file_sha256", "有效条目的 file_sha256 必须是 64 位小写十六进制 SHA-256。")
            if not isinstance(rec.get("head_sha"), str) or not re.fullmatch(r"[0-9a-f]{40}", rec["head_sha"]):
                err("invalid_head_sha", path + ".head_sha", "有效条目的 head_sha 必须是 40 位提交 SHA。")
            title = rec.get("title")
            if not isinstance(title, str) or not (1 <= len(title) <= 80):
                err("invalid_title", path + ".title", "有效条目的 title 必须为 1–80 字符。")
            duration = rec.get("declared_duration_seconds")
            if not isinstance(duration, int) or isinstance(duration, bool) or not (MIN_DURATION <= duration <= MAX_DURATION):
                err("invalid_duration", path + ".declared_duration_seconds", f"有效条目的 declared_duration_seconds 必须为 {MIN_DURATION}–{MAX_DURATION} 的整数。")
            if not is_public_https_url(rec.get("video_url")):
                err("invalid_video_url", path + ".video_url", "有效条目的 video_url 必须是公开 https 链接。")
            dl = rec.get("download_url")
            if dl is not None and not is_public_https_url(dl):
                err("invalid_download_url", path + ".download_url", "download_url 若存在必须是公开 https 链接。")
            permission = rec.get("excerpt_permission")
            if not isinstance(permission, bool):
                err("invalid_excerpt_permission", path + ".excerpt_permission", "excerpt_permission 必须是布尔值。")
            el = rec.get("excerpt_length_seconds")
            if permission is False:
                if el is not None:
                    err("excerpt_length_not_allowed", path + ".excerpt_length_seconds", "未授权节选时 excerpt_length_seconds 必须为 null。")
            elif permission is True:
                if not isinstance(el, int) or isinstance(el, bool) or not (MIN_DURATION <= el <= MAX_DURATION):
                    err("invalid_excerpt_length", path + ".excerpt_length_seconds", f"授权节选长度必须是 {MIN_DURATION}–{MAX_DURATION} 的整数。")
                elif isinstance(duration, int) and el > duration:
                    err("excerpt_longer_than_work", path + ".excerpt_length_seconds", "授权节选长度不能超过声明时长。")
            if reasons:
                err("valid_entry_has_reasons", path + ".reasons", "进入审核/候补的条目不应带失败 reasons。")
        else:
            # Excluded entries must carry at least one reason.
            if not isinstance(reasons, list) or not reasons:
                err("excluded_without_reason", path + ".reasons", "被排除的条目必须带至少一条原因，保证可审计。")
            if status in ("entered_review", "waitlist"):
                err("internal_status", path + ".status", "状态不一致。")
            if rec.get("rank") is not None or rec.get("waitlist_rank") is not None:
                err("excluded_has_rank", path, "被排除的条目 rank/waitlist_rank 必须为 null。")
        if status == "entered_review":
            if not isinstance(rec.get("rank"), int) or isinstance(rec.get("rank"), bool):
                err("missing_rank", path + ".rank", "进入审核的条目必须有整数 rank。")
            if rec.get("waitlist_rank") is not None:
                err("unexpected_waitlist_rank", path + ".waitlist_rank", "进入审核的条目 waitlist_rank 应为 null。")
        elif status == "waitlist":
            if rec.get("rank") is not None:
                err("unexpected_rank", path + ".rank", "候补条目的 rank 应为 null。")
            if not isinstance(rec.get("waitlist_rank"), int) or isinstance(rec.get("waitlist_rank"), bool):
                err("missing_waitlist_rank", path + ".waitlist_rank", "候补条目必须有整数 waitlist_rank。")

    # Ranks must be contiguous and in order.
    for label, subset, field in (
        ("entered_review", entered, "rank"),
        ("waitlist", waitlist, "waitlist_rank"),
    ):
        observed = [r.get(field) for r in subset]
        if observed != list(range(1, len(subset) + 1)):
            err("rank_sequence", f"review/queue.json.entries.{field}", f"{label} 的 {field} 必须按顺序为 1..{len(subset)}，实际 {observed[:10]}。")
    # Every waitlisted PR must be created no earlier than the last entered PR
    # (created_at, pr_number) order) — capacity is first-come, not judgement.
    if entered and waitlist:
        last_entered = max((r.get("pr_created_at"), r.get("pr_number")) for r in entered)
        first_wait = min((r.get("pr_created_at"), r.get("pr_number")) for r in waitlist)
        if first_wait < last_entered:
            err("capacity_order", "review/queue.json.entries", "候补条目的 (created_at, pr_number) 不应早于最后一位进入审核的条目。")

    # Status file presence and frozen wording.
    if not status_path.exists():
        err("status_missing", "review/STATUS.md", "冻结后 review/STATUS.md 必须存在。")
    else:
        try:
            status_text = status_path.read_text(encoding="utf-8")
            if "已冻结" not in status_text:
                err("status_stale", "review/STATUS.md", "冻结后 STATUS.md 应标明“已冻结”。")
        except OSError:
            err("status_unreadable", "review/STATUS.md", "无法读取 STATUS.md。")

    result["ok"] = len(errors) == 0
    result["summary"] = {
        "state": "frozen" if result["ok"] else "integrity_failed",
        "repo": queue.get("repo"),
        "frozen_at": queue.get("frozen_at"),
        "queue_sha256": actual_sha,
        **computed,
    }
    return result


def render_report(result: dict[str, Any]) -> str:
    if not result["ok"]:
        lines = ["# 冻结产物完整性审计：失败", ""]
        for e in result["errors"]:
            lines.append(f"- `{e['code']}` at `{e['path']}`: {e['message']}")
        return "\n".join(lines) + "\n"
    s = result["summary"]
    if s.get("state") == "not_frozen":
        return "# 冻结产物完整性审计\n\n尚未冻结（not frozen yet）。本次定时运行不做任何修改。\n"
    lines = [
        "# 冻结产物完整性审计：通过",
        "",
        f"- 仓库：`{s.get('repo')}`",
        f"- 冻结时间（UTC）：`{s.get('frozen_at')}`",
        f"- 队列 SHA-256：`{s.get('queue_sha256')}`",
        f"- 收到 PR：{s.get('received_total')}；有效：{s.get('eligible_count')}；进入审核：{s.get('entered_review_count')}；候补：{s.get('waitlist_count')}；不合格：{s.get('invalid_count')}；逾期：{s.get('late_count')}",
        "",
        "冻结队列已锁定；后续定时任务只做只读完整性审计，不修改队列、不接受新报名。",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="只读审计 review/ 冻结产物（不联网、不改队列）。")
    parser.add_argument("--output-dir", default=str(Path(__file__).resolve().parent.parent), help="仓库根目录")
    args = parser.parse_args(argv)
    result = audit_artifacts(args.output_dir)
    print(render_report(result))
    if result.get("errors") and result.get("frozen"):
        print("审计失败：", file=sys.stderr)
        for e in result["errors"]:
            print(f"  - {e['code']}: {e['message']}", file=sys.stderr)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
