"""골든 질문 — 분류·법령 스코프 검증 (OpenAI/API 키 없이 실행 가능)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "code"
sys.path.insert(0, str(CODE))

from law_client import LawClient  # noqa: E402
from profiles import (  # noqa: E402
    apply_onboarding_step,
    default_profile,
    resolve_law_whitelist,
    resolve_vcodes,
    save_profile,
)
from qa_service import clean_keyword, gather_articles  # noqa: E402

GOLDEN_PATH = Path(__file__).parent / "golden_questions.json"


class TestProfiles(unittest.TestCase):
    def test_mvp_vcodes(self) -> None:
        p = default_profile("test1")
        vcodes = resolve_vcodes(p)
        self.assertIn("vcode_인사_국가", vcodes)
        self.assertIn("vcode_징계_소청_국가", vcodes)
        self.assertEqual(len(vcodes), 5)

    def test_local_flag_adds_vcode(self) -> None:
        p = default_profile("test2")
        p = apply_onboarding_step(p, "profile_type", "mixed")
        p = apply_onboarding_step(p, "complete", "")
        vcodes = resolve_vcodes(p)
        self.assertIn("vcode_지방공무원", vcodes)

    def test_whitelist_contains_core_law(self) -> None:
        p = default_profile("test3")
        names = resolve_law_whitelist(p)
        self.assertIn("국가공무원법", names)
        self.assertIn("공무원 징계령", names)


class TestLawSearch(unittest.TestCase):
    def test_csv_scope_search(self) -> None:
        client = LawClient()
        p = default_profile("test4")
        names = resolve_law_whitelist(p)
        hits = client.search_laws_in_scope("복무", names, limit=5)
        self.assertTrue(any("복무" in h["법령명"] for h in hits))

    def test_gather_articles_returns_rows(self) -> None:
        client = LawClient()
        p = default_profile("test5")
        rows = gather_articles(client, "징계", p, "징계", limit=3)
        self.assertGreater(len(rows), 0)


class TestGoldenMetadata(unittest.TestCase):
    def test_golden_file_valid(self) -> None:
        data = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(data["questions"]), 20)
        for q in data["questions"]:
            self.assertIn("id", q)
            self.assertIn("question", q)

    def test_clean_keyword(self) -> None:
        self.assertEqual(clean_keyword("공무원 징계 판례"), "징계")


if __name__ == "__main__":
    unittest.main()
