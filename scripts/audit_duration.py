#!/usr/bin/env python3
"""Audit a 4-hour playbill ledger for 2027 AI 村晚.

This is an OFFLINE LEDGER AUDITOR, not the final-render QC. It verifies the JSON
playbill arithmetic and policy constraints; it does not inspect media files,
decode frames, or prove that an encoder produced the promised frames. Final
media QC is a separate human/ffprobe step described in docs/BROADCAST.md.

Policy encoded here (see docs/BROADCAST.md):
  * exactly 14,400 s = 432,000 frames at 30 fps;
  * four hourly blocks, each exactly 3,600 s = 108,000 frames;
  * works are final-ranked 1..N, N in [12, 40], and appear in ascending rank;
  * full works use their declared duration; excerpts only when explicitly
    permitted and exactly the authorised excerpt length;
  * organizer-produced fillers are labelled by category and capped at 3,600 s
    (60 min, 25%); submitted-program runtime must be at least 10,800 s (180 min);
  * every segment has an integer frame count equal to round(duration_seconds*30)
    and the segment seconds sum to 14,400.

Exit codes: 0 valid; 1 invalid; 2 unreadable file / usage.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
FPS = 30
TARGET_SECONDS = 14400
TARGET_FRAMES = 432000
HOUR_SECONDS = 3600
HOUR_FRAMES = 108000
BLOCK_COUNT = 4
MAX_PROGRAMS = 40
MIN_PROGRAMS = 12  # 4h viability floor; below this, publish a shorter/alternate format instead.
MIN_SUBMITTED_SECONDS = 10800  # 3h; at least 75% of the 4h show must be submitted-program runtime.
MAX_FILLER_SECONDS = 3600  # 60 min; at most 25% organizer-produced material.
MIN_WORK_SECONDS = 30
MAX_WORK_SECONDS = 900
SCREENING_START_UTC = datetime(2027, 2, 5, 12, 0, 0, tzinfo=timezone.utc)  # 20:00 Asia/Shanghai
SCREENING_START_LOCAL = "2027-02-05T20:00:00+08:00"

WORK_CODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
SEGMENT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$")
FILLER_CATEGORIES = {
    "opening": "原创开场",
    "closing": "原创收尾",
    "bridge": "串场/原创补位",
    "bts": "幕后/原创补位",
    "credits": "片尾字幕/原创补位",
}
WORK_FIELDS = {
    "work_code",
    "rank",
    "title",
    "declared_duration_seconds",
    "excerpt_permission",
    "excerpt_length_seconds",
    "source_pr",
    "notes",
}
SEGMENT_FIELDS = {
    "id",
    "kind",
    "title",
    "duration_seconds",
    "duration_frames",
    "hour_block",
    "work_code",
    "organizer_produced",
    "category",
    "source_in_seconds",
    "source_out_seconds",
    "notes",
}
TOP_LEVEL_REQUIRED = (
    "schema_version",
    "playbill_id",
    "screening_start",
    "fps",
    "target_seconds",
    "target_frames",
    "works",
    "segments",
)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _decimal(value: Any) -> Decimal | None:
    """Convert a JSON number (int/float/Decimal, never bool) to finite Decimal."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        try:
            return Decimal(str(value))
        except InvalidOperation:
            return None
    return None


def _seconds_text(value: Decimal | None) -> str | None:
    if value is None:
        return None
    normalized = value.normalize()
    text = format(normalized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _frames_for(seconds: Decimal) -> int:
    """round(seconds * 30), half-up. Playbill durations should land on frames."""
    return int((seconds * FPS).to_integral_value(rounding=ROUND_HALF_UP))


def _clean_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value.strip()) <= 200


def _err(errors: list[dict[str, str]], code: str, path: str, message: str) -> None:
    errors.append({"code": code, "path": path, "message": message})


def audit_playbill(playbill: Any) -> dict[str, Any]:
    """Validate a parsed playbill object. Returns ok/errors/summary."""
    errors: list[dict[str, str]] = []

    def add(code: str, path: str, message: str) -> None:
        _err(errors, code, path, message)

    if not isinstance(playbill, dict):
        add("not_object", "$", "playbill 顶层必须是 JSON 对象。")
        return {"ok": False, "errors": errors, "summary": {}}

    for field in TOP_LEVEL_REQUIRED:
        if field not in playbill:
            add("missing_field", field, f"缺少必填字段 {field}。")
    if playbill.get("schema_version") != SCHEMA_VERSION or isinstance(playbill.get("schema_version"), bool):
        add("schema_version", "schema_version", f"schema_version 必须为整数 {SCHEMA_VERSION}。")
    if not _clean_text(playbill.get("playbill_id")):
        add("playbill_id", "playbill_id", "playbill_id 必须是 1–200 字符的非空字符串。")
    _validate_screening_start(playbill.get("screening_start"), add)
    if not _is_int(playbill.get("fps")) or playbill.get("fps") != FPS:
        add("fps", "fps", f"fps 必须为整数 {FPS}（30fps CFR）。")
    if not _is_int(playbill.get("target_seconds")) or playbill.get("target_seconds") != TARGET_SECONDS:
        add("target_seconds", "target_seconds", f"target_seconds 必须为 {TARGET_SECONDS}。")
    if not _is_int(playbill.get("target_frames")) or playbill.get("target_frames") != TARGET_FRAMES:
        add("target_frames", "target_frames", f"target_frames 必须为 {TARGET_FRAMES}。")

    # --- works -------------------------------------------------------------
    works_raw = playbill.get("works")
    works_by_code: dict[str, dict[str, Any]] = {}
    works_list: list[dict[str, Any]] = []
    works_count = 0
    if not isinstance(works_raw, list):
        add("works_not_list", "works", "works 必须是数组。")
        works_raw = []
    works_count = len(works_raw)
    if works_count > MAX_PROGRAMS:
        add("too_many_programs", "works", f"入选节目数为 {works_count}，超过上限 {MAX_PROGRAMS}。")
    if works_count < MIN_PROGRAMS:
        add(
            "too_few_works",
            "works",
            f"4 小时完整版至少需要 {MIN_PROGRAMS} 个入选节目（当前 {works_count}）；低于最低可行规模时，应按 docs/PLAN.md 在 2/3 前公告缩短版或改期，不得用串场硬凑。",
        )
    expected_rank = 0
    for idx, work in enumerate(works_raw):
        path = f"works[{idx}]"
        if not isinstance(work, dict):
            add("work_not_object", path, "works 的每项必须是对象。")
            continue
        expected_rank += 1
        for key in work:
            if key not in WORK_FIELDS:
                add("unknown_field", f"{path}.{key}", f"works 中出现未知字段 `{key}`。")
        code = work.get("work_code")
        if not isinstance(code, str) or not WORK_CODE_RE.fullmatch(code):
            add("work_code", f"{path}.work_code", "work_code 必须匹配 ^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$。")
            code = None
        elif code in works_by_code:
            add("duplicate_work_code", f"{path}.work_code", f"work_code `{code}` 重复。")
            code = None
        rank = work.get("rank")
        if not _is_int(rank) or rank != expected_rank:
            add("work_rank", f"{path}.rank", f"works 必须按最终名次升序排列，rank 依次为 1..{works_count}；此处应为 {expected_rank}。")
        title = work.get("title")
        if not _clean_text(title):
            add("work_title", f"{path}.title", "work title 必须是 1–200 字符的非空字符串。")
        declared = work.get("declared_duration_seconds")
        declared_ok = _is_int(declared) and MIN_WORK_SECONDS <= declared <= MAX_WORK_SECONDS
        if not declared_ok:
            add("declared_duration", f"{path}.declared_duration_seconds", f"declared_duration_seconds 必须是 {MIN_WORK_SECONDS}–{MAX_WORK_SECONDS} 的整数秒。")
        permission = work.get("excerpt_permission")
        if not isinstance(permission, bool):
            add("excerpt_permission", f"{path}.excerpt_permission", "excerpt_permission 必须是布尔值。")
        excerpt_length = work.get("excerpt_length_seconds")
        if permission is False:
            if excerpt_length is not None:
                add("excerpt_length_not_allowed", f"{path}.excerpt_length_seconds", "excerpt_permission 为 false 时 excerpt_length_seconds 必须为 null。")
        elif permission is True:
            if not _is_int(excerpt_length) or not (MIN_WORK_SECONDS <= excerpt_length <= MAX_WORK_SECONDS):
                add("excerpt_length", f"{path}.excerpt_length_seconds", f"授权节选长度 excerpt_length_seconds 必须是 {MIN_WORK_SECONDS}–{MAX_WORK_SECONDS} 的整数秒。")
            elif declared_ok and excerpt_length > declared:
                add("excerpt_too_long", f"{path}.excerpt_length_seconds", "授权节选长度不能超过 declared_duration_seconds。")
        if isinstance(permission, bool) and permission is True:
            pass  # permission true requires an integer excerpt length, checked above.
        normalized = {
            "work_code": code,
            "rank": rank if _is_int(rank) else None,
            "title": title.strip() if isinstance(title, str) else None,
            "declared_duration_seconds": declared if declared_ok else None,
            "excerpt_permission": permission if isinstance(permission, bool) else None,
            "excerpt_length_seconds": excerpt_length if _is_int(excerpt_length) else None,
        }
        works_list.append(normalized)
        if code is not None:
            works_by_code[code] = normalized

    # --- segments ----------------------------------------------------------
    segments_raw = playbill.get("segments")
    if not isinstance(segments_raw, list) or not segments_raw:
        add("segments_not_list", "segments", "segments 必须是非空数组。")
        segments_raw = []

    seen_ids: set[str] = set()
    used_work_codes: set[str] = set()
    last_submitted_rank = 0
    valid_segments = 0
    numeric_segments = 0
    total_seconds = Decimal(0)
    total_frames = 0
    filler_seconds = Decimal(0)
    filler_frames = 0
    submitted_seconds = Decimal(0)
    submitted_frames = 0
    full_count = 0
    excerpt_count = 0
    filler_count = 0
    block_frames: dict[int, int] = {b: 0 for b in range(1, BLOCK_COUNT + 1)}
    block_seconds: dict[int, Decimal] = {b: Decimal(0) for b in range(1, BLOCK_COUNT + 1)}
    block_present: dict[int, bool] = {b: False for b in range(1, BLOCK_COUNT + 1)}
    prev_block = 0
    normalized_segments: list[dict[str, Any]] = []

    for idx, seg in enumerate(segments_raw):
        path = f"segments[{idx}]"
        if not isinstance(seg, dict):
            add("segment_not_object", path, "segments 的每项必须是对象。")
            continue
        seg_start_errors = len(errors)
        for key in seg:
            if key not in SEGMENT_FIELDS:
                add("unknown_field", f"{path}.{key}", f"segments 中出现未知字段 `{key}`。")
        sid = seg.get("id")
        if not isinstance(sid, str) or not SEGMENT_ID_RE.fullmatch(sid):
            add("segment_id", f"{path}.id", "id 必须匹配 ^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$。")
        elif sid in seen_ids:
            add("duplicate_segment_id", f"{path}.id", f"segment id `{sid}` 重复。")
        else:
            seen_ids.add(sid)
        kind = seg.get("kind")
        if kind not in ("full", "excerpt", "filler"):
            add("segment_kind", f"{path}.kind", 'kind 必须是 "full"、"excerpt" 或 "filler"。')
            kind = None
        title = seg.get("title")
        if not _clean_text(title):
            add("segment_title", f"{path}.title", "title 必须是 1–200 字符的非空字符串。")
            title = None

        sec = _decimal(seg.get("duration_seconds"))
        if sec is None or sec <= 0:
            add("duration_seconds", f"{path}.duration_seconds", "duration_seconds 必须是大于 0 的有限数字。")
            sec = None
        expected_frames = _frames_for(sec) if sec is not None else None
        df = seg.get("duration_frames")
        frames_ok = _is_int(df) and df > 0
        if not frames_ok:
            add("duration_frames", f"{path}.duration_frames", "duration_frames 必须是正整数（不得为布尔值或小数）。")
        if sec is not None and frames_ok and df != expected_frames:
            add(
                "frame_rounding",
                f"{path}.duration_frames",
                f"duration_frames={df} 与 round(duration_seconds*30)={expected_frames} 不一致。",
            )
        hb = seg.get("hour_block")
        hb_ok = _is_int(hb) and 1 <= hb <= BLOCK_COUNT
        if not hb_ok:
            add("hour_block", f"{path}.hour_block", f"hour_block 必须是 1–{BLOCK_COUNT} 的整数。")
            hb = None
        else:
            if hb < prev_block:
                add("hour_block_order", f"{path}.hour_block", "segments 必须按播放顺序排列，hour_block 不得倒退。")
            prev_block = max(prev_block, hb)
            block_present[hb] = True

        work_code = seg.get("work_code")
        category = seg.get("category")
        organizer_produced = seg.get("organizer_produced")
        source_in = seg.get("source_in_seconds")
        source_out = seg.get("source_out_seconds")

        if kind in ("full", "excerpt"):
            if category is not None:
                add("unexpected_category", f"{path}.category", "full/excerpt 节目不应填写 filler 的 category。")
            if organizer_produced not in (None, False):
                add("unexpected_organizer_flag", f"{path}.organizer_produced", "入选节目不是组织者补位，不应标记 organizer_produced: true。")
            work = works_by_code.get(work_code) if isinstance(work_code, str) else None
            if work is None:
                add("unknown_work", f"{path}.work_code", f"work_code {work_code!r} 未在 works 中定义（或定义不合法）。")
            else:
                if work_code in used_work_codes:
                    add("duplicate_work_segment", f"{path}.work_code", f"work_code `{work_code}` 在节目中重复出现；一个节目只能出现一次。")
                else:
                    used_work_codes.add(work_code)
                if title is not None and work.get("title") is not None and title.strip() != work["title"]:
                    add("title_mismatch", f"{path}.title", "full/excerpt 段的 title 必须与 works 中对应 work 的 title 完全一致。")
                rank = work.get("rank")
                if isinstance(rank, int):
                    if rank <= last_submitted_rank:
                        add("work_order", f"{path}.work_code", "入选节目必须按最终名次升序出现（full 与 authorized excerpt 都按名次；串场可穿插其间）。")
                    last_submitted_rank = max(last_submitted_rank, rank)
                declared = work.get("declared_duration_seconds")
                if kind == "full":
                    full_count += 1
                    if sec is not None and isinstance(declared, int) and sec != Decimal(declared):
                        add("full_duration", f"{path}.duration_seconds", f"完整作品必须使用声明时长 {declared}s；不得静默裁剪（当前 {_seconds_text(sec)}s）。")
                    if source_in is not None and (not _is_int(source_in) or source_in != 0):
                        add("full_source_in", f"{path}.source_in_seconds", "full 段 source_in_seconds 若填写必须为 0。")
                    if source_out is not None and (not _is_int(source_out) or source_out != declared):
                        add("full_source_out", f"{path}.source_out_seconds", "full 段 source_out_seconds 若填写必须等于 declared_duration_seconds。")
                else:  # excerpt
                    excerpt_count += 1
                    permitted = work.get("excerpt_permission") is True
                    auth_len = work.get("excerpt_length_seconds")
                    if not permitted:
                        add("excerpt_not_permitted", f"{path}.kind", "该作品未明确授权节选（excerpt_permission: false），不得以节选替代完整作品；请改为完整作品或启用候补。")
                    elif isinstance(auth_len, int) and sec is not None and sec != Decimal(auth_len):
                        add("excerpt_duration", f"{path}.duration_seconds", f"授权节选的时长必须恰为 excerpt_length_seconds={auth_len}s（当前 {_seconds_text(sec)}s）。")
                    if not _is_int(source_in) or source_in < 0:
                        add("excerpt_source_in", f"{path}.source_in_seconds", "excerpt 段必须填写非负整数 source_in_seconds（源片内起点）。")
                    if not _is_int(source_out):
                        add("excerpt_source_out", f"{path}.source_out_seconds", "excerpt 段必须填写整数 source_out_seconds（源片内终点）。")
                    if _is_int(source_in) and _is_int(source_out):
                        if sec is not None and Decimal(source_out - source_in) != sec:
                            add("excerpt_source_span", f"{path}.source_out_seconds", "source_out_seconds - source_in_seconds 必须等于节选段时长。")
                        if isinstance(declared, int) and (source_in < 0 or source_out > declared or source_out <= source_in):
                            add("excerpt_source_range", f"{path}.source_out_seconds", f"节选源区间必须满足 0 <= source_in < source_out <= declared_duration_seconds（{declared}s）。")
        elif kind == "filler":
            filler_count += 1
            if work_code is not None:
                add("filler_work_code", f"{path}.work_code", "filler 是组织者原创补位，不应填写 work_code。")
            if organizer_produced is not True:
                add("filler_not_organizer", f"{path}.organizer_produced", "filler 必须明确标记 organizer_produced: true（串场/原创补位）。")
            if category not in FILLER_CATEGORIES:
                add("filler_category", f"{path}.category", f"filler 的 category 必须是 {sorted(FILLER_CATEGORIES)} 之一。")
            if source_in is not None or source_out is not None:
                add("filler_source", f"{path}.source", "filler 不应填写 source_in_seconds/source_out_seconds（它是原创补位，不是入选作品的节选）。")

        # Accumulate only numerically sound segments for the ledger.
        if sec is not None and frames_ok and (not hb_ok or hb is None or df is None):
            pass
        if sec is not None and frames_ok and df is not None:
            numeric_segments += 1
            total_seconds += sec
            total_frames += df
            if hb is not None:
                block_frames[hb] += df
                block_seconds[hb] += sec
            if kind == "filler":
                filler_seconds += sec
                filler_frames += df
            elif kind in ("full", "excerpt"):
                submitted_seconds += sec
                submitted_frames += df
        if len(errors) == seg_start_errors:
            valid_segments += 1
            normalized_segments.append(
                {
                    "id": sid,
                    "kind": kind,
                    "title": title.strip() if isinstance(title, str) else "",
                    "duration_seconds": sec if sec is not None else Decimal(0),
                    "duration_frames": df if isinstance(df, int) else 0,
                    "hour_block": hb if isinstance(hb, int) else 0,
                    "work_code": work_code if isinstance(work_code, str) else None,
                    "organizer_produced": organizer_produced is True,
                    "category": category if isinstance(category, str) else None,
                    "source_in_seconds": source_in if _is_int(source_in) else None,
                    "source_out_seconds": source_out if _is_int(source_out) else None,
                }
            )

    # Every selected work must appear exactly once.
    for code, work in works_by_code.items():
        if code not in used_work_codes:
            add("unused_work", "works", f"works 中的 `{code}`（rank {work.get('rank')}）没有对应节目段；不得只在名单里挂名。")

    # --- hour blocks and totals -------------------------------------------
    if segments_raw:
        for b in range(1, BLOCK_COUNT + 1):
            if not block_present[b]:
                add("empty_hour_block", f"hour_block[{b}]", f"第 {b} 个小时段没有任何节目/串场。")
            if block_frames[b] != HOUR_FRAMES or block_seconds[b] != Decimal(HOUR_SECONDS):
                add(
                    "hour_block_total",
                    f"hour_block[{b}]",
                    f"第 {b} 个小时段必须恰为 {HOUR_SECONDS}s / {HOUR_FRAMES} 帧；当前 {_seconds_text(block_seconds[b])}s / {block_frames[b]} 帧。",
                )
    if numeric_segments == len(segments_raw) and segments_raw:
        if total_seconds != Decimal(TARGET_SECONDS):
            add("total_seconds", "segments", f"时间线总秒数必须为 {TARGET_SECONDS}s（目标 4:00:00）；当前 {_seconds_text(total_seconds)}s。")
        if total_frames != TARGET_FRAMES:
            add("total_frames", "segments", f"时间线总帧数必须为 {TARGET_FRAMES} 帧（30fps × 14,400s）；当前 {total_frames} 帧。")
        if submitted_seconds < Decimal(MIN_SUBMITTED_SECONDS):
            add(
                "too_little_submitted_runtime",
                "segments",
                f"入选节目总时长 {_seconds_text(submitted_seconds)}s 低于 4 小时完整版要求的 {MIN_SUBMITTED_SECONDS}s（3 小时）；应公告缩短版/改期，而不是增加串场硬凑。",
            )
        if filler_seconds > Decimal(MAX_FILLER_SECONDS):
            add(
                "filler_cap_exceeded",
                "segments",
                f"组织者串场/原创补位合计 {_seconds_text(filler_seconds)}s，超过上限 {MAX_FILLER_SECONDS}s（60 分钟 / 25%）；其余时间必须由入选节目构成。",
            )
        if submitted_frames + filler_frames != total_frames:
            add("ledger_partition", "segments", "入选节目帧数 + 串场帧数 必须等于时间线总帧数（存在未知 kind 的段）。")
    if works_count > MAX_PROGRAMS or works_count < MIN_PROGRAMS:
        pass  # already reported above

    # Extra useful consistency check: if all numeric, submitted segment count should
    # equal works count (each work once), which is implied by used_work_codes + unused_work.
    if numeric_segments == len(segments_raw) and segments_raw:
        for b in range(1, BLOCK_COUNT + 1):
            if block_frames[b] != HOUR_FRAMES:
                # Already reported; keep loop single-source.
                pass

    summary = {
        "playbill_id": playbill.get("playbill_id"),
        "screening_start": SCREENING_START_LOCAL,
        "programs": works_count,
        "full_works": full_count,
        "excerpt_works": excerpt_count,
        "filler_segments": filler_count,
        "segments": len(segments_raw),
        "total_seconds": _seconds_text(total_seconds),
        "total_frames": total_frames,
        "submitted_seconds": _seconds_text(submitted_seconds),
        "submitted_frames": submitted_frames,
        "filler_seconds": _seconds_text(filler_seconds),
        "filler_frames": filler_frames,
        "fillers": [FILLER_CATEGORIES.get(k, k) for k in FILLER_CATEGORIES],
        "hour_blocks": [
            {"hour_block": b, "seconds": _seconds_text(block_seconds[b]), "frames": block_frames[b]}
            for b in range(1, BLOCK_COUNT + 1)
        ],
    }
    return {"ok": len(errors) == 0, "errors": errors, "summary": summary}


def _validate_screening_start(value: Any, add: Any) -> None:
    if not isinstance(value, str):
        add("screening_start", "screening_start", "screening_start 必须是带时区的 ISO-8601 时间字符串，例如 2027-02-05T20:00:00+08:00。")
        return
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        add("screening_start", "screening_start", "screening_start 不是合法的 ISO-8601 时间。")
        return
    if dt.tzinfo is None:
        add("screening_start", "screening_start", "screening_start 必须带时区（Asia/Shanghai 写作 +08:00），不能是本地裸时间。")
        return
    if dt.astimezone(timezone.utc) != SCREENING_START_UTC:
        add(
            "screening_start",
            "screening_start",
            "screening_start 必须表示 2027-02-05 20:00:00 Asia/Shanghai（2027-02-05T12:00:00Z）；如改期，须先按规则公告并更新播放单版本。",
        )


def build_edl(playbill: dict[str, Any]) -> list[dict[str, Any]]:
    """Derive timeline EDL rows from an already-validated playbill.

    Timeline frames are half-open intervals [start_frame, end_frame). For full
    works, source_in=0, source_out=declared. For excerpts, source range is the
    authorised source window in seconds. This function does not verify; run
    ``audit_playbill`` first.
    """
    works = {w["work_code"]: w for w in playbill["works"]}
    rows: list[dict[str, Any]] = []
    cursor = 0
    for seg in playbill["segments"]:
        frames = int(seg["duration_frames"])
        sec = _decimal(seg.get("duration_seconds")) or Decimal(0)
        kind = seg["kind"]
        if kind in ("full", "excerpt"):
            work = works[seg["work_code"]]
            src_in = 0 if kind == "full" else int(seg["source_in_seconds"])
            src_out = int(work["declared_duration_seconds"]) if kind == "full" else int(seg["source_out_seconds"])
        else:
            src_in = None
            src_out = None
        rows.append(
            {
                "timeline_start_frame": cursor,
                "timeline_end_frame": cursor + frames,
                "duration_frames": frames,
                "duration_seconds": _seconds_text(sec),
                "hour_block": seg["hour_block"],
                "kind": kind,
                "category": FILLER_CATEGORIES.get(seg["category"], "") if kind == "filler" else "",
                "work_code": seg.get("work_code") or "",
                "title": seg["title"],
                "source_in_seconds": "" if src_in is None else src_in,
                "source_out_seconds": "" if src_out is None else src_out,
            }
        )
        cursor += frames
    return rows


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="审计 2027 AI 村晚 4 小时节目单 JSON 账本（离线；不检查媒体文件）。")
    parser.add_argument("playbill", help="节目单 JSON 文件路径")
    parser.add_argument("--edl", action="store_true", help="审计通过后输出派生 EDL CSV（stdout）")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON 审计结果（默认）")
    args = parser.parse_args(argv)
    try:
        raw = Path(args.playbill).read_text(encoding="utf-8")
        playbill = json.loads(raw, parse_float=Decimal)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "errors": [{"code": "file_error", "path": args.playbill, "message": f"无法读取或解析节目单 JSON（{type(exc).__name__}）。"}]}, ensure_ascii=False, indent=2))
        return 2
    result = audit_playbill(playbill)
    if args.edl:
        if not result["ok"]:
            print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
            return 1
        buf = io.StringIO()
        rows = build_edl(playbill)
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        sys.stdout.write(buf.getvalue())
        return 0
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(_main())
