#!/usr/bin/env python3
"""Pure PR classification for the 2027 AI 村晚 intake freeze.

No network and no clock access here: every verdict is a pure function of the
GitHub API-shaped PR object, its files list, and explicit constants. Eligibility
uses the immutable GitHub server ``created_at`` only — never updated_at, local
time, or the time the freeze job runs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from validate_entry import AUTHOR_GITHUB_RE, SUBMISSION_PATH_RE, _err

# 2026-12-20 00:00:00 Asia/Shanghai (UTC+8, no DST).
INTAKE_OPENS_UTC = datetime(2026, 12, 19, 16, 0, 0, tzinfo=timezone.utc)
# 2027-01-09 23:59:59 Asia/Shanghai. Inclusive: created_at <= this instant.
DEADLINE_UTC = datetime(2027, 1, 9, 15, 59, 59, tzinfo=timezone.utc)
# 2027-01-10 00:00:00 Asia/Shanghai = 2027-01-09 16:00:00 UTC. Freeze may run at or after this instant.
REVIEW_START_UTC = datetime(2027, 1, 9, 16, 0, 0, tzinfo=timezone.utc)

INTAKE_OPENS_ISO = "2026-12-19T16:00:00Z"
DEADLINE_ISO = "2027-01-09T15:59:59Z"
REVIEW_START_ISO = "2027-01-09T16:00:00Z"

CAPACITY = 120
MIN_DURATION = 30
MAX_DURATION = 900
MAX_PROGRAMS = 40

_ISO_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?Z$"
)


def parse_utc_iso8601(value: Any) -> datetime:
    """Parse a strict UTC ISO-8601 timestamp such as GitHub's created_at.

    Only ``YYYY-MM-DDTHH:MM:SS[.ffffff]Z`` is accepted. Offsets, naive times,
    date-only strings, booleans and numbers are rejected so that a caller can
    never silently compare local time or updated_at. Raises ValueError.
    """
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    match = _ISO_RE.fullmatch(value.strip())
    if match is None:
        raise ValueError("timestamp must be UTC ISO-8601 ending in Z")
    year, month, day, hour, minute, second = (int(match.group(i)) for i in range(1, 7))
    fraction = match.group(7) or ""
    microsecond = int(fraction.ljust(6, "0")) if fraction else 0
    try:
        return datetime(year, month, day, hour, minute, second, microsecond, tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError("invalid calendar timestamp") from exc


def format_utc(dt: datetime) -> str:
    """Format a timezone-aware datetime as UTC ISO-8601 with trailing Z."""
    if dt.tzinfo is None:
        raise ValueError("naive datetime is not allowed")
    dt_utc = dt.astimezone(timezone.utc)
    if dt_utc.microsecond:
        return dt_utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")


def ms_until_deadline(now: datetime) -> float:
    return (DEADLINE_UTC - now).total_seconds()


def validate_changed_files(files: Any, pr_author: str | None) -> dict[str, Any]:
    """Validate the PR's changed-file list against the one-form rule.

    Exactly one file must be changed; its GitHub status must be ``added`` or
    ``modified`` (never removed/renamed); its path must be exactly
    ``submissions/<login>.yml`` and login must equal the PR author (case-insensitive).
    """
    errors: list[dict[str, str]] = []
    if not isinstance(files, list) or len(files) == 0:
        return {
            "ok": False,
            "filename": None,
            "errors": [_err("no_files", "files", "这个 PR 没有改动任何文件。")],
        }
    if len(files) != 1:
        names: list[str] = []
        for item in files[:8]:
            name = item.get("filename") if isinstance(item, dict) else None
            names.append(str(name)[:80] if name is not None else "(unknown)")
        suffix = "…" if len(files) > 8 else ""
        return {
            "ok": False,
            "filename": None,
            "errors": [
                _err(
                    "multiple_files",
                    "files",
                    f"一个投稿 PR 必须且只能改动 1 个报名表文件（submissions/<你的用户名>.yml）；当前改了 {len(files)} 个：{', '.join(names)}{suffix}。请撤销其他文件的改动。",
                )
            ],
        }
    item = files[0]
    if not isinstance(item, dict):
        return {
            "ok": False,
            "filename": None,
            "errors": [_err("invalid_file_item", "files", "无法解析 PR 的文件改动列表。")],
        }
    filename = item.get("filename")
    status = item.get("status")
    if not isinstance(filename, str) or not filename:
        return {
            "ok": False,
            "filename": None,
            "errors": [_err("invalid_filename", "files", "PR 改动列表里缺少文件名。")],
        }
    if status not in ("added", "modified"):
        return {
            "ok": False,
            "filename": filename,
            "errors": [
                _err(
                    "unsupported_file_status",
                    "files",
                    "报名表只能是新增（added）或修改（modified）的 submissions/<login>.yml；不接受删除、重命名或复制。",
                )
            ],
        }
    match = SUBMISSION_PATH_RE.fullmatch(filename)
    if match is None:
        return {
            "ok": False,
            "filename": filename,
            "errors": [
                _err(
                    "filename_invalid",
                    "filename",
                    "PR 改动的唯一文件必须是 submissions/<你的 GitHub 用户名>.yml（直接位于 submissions/ 下，小写 .yml，无子目录）。",
                )
            ],
        }
    path_login = match.group("login")
    if not isinstance(pr_author, str) or not AUTHOR_GITHUB_RE.fullmatch(pr_author):
        return {
            "ok": False,
            "filename": filename,
            "errors": [_err("pr_author_invalid", "pr_author", "无法识别 PR 作者的 GitHub 用户名。")],
        }
    if path_login.lower() != pr_author.lower():
        return {
            "ok": False,
            "filename": filename,
            "errors": [
                _err(
                    "filename_pr_author_mismatch",
                    "filename",
                    "报名表文件名中的 GitHub 用户名必须与 PR 作者一致（不区分大小写）。",
                )
            ],
        }
    return {"ok": True, "filename": filename, "errors": errors}


def _reason(code: str, field: str, message: str) -> dict[str, str]:
    return _err(code, field, message)


def coarse_bucket(state: str) -> str:
    """Map a detailed state to the four coarse buckets used in docs/tests."""
    if state == "eligible":
        return "eligible"
    if state == "duplicate":
        return "duplicate"
    if state == "late":
        return "post_deadline"
    return "pre_deadline_invalid"


def inspect_pr(
    pr: Any,
    *,
    files: Any = None,
    duplicate: bool = False,
) -> dict[str, Any]:
    """Classify one PR. ``files`` may be omitted for metadata-only dry checks.

    Returned ``state`` is one of:
      eligible, duplicate, late, pre_intake, draft, closed, merged, invalid.
    When ``files is None`` an otherwise valid candidate is returned as
    ``eligible`` with ``files_checked: False``; callers must not treat that as
    full eligibility before checking files and YAML.
    """
    errors: list[dict[str, str]] = []
    if not isinstance(pr, dict):
        return {
            "state": "invalid",
            "bucket": "pre_deadline_invalid",
            "pr_number": None,
            "pr_author": None,
            "pr_created_at": None,
            "filename": None,
            "files_checked": False,
            "errors": [_reason("invalid_pr", "pr", "无法解析 PR 数据。")],
        }

    pr_number = pr.get("number") if isinstance(pr.get("number"), int) else None
    created_raw = pr.get("created_at")
    created_dt: datetime | None = None
    created_error: str | None = None
    try:
        created_dt = parse_utc_iso8601(created_raw)
    except ValueError:
        created_error = (
            "PR 缺少合法的 GitHub 服务器 created_at（UTC ISO-8601），不能判定截止时间；不会用 updated_at 或运行时间替代。"
        )

    user = pr.get("user")
    raw_author = user.get("login") if isinstance(user, dict) else None
    pr_author: str | None = raw_author if isinstance(raw_author, str) and AUTHOR_GITHUB_RE.fullmatch(raw_author) else None

    base = {
        "pr_number": pr_number,
        "pr_author": pr_author,
        "pr_created_at": created_dt.isoformat().replace("+00:00", "Z") if created_dt else None,
        "filename": None,
        "files_checked": False,
    }

    def finish(state: str, errs: list[dict[str, str]], filename: str | None = None) -> dict[str, Any]:
        out = dict(base)
        out.update(
            {
                "state": state,
                "bucket": coarse_bucket(state),
                "filename": filename,
                "errors": errs,
            }
        )
        if files is not None:
            out["files_checked"] = True
        return out

    if created_error is not None or created_dt is None:
        return finish("invalid", [_reason("created_at_invalid", "created_at", created_error or "无效的 created_at。")])

    raw_iso = format_utc(created_dt)
    base["pr_created_at"] = raw_iso

    # Deadline is evaluated first: anything created after the boundary is late,
    # regardless of draft/closed/merged state.
    if created_dt > DEADLINE_UTC:
        return finish(
            "late",
            [
                _reason(
                    "after_deadline",
                    "created_at",
                    f"PR 的服务器创建时间 {raw_iso} 晚于截止 2027-01-09 23:59:59 Asia/Shanghai（{DEADLINE_ISO}），逾期不受理。",
                )
            ],
        )
    if created_dt < INTAKE_OPENS_UTC:
        return finish(
            "pre_intake",
            [
                _reason(
                    "before_intake_opens",
                    "created_at",
                    f"PR 的服务器创建时间 {raw_iso} 早于征稿开放 2026-12-20 00:00:00 Asia/Shanghai（{INTAKE_OPENS_ISO}），不属于本期征稿。",
                )
            ],
        )

    state = pr.get("state")
    merged_at = pr.get("merged_at")
    draft = pr.get("draft", False)

    if merged_at:
        return finish(
            "merged",
            [
                _reason(
                    "merged_before_freeze",
                    "state",
                    "PR 在冻结前已被合并；投稿只接受保持开放、未合并的 PR，已合并稿件不进入审核（应由组织者关闭并说明）。",
                )
            ],
        )
    if state == "closed":
        return finish(
            "closed",
            [_reason("closed_before_freeze", "state", "PR 在冻结前已关闭/撤回，不进入审核；关闭后请勿视为已报名。")],
        )
    if state != "open":
        return finish(
            "invalid",
            [_reason("unknown_pr_state", "state", "无法识别 PR 状态（既非 open 也非 closed）；按不合格处理。")],
        )
    if draft is True:
        return finish(
            "draft",
            [_reason("draft_at_freeze", "draft", "PR 在冻结时仍为 Draft（草稿）；草稿在冻结时不具备资格，请在截止前转为 Ready for review。")],
        )
    if draft is not False:
        return finish(
            "invalid",
            [_reason("invalid_draft_flag", "draft", "无法确认 PR 是否为草稿；按不合格处理以避免误收草稿。")],
        )
    if pr_author is None:
        return finish(
            "invalid",
            [_reason("pr_author_invalid", "user.login", "无法识别 PR 作者的 GitHub 用户名。")],
        )
    if pr_number is None:
        return finish("invalid", [_reason("pr_number_invalid", "number", "PR 缺少合法的编号。")])

    # Metadata is eligible; now enforce the one-form file rule when files were supplied.
    if files is not None:
        file_check = validate_changed_files(files, pr_author)
        base["files_checked"] = True
        if not file_check["ok"]:
            return finish("invalid", file_check["errors"])
        filename = file_check["filename"]
        if duplicate:
            return finish(
                "duplicate",
                [
                    _reason(
                        "duplicate_account",
                        "author",
                        "同一 GitHub 账号在冻结时已有更早的有效投稿；一个账号只计一个有效节目，本 PR 按重复投稿处理。",
                    )
                ],
                filename,
            )
        return finish("eligible", [], filename)

    if duplicate:
        return finish(
            "duplicate",
            [
                _reason(
                    "duplicate_account",
                    "author",
                    "同一 GitHub 账号在冻结时已有更早的有效投稿；一个账号只计一个有效节目，本 PR 按重复投稿处理。",
                )
            ],
        )
    return finish("eligible", [])


def classify_pr(pr: Any, *, files: Any = None, duplicate: bool = False) -> dict[str, Any]:
    """Alias kept as the public classification entry point."""
    return inspect_pr(pr, files=files, duplicate=duplicate)


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="离线分类一个 GitHub PR（不联网；用于调试与规则测试）。")
    parser.add_argument("--pr-json", required=True, help="GitHub PR API 对象 JSON 文件")
    parser.add_argument("--files-json", default=None, help="可选：/pulls/{n}/files 返回的 JSON 数组")
    parser.add_argument("--duplicate", action="store_true", help="按重复账号标记")
    args = parser.parse_args(argv)
    try:
        pr = json.loads(Path(args.pr_json).read_text(encoding="utf-8"))
        files = json.loads(Path(args.files_json).read_text(encoding="utf-8")) if args.files_json else None
    except (OSError, json.JSONDecodeError):
        print("无法读取 PR JSON 文件。", file=sys.stderr)
        return 2
    result = classify_pr(pr, files=files, duplicate=args.duplicate)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["state"] in ("eligible", "duplicate", "late", "pre_intake", "draft", "closed", "merged") else 1


if __name__ == "__main__":
    sys.exit(_main())
