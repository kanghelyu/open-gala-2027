#!/usr/bin/env python3
"""Validate one 2027 开源村晚 submission form.

Trusted code: this module treats every YAML value as untrusted data. It never
executes, imports, evaluates or resolves URLs found in a submission.

Exit codes for the CLI:
  0  valid (machine JSON on stdout, ``ok: true``)
  1  invalid entry, unreadable YAML file, or file larger than 64 KiB
  2  usage / missing command-line argument
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

try:
    import yaml
except ModuleNotFoundError:  # pragma: no cover - runners install PyYAML
    yaml = None  # type: ignore[assignment]

VERSION = "1.0.0"
SCHEMA_VERSION = 1
TERMS_VERSION = "1.0"
LICENSE_ID = "CC-BY-SA-4.0"
MAX_FILE_BYTES = 64 * 1024  # 64 KiB
MIN_DURATION = 30
MAX_DURATION = 900
MAX_URL_LEN = 2048
MAX_TEXT = 500
MAX_CONTACT = 254

AUTHOR_GITHUB_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
# Exactly one flat file directly under submissions/, named <login>.yml.
SUBMISSION_PATH_RE = re.compile(
    r"^submissions/(?P<login>[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)\.yml$"
)
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")

REQUIRED_FIELDS = (
    "version",
    "terms_version",
    "title",
    "author",
    "declared_duration_seconds",
    "video_url",
    "language",
    "license",
    "original_work",
    "rights_affirmed",
    "no_unauthorized_third_party",
    "privacy_affirmed",
    "minors_appear",
    "guardian_consent",
    "ai_assisted",
    "third_party_assets",
)
OPTIONAL_FIELDS = (
    "download_url",
    "excerpt_permission",
    "excerpt_length_seconds",
    "content_notes",
    "contact_email",
    "contact_public",
)
ALLOWED_FIELDS = frozenset(REQUIRED_FIELDS + OPTIONAL_FIELDS)
AUTHOR_FIELDS = frozenset({"github", "display"})
AI_FIELDS = frozenset({"used", "tools", "details"})
ASSET_FIELDS = frozenset({"name", "source", "license"})


# --------------------------------------------------------------------------
# Strict YAML loading
# --------------------------------------------------------------------------

if yaml is not None:

    class _UniqueKeyLoader(yaml.SafeLoader):
        """SafeLoader that rejects duplicate mapping keys instead of last-wins."""

    def _construct_mapping(loader: "_UniqueKeyLoader", node: Any, deep: bool = False) -> dict:
        mapping: dict = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            try:
                hash(key)
            except TypeError as exc:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    "found unhashable key",
                    key_node.start_mark,
                ) from exc
            if key in mapping:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"duplicate key（重复键）: {key!r}",
                    key_node.start_mark,
                )
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping

    _UniqueKeyLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping
    )


def load_yaml_strict(text: str) -> Any:
    """Parse one YAML document with SafeLoader + duplicate-key rejection."""
    if yaml is None:
        raise RuntimeError("PyYAML is required to parse submission YAML")
    return yaml.load(text, Loader=_UniqueKeyLoader)  # noqa: S506 - SafeLoader subclass


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _err(code: str, field: str, message: str) -> dict[str, str]:
    return {"code": code, "field": field, "message": message}


def safe_label(value: Any, limit: int = 40) -> str:
    """Return a short printable label for untrusted keys in error messages."""
    text = str(value)
    cleaned = "".join(ch if ch.isprintable() and unicodedata.category(ch) != "Cf" else "?" for ch in text)
    return cleaned[:limit] + ("…" if len(cleaned) > limit else "")


def _has_control_chars(text: str) -> bool:
    """True for control/format characters (including newlines and bidi marks)."""
    return any(unicodedata.category(ch).startswith("C") for ch in text)


def _text_field(
    value: Any,
    field: str,
    errors: list[dict[str, str]],
    *,
    min_len: int = 1,
    max_len: int = MAX_TEXT,
    allow_empty: bool = False,
) -> str | None:
    if not isinstance(value, str):
        errors.append(_err("type_error", field, f"{field} 必须是字符串。"))
        return None
    stripped = value.strip()
    if not stripped:
        if allow_empty:
            return ""
        errors.append(_err("empty", field, f"{field} 不能为空。"))
        return None
    if _has_control_chars(stripped):
        errors.append(_err("control_char", field, f"{field} 不能包含换行、控制字符或不可见格式字符。"))
        return None
    if not (min_len <= len(stripped) <= max_len):
        errors.append(
            _err("length", field, f"{field} 长度须为 {min_len}–{max_len} 个字符（当前 {len(stripped)}）。")
        )
        return None
    return stripped


def _require_true(
    data: dict[str, Any], field: str, errors: list[dict[str, str]], message: str
) -> None:
    if field not in data:
        return  # reported once by the missing-required-fields pass
    value = data[field]
    if value is not True:
        errors.append(_err("must_be_true", field, message))


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_public_https_url(value: Any) -> bool:
    """Static check for an https URL that looks publicly routable.

    This does NOT fetch the URL and cannot prove public reachability, liveness,
    absence of malware, or that the host actually serves a video.
    """
    if not isinstance(value, str):
        return False
    if not value or len(value) > MAX_URL_LEN:
        return False
    if any(ch.isspace() or unicodedata.category(ch).startswith("C") for ch in value):
        return False
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    if parts.scheme.lower() != "https":
        return False
    if parts.username is not None or parts.password is not None:
        return False
    try:
        host = parts.hostname
        port = parts.port
    except ValueError:
        return False
    if not host:
        return False
    if port is not None and not (1 <= port <= 65535):
        return False
    host_l = host.rstrip(".").lower()
    if not host_l:
        return False
    if host_l == "localhost" or host_l.endswith((".localhost", ".local", ".internal")):
        return False
    try:
        ip = ipaddress.ip_address(host_l)
    except ValueError:
        # A DNS name must contain a dot and non-empty labels.
        labels = host_l.split(".")
        if len(labels) < 2 or any(not label for label in labels):
            return False
        return True
    return ip.is_global and not (
        ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified
    )


def validate_submission_path(filename: str, pr_author: str | None = None) -> tuple[str | None, list[dict[str, str]]]:
    """Check that a PR file path has the exact shape submissions/<login>.yml."""
    errors: list[dict[str, str]] = []
    if not isinstance(filename, str) or not filename:
        return None, [_err("filename_invalid", "filename", "缺少报名表路径。")]
    match = SUBMISSION_PATH_RE.fullmatch(filename)
    if match is None:
        return None, [
            _err(
                "filename_invalid",
                "filename",
                "报名表路径必须是 submissions/<你的GitHub用户名>.yml（只允许一个直接位于 submissions/ 下的 .yml 文件）。",
            )
        ]
    login = match.group("login")
    if pr_author is not None:
        if not isinstance(pr_author, str) or not AUTHOR_GITHUB_RE.fullmatch(pr_author):
            errors.append(_err("pr_author_invalid", "pr_author", "无法识别 PR 作者的 GitHub 用户名。"))
        elif login.lower() != pr_author.lower():
            errors.append(
                _err(
                    "filename_pr_author_mismatch",
                    "filename",
                    "报名表文件名中的用户名必须与 PR 作者（GitHub login）一致（不区分大小写）。",
                )
            )
    return login, errors


# --------------------------------------------------------------------------
# Pure validator
# --------------------------------------------------------------------------


def validate_entry(
    data: Any,
    *,
    filename: str | None = None,
    pr_author: str | None = None,
) -> dict[str, Any]:
    """Validate an already-parsed entry object.

    Returns ``{"ok": bool, "errors": [...], "warnings": [...], "entry": ...}``.
    ``entry`` is a normalized, whitelisted copy when ``ok`` is True, else None.
    No network or filesystem access is performed.
    """
    errors: list[dict[str, str]] = []
    warnings: list[str] = []

    if not isinstance(data, dict):
        errors.append(_err("not_mapping", "", "报名表顶层必须是一个 YAML 映射（key: value）。"))
        return {"ok": False, "errors": errors, "warnings": warnings, "entry": None}

    # Unknown fields (report before type checks so typos are visible).
    for key in data:
        if key not in ALLOWED_FIELDS:
            errors.append(
                _err(
                    "unknown_field",
                    safe_label(key),
                    f"未知字段 `{safe_label(key)}`；请对照 submissions/_template.yml，不要自造字段。",
                )
            )
    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(_err("missing_required", field, f"缺少必填字段 `{field}`。"))

    # version / terms_version
    if "version" in data and not (_is_int(data["version"]) and data["version"] == 1):
        errors.append(_err("unsupported_version", "version", "version 必须是整数 1。"))
    if "terms_version" in data and data["terms_version"] != TERMS_VERSION:
        errors.append(
            _err("unsupported_terms_version", "terms_version", 'terms_version 必须是字符串 "1.0"（TERMS.md v1.0）。')
        )

    title = None
    if "title" in data:
        if isinstance(data["title"], str):
            title = data["title"].strip()
            if title == "":
                errors.append(_err("empty", "title", "title 不能为空。"))
            elif _has_control_chars(title):
                errors.append(_err("control_char", "title", "title 不能包含换行、控制字符或不可见格式字符。"))
            elif len(title) > 80:
                errors.append(_err("length", "title", f"title 须为 1–80 个字符（当前 {len(title)}）。"))
        else:
            errors.append(_err("type_error", "title", "title 必须是字符串。"))

    # author
    author_github = None
    display = None
    if "author" in data:
        author = data["author"]
        if not isinstance(author, dict):
            errors.append(_err("type_error", "author", "author 必须是包含 github 与 display 的映射。"))
        else:
            for key in author:
                if key not in AUTHOR_FIELDS:
                    errors.append(
                        _err("unknown_field", f"author.{safe_label(key)}", f"author 中未知字段 `{safe_label(key)}`。")
                    )
            for field in ("github", "display"):
                if field not in author:
                    errors.append(_err("missing_required", f"author.{field}", f"缺少必填字段 `author.{field}`。"))
            if "github" in author:
                gh = author["github"]
                if not isinstance(gh, str) or not AUTHOR_GITHUB_RE.fullmatch(gh):
                    errors.append(
                        _err(
                            "invalid_github_login",
                            "author.github",
                            "author.github 必须是合法的 GitHub 用户名（1–39 位字母、数字或连字符，不能以连字符开头/结尾）。",
                        )
                    )
                else:
                    author_github = gh
            if "display" in author:
                display = _text_field(author["display"], "author.display", errors, min_len=1, max_len=40)

    # Identity checks: file name, PR author and YAML author.github must agree.
    path_login = None
    if filename is not None:
        path_login, path_errors = validate_submission_path(filename, pr_author)
        errors.extend(path_errors)
    elif pr_author is not None and not (
        isinstance(pr_author, str) and AUTHOR_GITHUB_RE.fullmatch(pr_author)
    ):
        errors.append(_err("pr_author_invalid", "pr_author", "无法识别 PR 作者的 GitHub 用户名。"))
    if path_login is not None and author_github is not None and path_login.lower() != author_github.lower():
        errors.append(
            _err(
                "filename_author_mismatch",
                "author.github",
                "author.github 必须与报名表文件名中的 GitHub 用户名一致（不区分大小写）。",
            )
        )
    if pr_author is not None and author_github is not None and pr_author.lower() != author_github.lower():
        errors.append(
            _err(
                "pr_author_mismatch",
                "author.github",
                "author.github 必须与提交 PR 的 GitHub 账号一致（不区分大小写）。",
            )
        )
    if pr_author is not None and path_login is None and isinstance(pr_author, str) and pr_author.lower() == "template":
        warnings.append("模板文件 submissions/_template.yml 本身不是有效投稿；请复制内容到 submissions/<你的用户名>.yml。")

    # Durations
    declared: int | None = None
    if "declared_duration_seconds" in data:
        raw_dur = data["declared_duration_seconds"]
        if not _is_int(raw_dur):
            errors.append(
                _err("invalid_duration", "declared_duration_seconds", "declared_duration_seconds 必须是整数秒（30–900），不能是小数、字符串或布尔值。")
            )
        elif not (MIN_DURATION <= raw_dur <= MAX_DURATION):
            errors.append(
                _err(
                    "duration_out_of_range",
                    "declared_duration_seconds",
                    f"节目时长必须在 {MIN_DURATION}–{MAX_DURATION} 秒之间（当前 {raw_dur}）。",
                )
            )
        else:
            declared = raw_dur

    # URLs
    video_url = None
    if "video_url" in data:
        if is_public_https_url(data["video_url"]):
            video_url = data["video_url"]
        else:
            errors.append(
                _err(
                    "invalid_video_url",
                    "video_url",
                    "video_url 必须是可公开访问的 https:// 链接（不能是 http、localhost、内网地址或带账号密码的 URL）。",
                )
            )
    download_url = None
    if "download_url" in data and data["download_url"] not in (None, ""):
        if is_public_https_url(data["download_url"]):
            download_url = data["download_url"]
        else:
            errors.append(
                _err(
                    "invalid_download_url",
                    "download_url",
                    "download_url 若填写，必须是可公开访问的 https:// 链接（也可留空或删除该字段）。",
                )
            )

    language = None
    if "language" in data:
        if data["language"] not in ("zh", "other"):
            errors.append(_err("invalid_language", "language", 'language 只能是 "zh" 或 "other"。'))
        else:
            language = data["language"]

    if "license" in data and data["license"] != LICENSE_ID:
        errors.append(_err("invalid_license", "license", f'license 必须填写 "{LICENSE_ID}"（不接受其他许可）。'))

    # Rights affirmations
    _require_true(data, "original_work", errors, "original_work 必须为 true：本节目须为原创/新作，不是搬运或重传他人完整节目。")
    _require_true(
        data,
        "rights_affirmed",
        errors,
        "rights_affirmed 必须为 true：须确认拥有或已取得视频、画面、音乐、字体、商标、声音/肖像等全部所需权利。",
    )
    _require_true(
        data,
        "no_unauthorized_third_party",
        errors,
        "no_unauthorized_third_party 必须为 true：不含未授权第三方素材，且第三方素材已在 third_party_assets 完整披露。",
    )
    _require_true(
        data,
        "privacy_affirmed",
        errors,
        "privacy_affirmed 必须为 true：不含他人隐私、未同意的个人信息、人肉或跟踪内容。",
    )

    minors_appear = data.get("minors_appear")
    guardian_consent = data.get("guardian_consent")
    if "minors_appear" in data and not isinstance(minors_appear, bool):
        errors.append(_err("type_error", "minors_appear", "minors_appear 必须是布尔值 true/false。"))
    if "guardian_consent" in data and not isinstance(guardian_consent, bool):
        errors.append(_err("type_error", "guardian_consent", "guardian_consent 必须是布尔值 true/false。"))
    if isinstance(minors_appear, bool) and isinstance(guardian_consent, bool):
        if minors_appear and not guardian_consent:
            errors.append(
                _err(
                    "guardian_consent_required",
                    "guardian_consent",
                    "minors_appear 为 true 时，guardian_consent 必须为 true（未成年人出镜须取得监护人同意）。",
                )
            )
        if not minors_appear and guardian_consent:
            errors.append(
                _err(
                    "guardian_consent_unexpected",
                    "guardian_consent",
                    "minors_appear 为 false 时 guardian_consent 应为 false；请如实填写。",
                )
            )

    # AI-assisted disclosure
    ai_norm = None
    if "ai_assisted" in data:
        ai = data["ai_assisted"]
        if not isinstance(ai, dict):
            errors.append(_err("type_error", "ai_assisted", "ai_assisted 必须是包含 used、tools、details 的映射。"))
        else:
            for key in ai:
                if key not in AI_FIELDS:
                    errors.append(
                        _err("unknown_field", f"ai_assisted.{safe_label(key)}", f"ai_assisted 中未知字段 `{safe_label(key)}`。")
                    )
            for field in ("used", "tools", "details"):
                if field not in ai:
                    errors.append(_err("missing_required", f"ai_assisted.{field}", f"缺少必填字段 `ai_assisted.{field}`。"))
            used = ai.get("used")
            if "used" in ai and not isinstance(used, bool):
                errors.append(_err("type_error", "ai_assisted.used", "ai_assisted.used 必须是布尔值 true/false。"))
                used = None
            tools = ai.get("tools")
            details = ai.get("details")
            if not isinstance(tools, str):
                errors.append(_err("type_error", "ai_assisted.tools", "ai_assisted.tools 必须是字符串。"))
                tools = None
            if not isinstance(details, str):
                errors.append(_err("type_error", "ai_assisted.details", "ai_assisted.details 必须是字符串。"))
                details = None
            if isinstance(used, bool):
                if used:
                    tools_s = _text_field(tools, "ai_assisted.tools", errors, min_len=1, max_len=200)
                    details_s = _text_field(details, "ai_assisted.details", errors, min_len=1, max_len=1000)
                    if tools_s is not None and details_s is not None:
                        ai_norm = {"used": True, "tools": tools_s, "details": details_s}
                else:
                    tools_s = tools.strip() if isinstance(tools, str) else None
                    details_s = details.strip() if isinstance(details, str) else None
                    if tools_s:
                        errors.append(
                            _err("ai_tools_unexpected", "ai_assisted.tools", "used 为 false 时 tools 请留空字符串；若使用了 AI，请将 used 设为 true 并如实披露。")
                        )
                    if details_s:
                        errors.append(
                            _err("ai_details_unexpected", "ai_assisted.details", "used 为 false 时 details 请留空字符串；若使用了 AI，请将 used 设为 true 并如实披露。")
                        )
                    if tools_s == "" and details_s == "":
                        ai_norm = {"used": False, "tools": "", "details": ""}

    # Third-party assets
    assets_norm: list[dict[str, str]] | None = None
    if "third_party_assets" in data:
        raw_assets = data["third_party_assets"]
        if not isinstance(raw_assets, list):
            errors.append(_err("type_error", "third_party_assets", "third_party_assets 必须是列表（没有则写 []）。"))
        else:
            if len(raw_assets) > 50:
                errors.append(_err("too_many", "third_party_assets", "third_party_assets 最多列出 50 项。"))
            assets_norm = []
            for idx, item in enumerate(raw_assets[:50]):
                prefix = f"third_party_assets[{idx}]"
                if not isinstance(item, dict):
                    errors.append(_err("type_error", prefix, f"{prefix} 必须是包含 name、source、license 的映射。"))
                    continue
                for key in item:
                    if key not in ASSET_FIELDS:
                        errors.append(
                            _err("unknown_field", f"{prefix}.{safe_label(key)}", f"{prefix} 中未知字段 `{safe_label(key)}`。")
                        )
                item_norm: dict[str, str] = {}
                for field in ("name", "source", "license"):
                    if field not in item:
                        errors.append(_err("missing_required", f"{prefix}.{field}", f"缺少必填字段 `{prefix}.{field}`。"))
                        continue
                    val = _text_field(item[field], f"{prefix}.{field}", errors, min_len=1, max_len=200)
                    if val is not None:
                        item_norm[field] = val
                if len(item_norm) == 3:
                    assets_norm.append(item_norm)

    # Excerpt permission (default false) and authorized length.
    excerpt_permission = data.get("excerpt_permission", False)
    excerpt_length = data.get("excerpt_length_seconds", None)
    if not isinstance(excerpt_permission, bool):
        errors.append(_err("type_error", "excerpt_permission", "excerpt_permission 必须是布尔值 true/false。"))
        excerpt_permission = False
    if excerpt_permission:
        if excerpt_length is None:
            errors.append(
                _err("excerpt_length_required", "excerpt_length_seconds", "excerpt_permission 为 true 时必须填写 excerpt_length_seconds（30–声明时长）。")
            )
        elif not _is_int(excerpt_length):
            errors.append(_err("invalid_excerpt_length", "excerpt_length_seconds", "excerpt_length_seconds 必须是整数秒，不能为小数、字符串或布尔值。"))
            excerpt_length = None
        elif not (MIN_DURATION <= excerpt_length <= MAX_DURATION):
            errors.append(
                _err(
                    "excerpt_length_out_of_range",
                    "excerpt_length_seconds",
                    f"excerpt_length_seconds 必须在 {MIN_DURATION}–{MAX_DURATION} 秒之间。",
                )
            )
            excerpt_length = None
        elif declared is not None and excerpt_length > declared:
            errors.append(
                _err(
                    "excerpt_longer_than_work",
                    "excerpt_length_seconds",
                    f"excerpt_length_seconds 不能超过 declared_duration_seconds（{declared}）。",
                )
            )
            excerpt_length = None
    else:
        if excerpt_length is not None:
            errors.append(
                _err(
                    "excerpt_length_not_allowed",
                    "excerpt_length_seconds",
                    "excerpt_permission 为 false 时 excerpt_length_seconds 必须为 null 或省略；不允许节选。",
                )
            )
            excerpt_length = None

    # Optional small notes.
    content_notes = ""
    if "content_notes" in data and data["content_notes"] is not None:
        content_notes = _text_field(data["content_notes"], "content_notes", errors, min_len=0, max_len=MAX_TEXT, allow_empty=True) or ""

    # Optional contact; never echoed in errors or written to queue.json.
    contact_email = None
    contact_public = False
    if "contact_email" in data and data["contact_email"] not in (None, ""):
        raw_email = data["contact_email"]
        if isinstance(raw_email, str):
            candidate = raw_email.strip()
            if len(candidate) <= MAX_CONTACT and EMAIL_RE.fullmatch(candidate) and not _has_control_chars(candidate):
                contact_email = candidate
            else:
                errors.append(_err("invalid_contact_email", "contact_email", "contact_email 格式不正确；建议直接删除，改用 GitHub 联系。"))
        else:
            errors.append(_err("type_error", "contact_email", "contact_email 必须是字符串或留空；建议直接删除，改用 GitHub 联系。"))
    if "contact_public" in data:
        if isinstance(data["contact_public"], bool):
            contact_public = data["contact_public"]
            if contact_public and contact_email is None:
                errors.append(_err("contact_public_without_email", "contact_public", "contact_public 为 true 时必须填写 contact_email。"))
        else:
            errors.append(_err("type_error", "contact_public", "contact_public 必须是布尔值 true/false。"))

    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings, "entry": None}

    entry = {
        "version": 1,
        "terms_version": TERMS_VERSION,
        "title": title,
        "author": {"github": author_github, "display": display},
        "declared_duration_seconds": declared,
        "video_url": video_url,
        "download_url": download_url,
        "language": language,
        "license": LICENSE_ID,
        "original_work": True,
        "rights_affirmed": True,
        "no_unauthorized_third_party": True,
        "privacy_affirmed": True,
        "minors_appear": minors_appear,
        "guardian_consent": guardian_consent,
        "ai_assisted": ai_norm,
        "third_party_assets": assets_norm,
        "excerpt_permission": excerpt_permission,
        "excerpt_length_seconds": excerpt_length,
        "content_notes": content_notes,
        "contact_email": contact_email,
        "contact_public": contact_public,
    }
    return {"ok": True, "errors": [], "warnings": warnings, "entry": entry}


# --------------------------------------------------------------------------
# File-level helpers and CLI
# --------------------------------------------------------------------------


def load_entry_file(path: str | Path) -> dict[str, Any]:
    """Read a YAML submission file from disk with the 64 KiB limit."""
    p = Path(path)
    errors: list[dict[str, str]] = []
    try:
        raw = p.read_bytes()
    except OSError:
        return {
            "ok": False,
            "errors": [_err("file_unreadable", "$file", "无法读取报名表文件。")],
            "warnings": [],
            "entry": None,
            "raw_sha256": None,
            "size_bytes": None,
        }
    import hashlib

    digest = hashlib.sha256(raw).hexdigest()
    if len(raw) > MAX_FILE_BYTES:
        return {
            "ok": False,
            "errors": [_err("file_too_large", "$file", f"报名表文件超过 {MAX_FILE_BYTES // 1024} KiB 上限。")],
            "warnings": [],
            "entry": None,
            "raw_sha256": digest,
            "size_bytes": len(raw),
        }
    data, parse_errors = parse_yaml_bytes(raw)
    if parse_errors:
        return {
            "ok": False,
            "errors": parse_errors,
            "warnings": [],
            "entry": None,
            "raw_sha256": digest,
            "size_bytes": len(raw),
        }
    result = validate_entry(data)
    result.update({"raw_sha256": digest, "size_bytes": len(raw)})
    return result


def parse_yaml_bytes(raw: bytes) -> tuple[Any, list[dict[str, str]]]:
    """Decode UTF-8 and parse YAML strictly, returning Chinese error records."""
    if len(raw) > MAX_FILE_BYTES:
        return None, [_err("file_too_large", "$file", f"报名表文件超过 {MAX_FILE_BYTES // 1024} KiB 上限。")]
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, [_err("encoding_error", "$file", "报名表必须是 UTF-8 编码的 YAML 文本。")]
    if "\x00" in text:
        return None, [_err("parse_error", "$file", "报名表包含 NUL 字符，无法解析。")]
    try:
        data = load_yaml_strict(text)
    except Exception as exc:  # yaml.YAMLError and loader edge cases
        message = "YAML 解析失败，请检查缩进、冒号与引号。"
        if yaml is not None and isinstance(exc, yaml.YAMLError):
            mark = getattr(exc, "problem_mark", None)
            problem = getattr(exc, "problem", None)
            if mark is not None:
                message = f"YAML 解析失败（第 {mark.line + 1} 行，第 {mark.column + 1} 列）：{safe_label(problem or '语法错误', 120)}"
        return None, [_err("parse_error", "$file", message)]
    return data, []


def validate_file(
    path: str | Path,
    *,
    filename: str | None = None,
    pr_author: str | None = None,
) -> dict[str, Any]:
    """File-level validation for one form; optionally enforce file path and PR author."""
    result = load_entry_file(path)
    if not result["ok"]:
        return result
    schema_check = validate_entry(result["entry"], filename=filename, pr_author=pr_author)
    schema_check.update({"raw_sha256": result["raw_sha256"], "size_bytes": result["size_bytes"]})
    return schema_check


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 2027 开源村晚报名表 YAML（仅本地静态校验）。")
    parser.add_argument("yaml_file", help="报名表 YAML 文件路径，例如 submissions/your-login.yml")
    parser.add_argument("--path", dest="submission_path", default=None, help="覆盖文件在 PR 中的预期路径，例如 submissions/your-login.yml")
    parser.add_argument("--pr-author", default=None, help="PR 作者的 GitHub login（用于一致性校验）")
    parser.add_argument("--json", action="store_true", help="输出完整机器可读 JSON（默认即 JSON，此选项保留兼容）")
    args = parser.parse_args(argv)

    result = validate_file(args.yaml_file, filename=args.submission_path, pr_author=args.pr_author)
    public_result: dict[str, Any] = {
        "ok": result["ok"],
        "file": safe_label(args.yaml_file, 200),
        "errors": result["errors"],
        "warnings": result.get("warnings", []),
        "entry": None,
    }
    if result["ok"] and result.get("entry"):
        entry = result["entry"]
        public_result["entry"] = {
            "title": entry["title"],
            "author": entry["author"],
            "declared_duration_seconds": entry["declared_duration_seconds"],
            "excerpt_permission": entry["excerpt_permission"],
            "excerpt_length_seconds": entry["excerpt_length_seconds"],
        }
    print(json.dumps(public_result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
