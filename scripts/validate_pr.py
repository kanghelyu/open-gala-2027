#!/usr/bin/env python3
"""Validate the *current* state of one submission PR against the trusted base code.

Run from a trusted checkout of the base branch (the workflow checks out
``github.event.pull_request.base.sha``). PR code is never executed; the only
PR-controlled content read is one YAML file, parsed with a strict SafeLoader.

This is a format/mechanics pre-check, NOT the freeze and NOT an eligibility
guarantee: the capacity ranking, duplicate resolution, Draft/closed/merged state
and created_at boundary are finally decided once by scripts/freeze_intake.py.

Exit codes:
  0  format valid (for a Draft: format valid but never eligible while Draft)
  1  invalid / ineligible at this moment / API or content fetch failure
  2  usage or environment error
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

from classify_pr import inspect_pr, validate_changed_files
from freeze_intake import GitHubAPIError, GitHubClient, SubmissionUnavailable
from validate_entry import (
    MAX_FILE_BYTES,
    parse_yaml_bytes,
    safe_label,
    validate_entry,
)


def _err(code: str, field: str, message: str) -> dict[str, str]:
    return {"code": code, "field": field, "message": message}


def _md_inline(value: Any, limit: int = 120) -> str:
    """Neutralise untrusted text for a Markdown step summary or log line."""
    text = str(value).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = "".join(ch if ch.isprintable() else "?" for ch in text)
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    # Error and warning messages embed untrusted values (for example changed
    # file names). Escape Markdown/HTML syntax as numeric entities so those
    # values remain readable as text but cannot become links, HTML, headings
    # or formatting in the Actions step summary.
    entities = {
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
        "`": "&#96;", "[": "&#91;", "]": "&#93;", "(": "&#40;", ")": "&#41;",
        "*": "&#42;", "_": "&#95;", "~": "&#126;", "#": "&#35;", "|": "&#124;",
        "\\": "&#92;", "!": "&#33;", "{": "&#123;", "}": "&#125;",
    }
    return text.translate(str.maketrans(entities))


def _md_code(value: Any, limit: int = 200) -> str:
    return "`" + _md_inline(value, limit).replace("|", "\\|") + "`"


def validate_pull_request(
    pr: Any,
    files: Any,
    fetch_content: Callable[[dict[str, Any], str], bytes | str],
    *,
    duplicate: bool = False,
) -> dict[str, Any]:
    """Pure-ish validation core (network is injected via ``fetch_content``).

    ``pr`` and ``files`` are GitHub-shaped dicts. ``fetch_content(pr, filename)``
    returns raw YAML bytes/text or raises. Returns a JSON-serialisable result.
    """
    classification = inspect_pr(pr, files=files, duplicate=duplicate)
    state = classification["state"]
    errors: list[dict[str, str]] = []
    warnings: list[str] = []
    filename = classification.get("filename")
    title: str | None = None
    draft = state == "draft"

    if state == "eligible":
        pass
    elif draft:
        # A Draft is not eligible at freeze, but while someone is drafting it we
        # still give useful format feedback instead of only saying "Draft".
        warnings.append(
            "当前 PR 仍是 Draft（草稿）：格式校验可以作为参考，但草稿在冻结时一律不具备资格；请在截止前点击 Ready for review。"
        )
        file_check = validate_changed_files(files, classification.get("pr_author"))
        if not file_check["ok"]:
            errors.extend(file_check["errors"])
            filename = None
        else:
            filename = file_check["filename"]
    else:
        errors.extend(classification["errors"])

    if not errors and isinstance(filename, str):
        try:
            raw = fetch_content(pr, filename)
        except SubmissionUnavailable as exc:
            errors.append(
                _err(
                    getattr(exc, "code", "submission_unavailable"),
                    "$file",
                    "无法从 PR 的 head 提交读取报名表。请确认 Fork 公开、head 分支未删除，且文件存在于该提交中。",
                )
            )
        except Exception:
            errors.append(
                _err(
                    "submission_unavailable",
                    "$file",
                    "暂时无法读取报名表内容（网络/权限/PR head 仓库不可用）；请稍后重试或检查 Fork 是否公开。",
                )
            )
        else:
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if not isinstance(raw, (bytes, bytearray)):
                errors.append(_err("submission_unavailable", "$file", "无法读取报名表内容。"))
            elif len(raw) > MAX_FILE_BYTES:
                errors.append(
                    _err("file_too_large", "$file", f"报名表文件超过 {MAX_FILE_BYTES // 1024} KiB 上限。")
                )
            else:
                data, parse_errors = parse_yaml_bytes(bytes(raw))
                if parse_errors:
                    errors.extend(parse_errors)
                else:
                    result = validate_entry(
                        data,
                        filename=filename,
                        pr_author=classification.get("pr_author"),
                    )
                    errors.extend(result["errors"])
                    warnings.extend(result["warnings"])
                    if result["ok"] and result.get("entry"):
                        title = result["entry"]["title"]

    ok = len(errors) == 0
    if ok and draft:
        final_state = "valid_draft"
    elif ok:
        final_state = "valid"
    elif state in ("eligible", "draft"):
        final_state = "invalid"
    else:
        final_state = state

    return {
        "ok": ok,
        "state": final_state,
        "classification": state,
        "draft": draft,
        "pr_number": classification.get("pr_number") if isinstance(classification.get("pr_number"), int) else None,
        "pr_author": classification.get("pr_author"),
        "pr_created_at": classification.get("pr_created_at"),
        "filename": filename if isinstance(filename, str) else None,
        "title": title,
        "errors": errors,
        "warnings": warnings,
        "files_checked": classification.get("files_checked", False),
    }


def render_summary(result: dict[str, Any]) -> str:
    """Render a Chinese Markdown report; all untrusted strings are neutralised."""
    ok = bool(result.get("ok"))
    draft = bool(result.get("draft"))
    if ok and draft:
        headline = "⚠️ 草稿格式通过（Draft 冻结时无效）"
    elif ok:
        headline = "✅ 格式校验通过"
    else:
        headline = "❌ 未通过"

    lines: list[str] = [
        "# 2027 AI 村晚 · 投稿 PR 校验",
        "",
        f"**结果：{headline}**",
        "",
        f"- PR：{_md_inline('#' + str(result['pr_number']) if result.get('pr_number') is not None else '未知', 20)}",
        f"- 提交账号：{_md_code(result['pr_author']) if result.get('pr_author') else '—'}",
        f"- 改动文件：{_md_code(result['filename']) if result.get('filename') else '—'}",
    ]
    if result.get("title"):
        lines.append(f"- 标题：{_md_inline(result['title'], 80)}")
    lines.append("")

    if result.get("errors"):
        lines += ["## 需要修正（请在本 PR 中直接修改）", ""]
        for err in result["errors"]:
            message = err.get("message", "校验失败。") if isinstance(err, dict) else "校验失败。"
            lines.append(f"- {_md_inline(message, 1200)}")
        lines.append("")

    if result.get("warnings"):
        lines += ["## 提醒", ""]
        for warning in result["warnings"]:
            lines.append(f"- {_md_inline(warning, 1200)}")
        lines.append("")

    if ok and not draft:
        lines += [
            "这份 PR 当前通过了**格式与文件规则**预检，但仍需在冻结时满足：PR 保持 Open、非 Draft、`created_at ≤ 2027-01-09 23:59:59 +08`、该账号此前没有更早的有效投稿、且排在最多 120 个有效 PR 之内。",
            "最终是否进入评审，以 `review/queue.json` 冻结结果为准。",
            "",
        ]
    elif ok and draft:
        lines += [
            "格式本身没有发现问题；但**草稿（Draft）在冻结时不具备资格**。准备好后请在 GitHub 上点击 **Ready for review**，并等待本检查重新运行。",
            "",
        ]
    else:
        lines += [
            "请只修改 `submissions/<你的 GitHub 用户名>.yml` 这一个文件，并确认：文件名 = `author.github` = PR 作者账号（不区分大小写）；模板示例内容已全部替换；视频链接是公开可访问的 `https://` 链接。",
            "完整说明：[submissions/README.md](https://github.com/kanghelyu/open-gala-2027/blob/main/submissions/README.md) · [TERMS.md](https://github.com/kanghelyu/open-gala-2027/blob/main/TERMS.md) · [docs/RULES.md](https://github.com/kanghelyu/open-gala-2027/blob/main/docs/RULES.md)",
            "",
        ]

    lines += [
        "---",
        "自动校验只检查格式、文件规则与当前 PR 状态，**不评价创意、不预测入选、也不构成对平台可播/权利的最终确认**。主办方不会自动合并投稿 PR；请勿自行合并。",
    ]
    return "\n".join(lines) + "\n"


def _append_step_summary(text: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text)
    except OSError:
        # A missing summary must never turn a valid PR into a failed check.
        pass


def _resolve_pr_number(args: argparse.Namespace) -> int:
    candidates: list[Any] = [args.pr, os.environ.get("PR_NUMBER")]
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if event_path:
        try:
            event = json.loads(Path(event_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            event = None
        if isinstance(event, dict):
            pr_obj = event.get("pull_request")
            if isinstance(pr_obj, dict):
                candidates.append(pr_obj.get("number"))
            candidates.append(event.get("number"))
    for value in candidates:
        if value is None or isinstance(value, bool):
            continue
        try:
            number = int(value)
        except (TypeError, ValueError):
            continue
        if number > 0:
            return number
    raise ValueError("缺少 PR 编号（请设置 PR_NUMBER 或 --pr）")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验一个投稿 PR 的当前格式与状态（只读 GitHub API；不执行 PR 代码）。")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"), help="owner/name；默认 GITHUB_REPOSITORY")
    parser.add_argument("--pr", default=None, help="PR 编号；默认 PR_NUMBER 或事件载荷")
    parser.add_argument("--json", action="store_true", help="只输出机器可读 JSON（不写 step summary）")
    parser.add_argument("--no-summary", action="store_true", help="不写 GITHUB_STEP_SUMMARY")
    args = parser.parse_args(argv)

    repo = args.repo
    if not repo or "/" not in repo:
        print("错误：缺少 GITHUB_REPOSITORY（owner/name）或 --repo。", file=sys.stderr)
        return 2
    try:
        pr_number = _resolve_pr_number(args)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        client = GitHubClient(repo, token)
        pulls = client.list_pull_requests()
        pr = next((p for p in pulls if isinstance(p, dict) and p.get("number") == pr_number), None)
        if pr is None:
            print(f"错误：在 {repo} 中找不到 PR #{pr_number}。", file=sys.stderr)
            return 1
        files = client.list_pr_files(pr_number)
        # Re-read the PR object after files? The list snapshot is enough for this
        # pre-check; freeze is the single authoritative snapshot at deadline.
        result = validate_pull_request(pr, files, client.fetch_submission)
        result["pr_number"] = pr_number
    except GitHubAPIError as exc:
        print(f"GitHub API 读取失败：{safe_label(str(exc), 300)}", file=sys.stderr)
        return 1
    except Exception as exc:  # network / malformed API response; no secrets in logs
        print(f"校验执行失败（{type(exc).__name__}）：{safe_label(str(exc), 200)}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        report = render_summary(result)
        print(report, end="")
        if not args.no_summary:
            _append_step_summary(report)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
