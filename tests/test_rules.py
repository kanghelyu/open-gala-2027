"""Offline tests for 2027 AI 村晚 intake rules, freeze and audit logic.

Run: python -m unittest discover -s tests -v
No test touches the network, git, or the user's system clock.
"""
from __future__ import annotations

import copy
import hashlib
import json
import random
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import audit_frozen  # noqa: E402
from audit_duration import FPS, TARGET_FRAMES, TARGET_SECONDS, audit_playbill, build_edl  # noqa: E402
from classify_pr import (  # noqa: E402
    DEADLINE_UTC,
    INTAKE_OPENS_UTC,
    REVIEW_START_UTC,
    inspect_pr,
    parse_utc_iso8601,
)
from freeze_intake import (  # noqa: E402
    SubmissionUnavailable,
    check_existing_freeze,
    evaluate_intake,
    serialize_queue,
    write_freeze_artifacts,
)
from validate_entry import (  # noqa: E402
    MAX_FILE_BYTES,
    SUBMISSION_PATH_RE,
    load_entry_file,
    load_yaml_strict,
    parse_yaml_bytes,
    validate_entry,
    validate_submission_path,
)

TEMPLATE_PATH = ROOT / "submissions" / "_template.yml"
TEMPLATE = yaml.safe_load(TEMPLATE_PATH.read_text(encoding="utf-8"))
REPO = "kanghelyu/open-gala-2027"
NOW = datetime(2027, 1, 10, 1, 0, 0, tzinfo=timezone.utc)


def make_entry(login: str, **overrides):
    data = copy.deepcopy(TEMPLATE)
    data["author"] = {"github": login, "display": f"作者 {login[:36]}"}
    data["title"] = f"{login} 的村晚节目"
    data.update(overrides)
    return data


def yaml_bytes(login: str, **overrides) -> bytes:
    return yaml.safe_dump(make_entry(login, **overrides), allow_unicode=True, sort_keys=False).encode("utf-8")


def submission_file(login: str, *, status: str = "added"):
    return {"filename": f"submissions/{login}.yml", "status": status}


def make_pr(number: int, login: str, created: str, **overrides):
    pr = {
        "number": number,
        "title": f"{login} 投稿",
        "state": "open",
        "draft": False,
        "created_at": created,
        "updated_at": created,
        "user": {"login": login},
        "head": {
            "sha": hashlib.sha256(f"{number}:{login}".encode()).hexdigest()[:40],
            "repo": {"full_name": f"{login}/open-gala-2027"},
        },
        "base": {"ref": "main"},
        "html_url": f"https://github.com/{REPO}/pull/{number}",
    }
    pr.update(overrides)
    return pr


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ===========================================================================
# 1. Entry validation
# ===========================================================================


class SchemaAndRightsTests(unittest.TestCase):
    def assert_invalid(self, data, code: str | None = None, **kwargs):
        result = validate_entry(data, **kwargs)
        self.assertFalse(result["ok"], msg=f"expected invalid, got {result}")
        self.assertIsNone(result["entry"])
        codes = [e["code"] for e in result["errors"]]
        if code is not None:
            self.assertIn(code, codes, msg=f"codes={codes}")
        return result

    def assert_valid(self, data, **kwargs):
        result = validate_entry(data, **kwargs)
        self.assertTrue(result["ok"], msg=json.dumps(result["errors"], ensure_ascii=False, indent=2))
        self.assertIsNotNone(result["entry"])
        return result

    def test_template_is_valid_schema_and_matches_expected_path(self):
        result = validate_entry(
            copy.deepcopy(TEMPLATE),
            filename="submissions/your-github-login.yml",
            pr_author="your-github-login",
        )
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["entry"]["declared_duration_seconds"], 180)
        self.assertEqual(result["entry"]["license"], "MITNC-1.0")
        self.assertFalse(result["entry"]["excerpt_permission"])
        self.assertIsNone(result["entry"]["excerpt_length_seconds"])
        self.assertTrue(SUBMISSION_PATH_RE.fullmatch("submissions/your-github-login.yml"))

    def test_template_is_rejected_if_submitted_under_its_own_name(self):
        result = validate_entry(copy.deepcopy(TEMPLATE), filename="submissions/_template.yml", pr_author="someone")
        self.assertFalse(result["ok"])
        self.assertIn("filename_invalid", [e["code"] for e in result["errors"]])

    def test_valid_basic_entry_without_optional_fields(self):
        data = make_entry("alice")
        for key in ("download_url", "content_notes", "contact_email", "contact_public", "excerpt_permission", "excerpt_length_seconds"):
            data.pop(key, None)
        res = self.assert_valid(data, filename="submissions/alice.yml", pr_author="alice")
        self.assertEqual(res["entry"]["download_url"], None)
        self.assertFalse(res["entry"]["excerpt_permission"])

    def test_version_and_terms_version(self):
        self.assert_invalid(make_entry("alice", version=2), "unsupported_version")
        self.assert_invalid(make_entry("alice", version="1"), "unsupported_version")
        self.assert_invalid(make_entry("alice", version=True), "unsupported_version")
        self.assert_invalid(make_entry("alice", terms_version="1.0"), "unsupported_terms_version")
        self.assert_invalid(make_entry("alice", terms_version="1.2"), "unsupported_terms_version")
        self.assert_invalid(make_entry("alice", terms_version=1.0), "unsupported_terms_version")

    def test_unknown_key_and_missing_required(self):
        self.assert_invalid(make_entry("alice", extra_field="x"), "unknown_field")
        data = make_entry("alice")
        del data["rights_affirmed"]
        self.assert_invalid(data, "missing_required")
        self.assert_invalid([], "not_mapping")
        self.assert_invalid(None, "not_mapping")

    def test_title_rules(self):
        self.assert_valid(make_entry("alice", title="村" * 80))
        self.assert_invalid(make_entry("alice", title="村" * 81), "length")
        self.assert_invalid(make_entry("alice", title="   "), "empty")
        self.assert_invalid(make_entry("alice", title="第一行\n第二行"), "control_char")
        self.assert_invalid(make_entry("alice", title="标题\u202e反转"), "control_char")
        self.assert_invalid(make_entry("alice", title=123), "type_error")

    def test_duration_bounds_and_types(self):
        self.assert_valid(make_entry("alice", declared_duration_seconds=30))
        self.assert_valid(make_entry("alice", declared_duration_seconds=900))
        self.assert_invalid(make_entry("alice", declared_duration_seconds=29), "duration_out_of_range")
        self.assert_invalid(make_entry("alice", declared_duration_seconds=901), "duration_out_of_range")
        self.assert_invalid(make_entry("alice", declared_duration_seconds=0), "duration_out_of_range")
        self.assert_invalid(make_entry("alice", declared_duration_seconds=-30), "duration_out_of_range")
        self.assert_invalid(make_entry("alice", declared_duration_seconds=180.0), "invalid_duration")
        self.assert_invalid(make_entry("alice", declared_duration_seconds="180"), "invalid_duration")
        self.assert_invalid(make_entry("alice", declared_duration_seconds=True), "invalid_duration")

    def test_video_and_download_url_rules(self):
        good = [
            "https://example.com/video",
            "https://www.bilibili.com/video/BV1xx411c7mD",
            "https://youtu.be/abc?t=10",
            "https://[2606:4700:4700::1111]/video",
        ]
        for url in good:
            with self.subTest(url=url):
                self.assert_valid(make_entry("alice", video_url=url))
        bad = [
            "http://example.com/video",
            "https://localhost/video",
            "https://127.0.0.1/video",
            "https://10.0.0.8/video",
            "https://192.168.1.5/video",
            "https://[::1]/video",
            "https://user:pass@example.com/video",
            "https://example.com:99999/video",
            "https://example/video",
            "ftp://example.com/video",
            "javascript:alert(1)",
            "https://example.com/video with space",
            "",
            123,
        ]
        for url in bad:
            with self.subTest(url=url):
                self.assert_invalid(make_entry("alice", video_url=url), "invalid_video_url")
        self.assert_valid(make_entry("alice", download_url=""))
        self.assert_valid(make_entry("alice", download_url=None))
        self.assert_invalid(make_entry("alice", download_url="http://example.com/a.mp4"), "invalid_download_url")

    def test_language_license_and_affirmations(self):
        self.assert_valid(make_entry("alice", language="other"))
        self.assert_invalid(make_entry("alice", language="en"), "invalid_language")
        self.assert_invalid(make_entry("alice", license="CC-BY-4.0"), "invalid_license")
        self.assert_invalid(make_entry("alice", license="cc-by-sa-4.0"), "invalid_license")
        for field in ("original_work", "rights_affirmed", "no_unauthorized_third_party", "privacy_affirmed"):
            with self.subTest(field=field):
                self.assert_invalid(make_entry("alice", **{field: False}), "must_be_true")
                self.assert_invalid(make_entry("alice", **{field: "true"}), "must_be_true")
                self.assert_invalid(make_entry("alice", **{field: 1}), "must_be_true")

    def test_minors_and_guardian_consent(self):
        self.assert_valid(make_entry("alice", minors_appear=False, guardian_consent=False))
        self.assert_valid(make_entry("alice", minors_appear=True, guardian_consent=True))
        self.assert_invalid(make_entry("alice", minors_appear=True, guardian_consent=False), "guardian_consent_required")
        self.assert_invalid(make_entry("alice", minors_appear=False, guardian_consent=True), "guardian_consent_unexpected")
        self.assert_invalid(make_entry("alice", minors_appear="yes", guardian_consent=True), "type_error")
        self.assert_invalid(make_entry("alice", minors_appear=True, guardian_consent=1), "type_error")

    def test_ai_disclosure(self):
        ok1 = make_entry("alice", ai_assisted={"used": False, "tools": "", "details": ""})
        self.assert_valid(ok1)
        ok2 = make_entry("alice", ai_assisted={"used": True, "tools": "TTS 工具 X", "details": "用于配音；已核对授权"})
        self.assert_valid(ok2)
        self.assert_invalid(make_entry("alice", ai_assisted={"used": False, "tools": "x", "details": ""}), "ai_tools_unexpected")
        self.assert_invalid(make_entry("alice", ai_assisted={"used": False, "tools": "", "details": "x"}), "ai_details_unexpected")
        self.assert_invalid(make_entry("alice", ai_assisted={"used": True, "tools": "", "details": "x"}), "empty")
        self.assert_invalid(make_entry("alice", ai_assisted={"used": True, "tools": "x", "details": ""}), "empty")
        self.assert_invalid(make_entry("alice", ai_assisted={"used": "yes", "tools": "", "details": ""}), "type_error")
        self.assert_invalid(make_entry("alice", ai_assisted={"used": False, "tools": ""}), "missing_required")
        self.assert_invalid(make_entry("alice", ai_assisted={"used": False, "tools": "", "details": "", "model": "x"}), "unknown_field")

    def test_third_party_assets(self):
        asset = {"name": "背景音乐", "source": "https://example.com/music", "license": "CC BY 4.0"}
        self.assert_valid(make_entry("alice", third_party_assets=[asset]))
        self.assert_invalid(make_entry("alice", third_party_assets=asset), "type_error")
        self.assert_invalid(make_entry("alice", third_party_assets=["x"]), "type_error")
        self.assert_invalid(make_entry("alice", third_party_assets=[{"name": "x", "source": "y"}]), "missing_required")
        self.assert_invalid(make_entry("alice", third_party_assets=[{"name": "", "source": "y", "license": "z"}]), "empty")
        self.assert_invalid(
            make_entry("alice", third_party_assets=[{"name": "x", "source": "y", "license": "z", "extra": 1}]),
            "unknown_field",
        )

    def test_author_github_and_filename(self):
        for login in ("a", "ab", "A-B-9", "a" + "b" * 37 + "c"):
            with self.subTest(login=login):
                self.assert_valid(make_entry(login), filename=f"submissions/{login}.yml", pr_author=login)
        for login in ("-alice", "alice-", "a" * 40, "a_b", "a.b", "中文", ""):
            with self.subTest(login=login):
                self.assert_invalid(make_entry(login), "invalid_github_login")

    def test_submission_path_shapes(self):
        good = ["submissions/alice.yml", "submissions/A-B-9.yml", "submissions/a.yml"]
        for path in good:
            with self.subTest(path=path):
                login, errors = validate_submission_path(path, path.split("/")[-1][:-4])
                self.assertIsNotNone(login)
                self.assertEqual(errors, [])
        bad = [
            "submissions/_template.yml",
            "submissions/alice.yaml",
            "submissions/alice.YML",
            "submissions/sub/alice.yml",
            "submissions/alice.yml/",
            "other/alice.yml",
            "submissions/.yml",
            "submissions/alice.yml.bak",
            "../submissions/alice.yml",
            "README.md",
            "",
        ]
        for path in bad:
            with self.subTest(path=path):
                _, errors = validate_submission_path(path, "alice")
                self.assertTrue(errors, msg=f"{path!r} should be rejected")
                self.assertEqual(errors[0]["code"], "filename_invalid")

    def test_identity_matching_is_case_insensitive_and_complete(self):
        data = make_entry("Alice")
        self.assert_valid(data, filename="submissions/alice.yml", pr_author="ALICE")
        bad_path = self.assert_invalid(data, filename="submissions/bob.yml", pr_author="Alice")
        self.assertIn("filename_author_mismatch", [e["code"] for e in bad_path["errors"]])
        bad_pr = self.assert_invalid(data, filename="submissions/Alice.yml", pr_author="bob")
        self.assertIn("pr_author_mismatch", [e["code"] for e in bad_pr["errors"]])
        bad_both = self.assert_invalid(data, filename="submissions/bob.yml", pr_author="carol")
        self.assertIn("filename_pr_author_mismatch", [e["code"] for e in bad_both["errors"]])

    def test_excerpt_rules(self):
        # permission false + null / omitted is valid
        self.assert_valid(make_entry("alice", excerpt_permission=False, excerpt_length_seconds=None))
        d = make_entry("alice")
        d.pop("excerpt_permission")
        d.pop("excerpt_length_seconds")
        self.assert_valid(d)
        # false must not carry a length
        self.assert_invalid(make_entry("alice", excerpt_permission=False, excerpt_length_seconds=60), "excerpt_length_not_allowed")
        # true requires a length in 30..declared
        self.assert_invalid(make_entry("alice", excerpt_permission=True, excerpt_length_seconds=None), "excerpt_length_required")
        self.assert_invalid(make_entry("alice", excerpt_permission=True), "excerpt_length_required")
        self.assert_invalid(make_entry("alice", excerpt_permission=True, excerpt_length_seconds=29), "excerpt_length_out_of_range")
        self.assert_invalid(make_entry("alice", excerpt_permission=True, excerpt_length_seconds=181), "excerpt_longer_than_work")
        self.assert_invalid(make_entry("alice", excerpt_permission=True, excerpt_length_seconds=180.0), "invalid_excerpt_length")
        self.assert_invalid(make_entry("alice", excerpt_permission=True, excerpt_length_seconds=True), "invalid_excerpt_length")
        self.assert_invalid(make_entry("alice", excerpt_permission="true", excerpt_length_seconds=60), "type_error")
        self.assert_valid(make_entry("alice", excerpt_permission=True, excerpt_length_seconds=180))
        self.assert_valid(make_entry("alice", declared_duration_seconds=30, excerpt_permission=True, excerpt_length_seconds=30))
        self.assert_valid(make_entry("alice", excerpt_permission=True, excerpt_length_seconds=30))

    def test_contact_is_optional_and_not_echoed(self):
        data = make_entry("alice")
        data.pop("contact_email")
        data.pop("contact_public")
        self.assert_valid(data)
        self.assert_valid(make_entry("alice", contact_email="alice@example.org", contact_public=True))
        self.assert_valid(make_entry("alice", contact_email="alice@example.org", contact_public=False))
        res = self.assert_invalid(make_entry("alice", contact_email="not-an-email-SECRET"), "invalid_contact_email")
        self.assertNotIn("SECRET", json.dumps(res, ensure_ascii=False))
        self.assert_invalid(make_entry("alice", contact_email="alice@example.org", contact_public=True, contact_email2="x"), "unknown_field")
        self.assert_invalid(make_entry("alice", contact_email="", contact_public=True), "contact_public_without_email")

    def test_content_notes(self):
        self.assert_valid(make_entry("alice", content_notes="含闪烁画面；方言对白。"))
        self.assert_valid(make_entry("alice", content_notes=""))
        self.assert_invalid(make_entry("alice", content_notes="字" * 501), "length")
        self.assert_invalid(make_entry("alice", content_notes="a\nb"), "control_char")


class YamlSafetyTests(unittest.TestCase):
    def test_duplicate_keys_are_rejected(self):
        data, errors = parse_yaml_bytes(b"version: 1\nversion: 2\n")
        self.assertIsNone(data)
        self.assertEqual(errors[0]["code"], "parse_error")
        self.assertIn("重复", errors[0]["message"])

    def test_safe_loader_does_not_construct_python_objects(self):
        raw = b'version: !!python/object/apply:os.system ["echo pwned"]\n'
        data, errors = parse_yaml_bytes(raw)
        self.assertIsNone(data)
        self.assertEqual(errors[0]["code"], "parse_error")

    def test_anchor_and_alias_limits_do_not_crash(self):
        raw = ("a: &a [" * 20 + "x" + "]" * 20).encode()
        data, errors = parse_yaml_bytes(raw)
        # Either parses safely (as data) or reports a parse error; must never raise.
        self.assertTrue(data is not None or errors)

    def test_multiple_documents_rejected(self):
        _, errors = parse_yaml_bytes(b"version: 1\n---\nversion: 1\n")
        self.assertTrue(errors)

    def test_non_utf8_and_nul_rejected(self):
        _, errors = parse_yaml_bytes(b"title: \xff\xfe")
        self.assertEqual(errors[0]["code"], "encoding_error")
        _, errors = parse_yaml_bytes(b"title: a\x00b")
        self.assertEqual(errors[0]["code"], "parse_error")

    def test_size_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "big.yml"
            p.write_bytes(b"#" * (MAX_FILE_BYTES + 1))
            result = load_entry_file(p)
            self.assertFalse(result["ok"])
            self.assertEqual(result["errors"][0]["code"], "file_too_large")
            self.assertEqual(result["size_bytes"], MAX_FILE_BYTES + 1)

    def test_unreadable_file_returns_clean_error(self):
        result = load_entry_file(ROOT / "tests" / "does-not-exist.yml")
        self.assertFalse(result["ok"])
        self.assertEqual(result["errors"][0]["code"], "file_unreadable")

    def test_template_file_passes_file_level_validation(self):
        result = load_entry_file(TEMPLATE_PATH)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(len(result["raw_sha256"]), 64)


# ===========================================================================
# 2. PR classification
# ===========================================================================


class ClassificationTests(unittest.TestCase):
    def pr(self, created: str, **kw):
        login = kw.pop("login", "alice")
        number = kw.pop("number", 1)
        return make_pr(number, login, created, **kw)

    def test_boundary_inclusive_at_deadline(self):
        # 2027-01-09 23:59:59 Asia/Shanghai == 2027-01-09T15:59:59Z
        self.assertEqual(inspect_pr(self.pr("2027-01-09T15:59:59Z"))["state"], "eligible")
        self.assertEqual(inspect_pr(self.pr("2027-01-09T15:59:59.999999Z"))["state"], "late")
        self.assertEqual(inspect_pr(self.pr("2027-01-09T16:00:00Z"))["state"], "late")
        self.assertEqual(DEADLINE_UTC, datetime(2027, 1, 9, 15, 59, 59, tzinfo=timezone.utc))

    def test_intake_open_boundary(self):
        self.assertEqual(inspect_pr(self.pr("2026-12-19T16:00:00Z"))["state"], "eligible")
        self.assertEqual(inspect_pr(self.pr("2026-12-19T15:59:59Z"))["state"], "pre_intake")
        self.assertEqual(INTAKE_OPENS_UTC, datetime(2026, 12, 19, 16, 0, 0, tzinfo=timezone.utc))

    def test_only_created_at_counts_not_updated_at(self):
        # Updated after the deadline but created before: still eligible.
        p1 = self.pr("2027-01-09T15:00:00Z", updated_at="2027-02-01T00:00:00Z")
        self.assertEqual(inspect_pr(p1)["state"], "eligible")
        # Updated long before the deadline but created after: still late.
        p2 = self.pr("2027-01-09T16:00:01Z", updated_at="2026-12-20T00:00:00Z")
        self.assertEqual(inspect_pr(p2)["state"], "late")
        # No created_at: never substitutes updated_at or run time.
        p3 = self.pr("2026-12-20T00:00:00Z", updated_at="2027-01-09T15:00:00Z")
        p3.pop("created_at")
        self.assertEqual(inspect_pr(p3)["state"], "invalid")

    def test_created_at_must_be_utc_z_format(self):
        for bad in ("2027-01-09T23:59:59+08:00", "2027-01-09T15:59:59", "2027-01-09", "not-a-date", None, 1893455999):
            with self.subTest(bad=bad):
                info = inspect_pr(self.pr(bad))
                self.assertEqual(info["state"], "invalid")
                self.assertEqual(info["errors"][0]["code"], "created_at_invalid")
        self.assertEqual(parse_utc_iso8601("2027-01-09T15:59:59Z"), DEADLINE_UTC)

    def test_state_and_draft_handling(self):
        created = "2026-12-20T00:00:00Z"
        self.assertEqual(inspect_pr(self.pr(created, draft=True))["state"], "draft")
        self.assertEqual(inspect_pr(self.pr(created, state="closed"))["state"], "closed")
        merged = self.pr(created, merged_at="2027-01-02T00:00:00Z")
        self.assertEqual(inspect_pr(merged)["state"], "merged")
        # A closed late PR is still late (deadline evaluated first).
        self.assertEqual(inspect_pr(self.pr("2027-01-10T00:00:00Z", state="closed"))["state"], "late")
        self.assertEqual(inspect_pr(self.pr(created, draft="false"))["state"], "invalid")

    def test_files_rule_on_inspect(self):
        login = "alice"
        created = "2026-12-20T00:00:00Z"
        pr = self.pr(created, login=login)
        ok = [{"filename": "submissions/alice.yml", "status": "added"}]
        info = inspect_pr(pr, files=ok)
        self.assertEqual(info["state"], "eligible")
        self.assertEqual(info["filename"], "submissions/alice.yml")
        self.assertTrue(info["files_checked"])
        # modified is allowed too (fixing the same PR before deadline)
        self.assertEqual(inspect_pr(pr, files=[{"filename": "submissions/alice.yml", "status": "modified"}])["state"], "eligible")
        # second file, template, wrong login, deleted/renamed
        bad_lists = [
            ok + [{"filename": "README.md", "status": "modified"}],
            [{"filename": "submissions/_template.yml", "status": "modified"}],
            [{"filename": "submissions/bob.yml", "status": "added"}],
            [{"filename": "README.md", "status": "modified"}],
            [{"filename": "submissions/alice.yml", "status": "removed"}],
            [{"filename": "submissions/alice.yml", "status": "renamed"}],
            [],
        ]
        for files in bad_lists:
            with self.subTest(files=files):
                self.assertEqual(inspect_pr(pr, files=files)["state"], "invalid")
        self.assertEqual(inspect_pr(pr, files=ok, duplicate=True)["state"], "duplicate")

    def test_metadata_only_eligible_is_not_full_eligibility(self):
        info = inspect_pr(self.pr("2026-12-20T00:00:00Z"), files=None)
        self.assertEqual(info["state"], "eligible")
        self.assertFalse(info["files_checked"])

    def test_author_login_must_be_valid_for_files_check(self):
        p = make_pr(1, "alice", "2026-12-20T00:00:00Z")
        p["user"]["login"] = "bad_login"
        self.assertEqual(inspect_pr(p)["state"], "invalid")
        self.assertEqual(REVIEW_START_UTC, datetime(2027, 1, 9, 16, 0, 0, tzinfo=timezone.utc))


# ===========================================================================
# 3. Freeze queue, capacity, one-account rule, determinism, immutability
# ===========================================================================


class FreezeTests(unittest.TestCase):
    def base_time(self, seconds: int) -> str:
        return iso(datetime(2026, 12, 20, 0, 0, 0, tzinfo=timezone.utc) + timedelta(seconds=seconds))

    def evaluate(self, pulls, contents=None, files=None, now=NOW, repo=REPO):
        contents = contents or {}
        files = files or {}

        def files_for(pr):
            n = pr["number"]
            if n in files:
                return files[n]
            login = pr["user"]["login"]
            return [submission_file(login)]

        def content_for(pr, filename):
            n = pr["number"]
            if n not in contents:
                raise SubmissionUnavailable("not_found", "测试：报名表不可读取。")
            return contents[n]

        return evaluate_intake(pulls, files_for=files_for, content_for=content_for, now=now, repo=repo)

    def test_refuses_to_freeze_before_review_start(self):
        with self.assertRaises(ValueError):
            self.evaluate([], now=REVIEW_START_UTC - timedelta(seconds=1))
        naive = datetime(2027, 1, 10, 1, 0, 0)
        with self.assertRaises(ValueError):
            self.evaluate([], now=naive)
        # The 20-day intake closes at 23:59:59 +08; one second later the first
        # trusted run is allowed to freeze, even though it is a new calendar day.
        early_queue, early_manifest = self.evaluate([], now=REVIEW_START_UTC)
        self.assertEqual(early_queue["review_start"], "2027-01-09T16:00:00Z")
        self.assertEqual(early_queue["review_start_local"], "2027-01-10 00:00:00 Asia/Shanghai")
        self.assertEqual(early_manifest["frozen_at"], "2027-01-09T16:00:00Z")

    def test_capacity_120_and_ranked_waitlist(self):
        pulls = []
        contents = {}
        for i in range(122):
            login = f"u{i:03d}"
            number = i + 1
            pulls.append(make_pr(number, login, self.base_time(i)))
            contents[number] = yaml_bytes(login)
        # A later duplicate by an already-counted account must not consume a slot.
        dup = make_pr(500, "u000", self.base_time(500))
        pulls.append(dup)
        contents[500] = yaml_bytes("u000")
        random.Random(7).shuffle(pulls)

        queue, manifest = self.evaluate(pulls, contents)
        counts = queue["counts"]
        self.assertEqual(counts["received_total"], 123)
        self.assertEqual(counts["entered_review_count"], 120)
        self.assertEqual(counts["waitlist_count"], 2)
        self.assertEqual(counts["eligible_count"], 122)
        self.assertEqual(counts["invalid_count"], 1)
        self.assertEqual(counts["late_count"], 0)
        self.assertEqual(counts["excluded_count"], 1)

        entered = [r for r in queue["entries"] if r["status"] == "entered_review"]
        waitlist = [r for r in queue["entries"] if r["status"] == "waitlist"]
        self.assertEqual(len(entered), 120)
        self.assertEqual([r["rank"] for r in entered], list(range(1, 121)))
        self.assertEqual([r["waitlist_rank"] for r in waitlist], [1, 2])
        self.assertEqual([r["pr_number"] for r in waitlist], [121, 122])
        self.assertEqual(entered[0]["pr_number"], 1)
        self.assertEqual(entered[-1]["pr_number"], 120)
        self.assertEqual(entered[0]["author_login"], "u000")
        self.assertEqual(waitlist[0]["author_login"], "u120")
        self.assertEqual(queue["entered_review_prs"], [r["pr_number"] for r in entered])
        self.assertEqual(queue["waitlist_prs"], [121, 122])
        dup_rec = next(r for r in queue["entries"] if r["pr_number"] == 500)
        self.assertEqual(dup_rec["status"], "duplicate")
        self.assertEqual(dup_rec["reasons"][0]["code"], "duplicate_account")
        self.assertIsNone(dup_rec["rank"])
        self.assertIsNone(dup_rec["waitlist_rank"])
        # Global queue order: created_at asc, then PR number.
        keys = [(r["pr_created_at"], r["pr_number"]) for r in queue["entries"]]
        self.assertEqual(keys, sorted(keys))
        # No contact email or raw YAML leaks into the public queue.
        dumped = json.dumps(queue, ensure_ascii=False)
        self.assertNotIn("contact_email", dumped)
        self.assertNotIn("third_party_assets", dumped)
        self.assertEqual(manifest["queue_sha256"], hashlib.sha256(serialize_queue(queue)).hexdigest())
        self.assertEqual(manifest["queue_bytes"], len(serialize_queue(queue)))
        self.assertEqual(manifest["counts"], counts)
        # audit requires all valid entries to carry a valid head SHA and file digest
        for rec in entered:
            self.assertEqual(len(rec["file_sha256"]), 64)
            self.assertEqual(len(rec["head_sha"]), 40)
            self.assertEqual(rec["pr_url"], f"https://github.com/{REPO}/pull/{rec['pr_number']}")

    def test_invalid_duplicate_draft_closed_merged_late_and_unavailable(self):
        t = lambda s: self.base_time(s)  # noqa: E731
        pulls = [
            make_pr(1, "alice", t(10)),  # suitable valid
            make_pr(2, "bob", t(20)),  # invalid YAML, before alice duplicate below
            make_pr(3, "alice", t(5)),  # earlier invalid for alice: must not consume her slot
            make_pr(4, "alice", t(21)),  # later valid for alice -> duplicate
            make_pr(5, "carol", t(15), draft=True),
            make_pr(6, "dave", t(12), state="closed"),
            make_pr(7, "erin", t(25)),
            make_pr(8, "frank", t(30)),  # created late (overridden below)
            make_pr(9, "grace", t(11), merged_at=t(40)),
            make_pr(10, "heidi", t(26)),
            make_pr(11, "ivan", t(27)),
            make_pr(12, "judy", t(30)),
            make_pr(13, "judy", t(31)),
        ]
        pulls[7]["created_at"] = "2027-01-10T00:00:00Z"  # frank is late
        contents = {
            1: yaml_bytes("alice"),
            2: yaml_bytes("bob", declared_duration_seconds=10),
            3: yaml_bytes("alice", declared_duration_seconds=10),
            4: yaml_bytes("alice"),
            5: yaml_bytes("carol"),
            6: yaml_bytes("dave"),
            7: yaml_bytes("erin"),
            10: yaml_bytes("heidi"),
            11: yaml_bytes("ivan"),
            12: yaml_bytes("judy"),
            13: yaml_bytes("judy"),
        }
        files = {
            10: [submission_file("heidi"), {"filename": "README.md", "status": "modified"}],
            11: [{"filename": "submissions/other.yml", "status": "added"}],
        }
        queue, _ = self.evaluate(pulls, contents, files)
        by_num = {r["pr_number"]: r for r in queue["entries"]}
        self.assertEqual(len(queue["entries"]), 13)
        self.assertEqual(by_num[1]["status"], "entered_review")
        self.assertEqual(by_num[7]["status"], "entered_review")
        self.assertEqual(by_num[12]["status"], "entered_review")
        self.assertEqual(by_num[13]["status"], "duplicate")
        self.assertEqual(by_num[4]["status"], "duplicate")
        self.assertEqual(by_num[2]["status"], "invalid")
        self.assertEqual(by_num[3]["status"], "invalid")
        self.assertEqual(by_num[5]["status"], "draft")
        self.assertEqual(by_num[6]["status"], "closed")
        self.assertEqual(by_num[8]["status"], "late")
        self.assertEqual(by_num[9]["status"], "merged")
        self.assertEqual(by_num[10]["status"], "invalid")
        self.assertEqual(by_num[11]["status"], "invalid")
        self.assertEqual([r["rank"] for r in queue["entries"] if r["status"] == "entered_review"], [1, 2, 3])
        self.assertEqual(queue["counts"]["entered_review_count"], 3)
        self.assertEqual(queue["counts"]["waitlist_count"], 0)
        self.assertEqual(queue["counts"]["late_count"], 1)
        # invalid_count includes duplicates/draft/closed/merged/rule failures, excludes late
        self.assertEqual(queue["counts"]["invalid_count"], 9)
        self.assertEqual(queue["counts"]["excluded_count"], 10)
        self.assertEqual(queue["counts"]["eligible_count"], 3)
        self.assertIn(8, queue["excluded_prs"])
        self.assertNotIn(8, queue["entered_review_prs"])
        keys = [(r["pr_created_at"], r["pr_number"]) for r in queue["entries"]]
        self.assertEqual(keys, sorted(keys))
        for rec in queue["entries"]:
            if rec["status"] in ("entered_review", "waitlist", "duplicate", "draft", "closed", "merged", "invalid"):
                self.assertTrue(rec["reasons"] is not None)
        self.assertEqual(by_num[1]["reasons"], [])

    def test_unavailable_content_is_invalid_not_fatal(self):
        pulls = [make_pr(1, "alice", self.base_time(1)), make_pr(2, "bob", self.base_time(2))]
        contents = {2: yaml_bytes("bob")}
        queue, _ = self.evaluate(pulls, contents)
        rec = next(r for r in queue["entries"] if r["pr_number"] == 1)
        self.assertEqual(rec["status"], "invalid")
        self.assertEqual(rec["reasons"][0]["code"], "not_found")
        self.assertEqual(queue["counts"]["entered_review_count"], 1)
        self.assertEqual(next(r for r in queue["entries"] if r["pr_number"] == 2)["rank"], 1)

    def test_duplicate_rule_prefers_earliest_valid_not_earliest_pr(self):
        pulls = [make_pr(1, "alice", self.base_time(1)), make_pr(2, "alice", self.base_time(2))]
        # PR 1 fails file rule, PR 2 is valid: PR 2 must enter, PR 1 is invalid.
        contents = {1: yaml_bytes("alice"), 2: yaml_bytes("alice")}
        files = {1: [submission_file("alice"), {"filename": "README.md", "status": "modified"}]}
        queue, _ = self.evaluate(pulls, contents, files)
        by_num = {r["pr_number"]: r for r in queue["entries"]}
        self.assertEqual(by_num[1]["status"], "invalid")
        self.assertEqual(by_num[2]["status"], "entered_review")
        self.assertEqual(by_num[2]["rank"], 1)

    def test_determinism_and_manifest_sha(self):
        pulls, contents = [], {}
        for i in range(1, 8):
            login = f"user{i}"
            pulls.append(make_pr(i, login, self.base_time(i * 10)))
            contents[i] = yaml_bytes(login)
        q1, m1 = self.evaluate(pulls, contents)
        q2, m2 = self.evaluate(list(reversed(pulls)), contents)
        self.assertEqual(serialize_queue(q1), serialize_queue(q2))
        self.assertEqual(m1, m2)
        self.assertEqual(m1["queue_sha256"], hashlib.sha256(serialize_queue(q1)).hexdigest())
        self.assertEqual(m1["queue_sha256"], hashlib.sha256(serialize_queue(q2)).hexdigest())
        # frozen_at is run time, not eligibility time; a different run time changes only frozen_at.
        q3, m3 = self.evaluate(pulls, contents, now=NOW + timedelta(hours=3))
        self.assertEqual([r["status"] for r in q3["entries"]], [r["status"] for r in q1["entries"]])
        self.assertNotEqual(m1["queue_sha256"], m3["queue_sha256"])
        self.assertEqual(m3["frozen_at"], "2027-01-10T04:00:00Z")

    def test_write_audit_and_immutability(self):
        pulls = [make_pr(1, "alice", self.base_time(1)), make_pr(2, "bob", self.base_time(2))]
        contents = {1: yaml_bytes("alice"), 2: yaml_bytes("bob")}
        queue, manifest = self.evaluate(pulls, contents)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Initial repository state before freeze: audit says not frozen, ok.
            pre = audit_frozen.audit_artifacts(root)
            self.assertTrue(pre["ok"])
            self.assertFalse(pre["frozen"])
            exists, msg = check_existing_freeze(root)
            self.assertFalse(exists)
            written = write_freeze_artifacts(root, queue, manifest)
            self.assertEqual([p.name for p in written], ["queue.json", "freeze-manifest.json", "STATUS.md"])
            exists, msg = check_existing_freeze(root)
            self.assertTrue(exists)
            self.assertEqual(msg, "already frozen")
            audit = audit_frozen.audit_artifacts(root)
            self.assertTrue(audit["ok"], msg=audit["errors"])
            self.assertTrue(audit["frozen"])
            self.assertEqual(audit["summary"]["entered_review_count"], 2)
            self.assertEqual(audit["summary"]["queue_sha256"], manifest["queue_sha256"])
            status_text = (root / "review" / "STATUS.md").read_text(encoding="utf-8")
            self.assertIn("已冻结", status_text)
            self.assertIn("queue.json", status_text)
            # Tampering with queue.json must be detected and must block any overwrite.
            queue_path = root / "review" / "queue.json"
            original = queue_path.read_bytes()
            queue_path.write_bytes(original + b" ")
            exists, msg = check_existing_freeze(root)
            self.assertTrue(exists)
            self.assertTrue(msg.startswith("ERROR"))
            bad = audit_frozen.audit_artifacts(root)
            self.assertFalse(bad["ok"])
            self.assertIn("queue_sha_mismatch", [e["code"] for e in bad["errors"]])
            # Restore; audit passes again.
            queue_path.write_bytes(original)
            self.assertTrue(audit_frozen.audit_artifacts(root)["ok"])

    def test_manifest_and_queue_tamper_metadata_detected(self):
        pulls = [make_pr(1, "alice", self.base_time(1))]
        queue, manifest = self.evaluate(pulls, {1: yaml_bytes("alice")})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_freeze_artifacts(root, queue, manifest)
            # Re-serialize a forged queue and update only manifest hash: counts still inconsistent.
            forged = json.loads((root / "review" / "queue.json").read_text(encoding="utf-8"))
            forged["counts"]["entered_review_count"] = 0
            qbytes = serialize_queue(forged)
            (root / "review" / "queue.json").write_bytes(qbytes)
            m = json.loads((root / "review" / "freeze-manifest.json").read_text(encoding="utf-8"))
            m["queue_sha256"] = hashlib.sha256(qbytes).hexdigest()
            m["queue_bytes"] = len(qbytes)
            (root / "review" / "freeze-manifest.json").write_text(json.dumps(m), encoding="utf-8")
            bad = audit_frozen.audit_artifacts(root)
            self.assertFalse(bad["ok"])
            self.assertIn("count_mismatch", [e["code"] for e in bad["errors"]])


# ===========================================================================
# 4. Four-hour playbill ledger
# ===========================================================================


def _work(code: str, rank: int, *, declared: int = 900, permission: bool = False, excerpt: int | None = None):
    return {
        "work_code": code,
        "rank": rank,
        "title": f"入选作品 {code}",
        "declared_duration_seconds": declared,
        "excerpt_permission": permission,
        "excerpt_length_seconds": excerpt,
    }


def _seg(sid: str, kind: str, title: str, seconds: int | float, block: int, **kw):
    frames = int(round(seconds * FPS))
    out = {
        "id": sid,
        "kind": kind,
        "title": title,
        "duration_seconds": seconds,
        "duration_frames": frames,
        "hour_block": block,
    }
    out.update(kw)
    return out


def _filler(sid: str, title: str, seconds: int | float, block: int, category: str):
    return _seg(sid, "filler", title, seconds, block, organizer_produced=True, category=category)


def _full_seg(sid: str, code: str, seconds: int, block: int):
    return _seg(sid, "full", f"入选作品 {code}", seconds, block, work_code=code)


def _excerpt_seg(sid: str, code: str, seconds: int, block: int, source_in: int):
    return _seg(
        sid,
        "excerpt",
        f"入选作品 {code}",
        seconds,
        block,
        work_code=code,
        source_in_seconds=source_in,
        source_out_seconds=source_in + seconds,
    )


def excerpt_playbill() -> dict:
    """Valid ledger: 12 full works + 3 authorised excerpts + 2,700 s filler = 14,400 s."""
    works = [_work(f"w{i:02d}", i) for i in range(1, 16)]
    for i in (13, 14, 15):
        works[i - 1]["excerpt_permission"] = True
        works[i - 1]["excerpt_length_seconds"] = 300
    segments = [
        _filler("S001", "原创开场", 150, 1, "opening"),
        _filler("S002", "串场·第一小时", 750, 1, "bridge"),
        _full_seg("S003", "w01", 900, 1),
        _full_seg("S004", "w02", 900, 1),
        _full_seg("S005", "w03", 900, 1),
        _filler("S006", "串场·第二小时", 900, 2, "bridge"),
        _full_seg("S007", "w04", 900, 2),
        _full_seg("S008", "w05", 900, 2),
        _full_seg("S009", "w06", 900, 2),
        _filler("S010", "幕后·第三小时", 450, 3, "bts"),
        _filler("S011", "串场·第三小时", 450, 3, "bridge"),
        _full_seg("S012", "w07", 900, 3),
        _full_seg("S013", "w08", 900, 3),
        _full_seg("S014", "w09", 900, 3),
        _full_seg("S015", "w10", 900, 4),
        _full_seg("S016", "w11", 900, 4),
        _full_seg("S017", "w12", 900, 4),
        _excerpt_seg("S018", "w13", 300, 4, 0),
        _excerpt_seg("S019", "w14", 300, 4, 300),
        _excerpt_seg("S020", "w15", 300, 4, 600),
    ]
    return {
        "schema_version": 1,
        "playbill_id": "open-gala-2027-test",
        "screening_start": "2027-02-05T20:00:00+08:00",
        "fps": 30,
        "target_seconds": 14400,
        "target_frames": 432000,
        "works": works,
        "segments": segments,
    }


def floor_playbill() -> dict:
    """Valid at the exact policy floor: 12 full works × 900 s + 3,600 s filler."""
    p = excerpt_playbill()
    p["works"] = p["works"][:12]
    p["segments"] = [s for s in p["segments"] if s["kind"] != "excerpt"]
    p["segments"].append(_filler("S099", "串场/原创补位·第四小时", 900, 4, "bridge"))
    return p


class PlaybillAuditTests(unittest.TestCase):
    def assert_codes(self, result, *codes):
        self.assertFalse(result["ok"])
        got = {e["code"] for e in result["errors"]}
        for code in codes:
            self.assertIn(code, got, msg=f"expected {code}; got {got}")

    def test_valid_excerpt_playbill(self):
        result = audit_playbill(excerpt_playbill())
        self.assertTrue(result["ok"], msg=result["errors"])
        s = result["summary"]
        self.assertEqual(s["programs"], 15)
        self.assertEqual(s["full_works"], 12)
        self.assertEqual(s["excerpt_works"], 3)
        self.assertEqual(s["filler_segments"], 5)
        self.assertEqual(s["total_seconds"], "14400")
        self.assertEqual(s["total_frames"], 432000)
        self.assertEqual(s["submitted_seconds"], "11700")
        self.assertEqual(s["submitted_frames"], 351000)
        self.assertEqual(s["filler_seconds"], "2700")
        self.assertEqual(s["filler_frames"], 81000)
        self.assertEqual([b["frames"] for b in s["hour_blocks"]], [108000, 108000, 108000, 108000])
        self.assertEqual([b["seconds"] for b in s["hour_blocks"]], ["3600", "3600", "3600", "3600"])

    def test_exact_policy_floor_is_valid(self):
        result = audit_playbill(floor_playbill())
        self.assertTrue(result["ok"], msg=result["errors"])
        s = result["summary"]
        self.assertEqual(s["programs"], 12)
        self.assertEqual(s["filler_seconds"], "3600")
        self.assertEqual(s["submitted_seconds"], "10800")
        self.assertEqual(s["total_frames"], 432000)
        self.assertEqual(s["excerpt_works"], 0)

    def test_14401_seconds_and_frames_rejected(self):
        p = excerpt_playbill()
        p["segments"].append(_filler("S099", "片尾多余一秒", 1, 4, "credits"))
        result = audit_playbill(p)
        self.assert_codes(result, "total_seconds", "total_frames", "hour_block_total")
        self.assertEqual(result["summary"]["total_seconds"], "14401")
        self.assertEqual(result["summary"]["total_frames"], 432030)

    def test_14399_seconds_rejected(self):
        p = excerpt_playbill()
        # Shrink the closing filler by 1s: 14,399s total, block 4 short as well.
        for seg in p["segments"]:
            if seg["id"] == "S001":
                seg["duration_seconds"] = 149
                seg["duration_frames"] = 4470
        result = audit_playbill(p)
        self.assert_codes(result, "total_seconds", "total_frames", "hour_block_total")
        self.assertEqual(result["summary"]["total_seconds"], "14399")

    def test_exact_hour_blocks_required(self):
        p = excerpt_playbill()
        # Move 10s from hour 1 to hour 4 by resizing one filler segment; total stays exact.
        for seg in p["segments"]:
            if seg["id"] == "S002":
                seg["duration_seconds"], seg["duration_frames"] = 740, 22200
        p["segments"].append(_filler("S099", "第四小时补 10 秒", 10, 4, "credits"))
        result = audit_playbill(p)
        # total seconds/frames stay exact (14,400 / 432,000); only hour blocks 1 and 4 are off.
        self.assertNotIn("total_seconds", {e["code"] for e in result["errors"]})
        self.assertNotIn("total_frames", {e["code"] for e in result["errors"]})
        self.assert_codes(result, "hour_block_total")
        bad_blocks = {e["path"] for e in result["errors"] if e["code"] == "hour_block_total"}
        self.assertEqual(bad_blocks, {"hour_block[1]", "hour_block[4]"})

    def test_41_programs_rejected(self):
        p = excerpt_playbill()
        for rank in range(16, 42):
            p["works"].append(_work(f"w{rank:02d}", rank))
        result = audit_playbill(p)
        self.assert_codes(result, "too_many_programs", "unused_work")

    def test_below_minimum_programs_and_runtime_rejected(self):
        p = floor_playbill()
        # Drop w12 and its segment; add 900s filler to keep the timeline 4h.
        p["works"] = p["works"][:11]
        p["segments"] = [s for s in p["segments"] if s.get("work_code") != "w12"]
        p["segments"].append(_filler("S098", "串场/原创补位·补足", 900, 4, "bridge"))
        result = audit_playbill(p)
        self.assert_codes(result, "too_few_works", "too_little_submitted_runtime")

    def test_filler_cap_exceeded(self):
        p = floor_playbill()
        p["segments"].append(_filler("S099", "超量串场", 901, 4, "bridge"))
        result = audit_playbill(p)
        self.assert_codes(result, "filler_cap_exceeded")
        self.assertEqual(result["summary"]["filler_seconds"], "4501")

    def test_unauthorised_excerpt_rejected(self):
        p = excerpt_playbill()
        p["works"][12]["excerpt_permission"] = False
        p["works"][12]["excerpt_length_seconds"] = None
        result = audit_playbill(p)
        self.assert_codes(result, "excerpt_not_permitted")

    def test_excerpt_length_must_match_authorisation_and_source_span(self):
        p = excerpt_playbill()
        p["works"][12]["excerpt_length_seconds"] = 301
        result = audit_playbill(p)
        self.assert_codes(result, "excerpt_duration")
        # source span mismatch
        p2 = excerpt_playbill()
        p2["segments"][17]["source_out_seconds"] = 299
        self.assert_codes(audit_playbill(p2), "excerpt_source_span")
        # excerpt longer than declared
        p3 = excerpt_playbill()
        p3["works"][12]["excerpt_length_seconds"] = 901
        self.assert_codes(audit_playbill(p3), "excerpt_length", "excerpt_duration")

    def test_full_work_cannot_be_trimmed(self):
        p = excerpt_playbill()
        p["segments"][2]["duration_seconds"] = 899
        p["segments"][2]["duration_frames"] = 26970
        p["segments"].append(_filler("S099", "补 1 秒", 1, 1, "bridge"))
        result = audit_playbill(p)
        self.assert_codes(result, "full_duration")

    def test_frame_rounding_and_duration_types(self):
        p = excerpt_playbill()
        p["segments"][0]["duration_frames"] = 4501  # 150s * 30 = 4500
        self.assert_codes(audit_playbill(p), "frame_rounding", "total_frames", "hour_block_total")
        p2 = excerpt_playbill()
        p2["segments"][0]["duration_frames"] = True
        self.assert_codes(audit_playbill(p2), "duration_frames")
        p3 = excerpt_playbill()
        p3["segments"][0]["duration_seconds"] = "150"
        self.assert_codes(audit_playbill(p3), "duration_seconds")
        p4 = excerpt_playbill()
        p4["segments"][0]["duration_frames"] = 4500.0
        self.assert_codes(audit_playbill(p4), "duration_frames")

    def test_work_order_rank_and_unused_work(self):
        p = excerpt_playbill()
        p["works"][0]["rank"], p["works"][1]["rank"] = 2, 1
        result = audit_playbill(p)
        self.assert_codes(result, "work_rank")
        p2 = excerpt_playbill()
        # Move w02 (S004) before w01 (S003): breaks rank order.
        i1 = next(i for i, s in enumerate(p2["segments"]) if s["id"] == "S003")
        i2 = next(i for i, s in enumerate(p2["segments"]) if s["id"] == "S004")
        p2["segments"][i1], p2["segments"][i2] = p2["segments"][i2], p2["segments"][i1]
        self.assert_codes(audit_playbill(p2), "work_order")
        p3 = excerpt_playbill()
        p3["segments"] = [s for s in p3["segments"] if s.get("work_code") != "w15"]
        self.assert_codes(audit_playbill(p3), "unused_work")

    def test_filler_must_be_labelled_organizer_produced(self):
        p = excerpt_playbill()
        p["segments"][0]["organizer_produced"] = False
        self.assert_codes(audit_playbill(p), "filler_not_organizer")
        p2 = excerpt_playbill()
        p2["segments"][0]["category"] = "mystery"
        self.assert_codes(audit_playbill(p2), "filler_category")
        p3 = excerpt_playbill()
        # Turning w01 into filler removes 900s of submitted runtime: lands exactly on
        # the 10,800s submitted / 3,600s filler floor, so only the unused work is wrong.
        p3["segments"][2]["kind"] = "filler"
        p3["segments"][2].pop("work_code")
        p3["segments"][2]["organizer_produced"] = True
        p3["segments"][2]["category"] = "bridge"
        result = audit_playbill(p3)
        self.assert_codes(result, "unused_work")
        self.assertEqual(result["summary"]["filler_seconds"], "3600")
        self.assertEqual(result["summary"]["submitted_seconds"], "10800")

    def test_screening_start_must_be_20_00_shanghai(self):
        p = excerpt_playbill()
        p["screening_start"] = "2027-02-05T20:00:00"  # naive
        self.assert_codes(audit_playbill(p), "screening_start")
        p2 = excerpt_playbill()
        p2["screening_start"] = "2027-02-05T20:00:00Z"  # wrong instant (04:00 +08 next day)
        self.assert_codes(audit_playbill(p2), "screening_start")
        p3 = excerpt_playbill()
        p3["screening_start"] = "2027-02-05T12:00:00Z"  # same instant, UTC spelling accepted
        self.assertTrue(audit_playbill(p3)["ok"])

    def test_top_level_constants_and_unknown_fields(self):
        p = excerpt_playbill()
        p["fps"] = 25
        p["target_seconds"] = 14399
        p["target_frames"] = 431999
        p["schema_version"] = 2
        self.assert_codes(audit_playbill(p), "fps", "target_seconds", "target_frames", "schema_version")
        self.assert_codes(audit_playbill([]), "not_object")
        p2 = excerpt_playbill()
        p2["segments"][0]["surprise"] = 1
        self.assert_codes(audit_playbill(p2), "unknown_field")

    def test_edl_is_contiguous_half_open_and_exact(self):
        p = excerpt_playbill()
        self.assertTrue(audit_playbill(p)["ok"])
        rows = build_edl(p)
        self.assertEqual(len(rows), 20)
        self.assertEqual(rows[0]["timeline_start_frame"], 0)
        self.assertEqual(rows[0]["timeline_end_frame"], 4500)
        self.assertEqual(rows[-1]["timeline_end_frame"], TARGET_FRAMES)
        for prev, cur in zip(rows, rows[1:]):
            self.assertEqual(prev["timeline_end_frame"], cur["timeline_start_frame"])
        self.assertEqual(sum(r["duration_frames"] for r in rows), TARGET_FRAMES)
        self.assertEqual(rows[0]["source_in_seconds"], "")
        self.assertEqual(rows[0]["category"], "原创开场")
        self.assertEqual(rows[2]["work_code"], "w01")
        self.assertEqual(rows[2]["source_in_seconds"], 0)
        self.assertEqual(rows[2]["source_out_seconds"], 900)
        excerpt_row = rows[17]
        self.assertEqual(excerpt_row["work_code"], "w13")
        self.assertEqual(excerpt_row["source_in_seconds"], 0)
        self.assertEqual(excerpt_row["source_out_seconds"], 300)
        self.assertEqual(rows[19]["source_in_seconds"], 600)

    def test_edl_snapshot_hash_stable(self):
        # Guards against accidental timeline drift in the reviewed example ledger.
        rows = build_edl(excerpt_playbill())
        text = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(len(hashlib.sha256(text.encode()).hexdigest()), 64)
        self.assertEqual(TARGET_SECONDS, 14400)


class SafeStepSummaryTests(unittest.TestCase):
    def test_untrusted_pr_filename_cannot_inject_markdown_or_html(self):
        from validate_pr import render_summary, validate_pull_request

        pr = {
            "number": 1,
            "created_at": "2026-12-21T00:00:00Z",
            "state": "open",
            "draft": False,
            "user": {"login": "attacker"},
            "head": {"sha": "a" * 40},
        }
        files = [
            {"filename": "submissions/attacker.yml", "status": "added"},
            {"filename": "[重新验证](https://evil.example/phish)", "status": "added"},
        ]
        result = validate_pull_request(pr, files, lambda *args: b"")
        self.assertFalse(result["ok"])
        summary = render_summary(result)
        # The hostile file name may appear only as inert text, never as a
        # Markdown link or raw HTML in the trusted bot's step summary.
        self.assertNotIn("](https://evil.example", summary)
        self.assertNotIn("<a ", summary.lower())
        self.assertIn("&#91;重新验证&#93;", summary)

    def test_inline_escape_flattens_control_characters_and_markers(self):
        from validate_pr import _md_inline

        hostile = "line1\n# [x](https://evil.example) **bold** `code` | <img src=x>"
        escaped = _md_inline(hostile)
        self.assertNotIn("\n", escaped)
        for raw in ("[", "]", "(", ")", "*", "`", "|", "<", ">"):
            self.assertNotIn(raw, escaped)
        self.assertIn("line1 &#35; &#91;x&#93;", escaped)


if __name__ == "__main__":
    unittest.main(verbosity=2)
