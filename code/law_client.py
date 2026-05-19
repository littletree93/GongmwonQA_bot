"""국가법령정보 API + 로컬 CSV 폴백 클라이언트."""
from __future__ import annotations

import json
import os
import urllib.parse
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv

from constants import (
    CACHE_DIR,
    DISPLAY_PER_PAGE,
    ENV_PATH,
    LAW_CSV_PATH,
    LAW_DETAIL_API,
    LAW_SEARCH_API,
    REQUEST_HEADERS,
    VCODES_PATH,
)

load_dotenv(dotenv_path=ENV_PATH)


def _format_date(raw: str | None) -> str:
    if not raw:
        return ""
    s = str(raw).strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}.{s[4:6]}.{s[6:]}"
    return s


def law_url(name: str) -> str:
    return f"https://www.law.go.kr/법령/{urllib.parse.quote(name)}"


def _vcode_config() -> dict:
    if not VCODES_PATH.exists():
        return {}
    return json.loads(VCODES_PATH.read_text(encoding="utf-8"))


def _is_vcode_ready(code: str) -> bool:
    return bool(code) and not code.startswith("REPLACE_AFTER_APPROVAL")


class LawClient:
    def __init__(self, law_oc: str | None = None) -> None:
        self.law_oc = law_oc or os.getenv("LAW_OC", "")
        self._csv: pd.DataFrame | None = None
        self._vcodes = _vcode_config()

    def _load_csv(self) -> pd.DataFrame:
        if self._csv is not None:
            return self._csv
        if not LAW_CSV_PATH.exists():
            self._csv = pd.DataFrame()
            return self._csv
        self._csv = pd.read_csv(LAW_CSV_PATH, encoding="utf-8-sig", skiprows=1, dtype=str)
        self._csv.columns = self._csv.columns.str.strip()
        return self._csv

    def search_laws_in_scope(
        self,
        keyword: str,
        law_names: list[str],
        limit: int = 15,
    ) -> list[dict[str, Any]]:
        """화이트리스트 법령명 중 키워드 매칭."""
        df = self._load_csv()
        if df.empty or "법령명" not in df.columns:
            return []

        name_set = set(law_names)
        scoped = df[df["법령명"].isin(name_set)]
        if keyword:
            scoped = scoped[scoped["법령명"].str.contains(keyword, case=False, na=False)]

        items: list[dict[str, Any]] = []
        for _, row in scoped.head(limit).iterrows():
            name = row.get("법령명", "")
            items.append(
                {
                    "법령명": name,
                    "법령ID": row.get("법령ID", ""),
                    "법령구분명": row.get("법령구분명", ""),
                    "소관부처명": row.get("소관부처명", ""),
                    "시행일자": _format_date(row.get("시행일자")),
                    "url": law_url(name),
                    "source": "csv",
                }
            )
        return items

    def search_custom_articles(
        self,
        keyword: str,
        vcode_key: str,
        page: int = 1,
        display: int = 20,
    ) -> list[dict[str, Any]]:
        """맞춤형 조문 목록 API (vcode 승인 후)."""
        vconf = self._vcodes.get("vcodes", {}).get(vcode_key, {})
        open_code = vconf.get("open_law_vcode", "")
        target = vconf.get("target", "couseLs")
        if not self.law_oc or not _is_vcode_ready(open_code):
            laws = vconf.get("laws") or []
            for grp in vconf.get("groups", {}).values():
                laws = list({*laws, *grp})
            return [
                {**item, "source": "csv_fallback"}
                for item in self.search_laws_in_scope(keyword, laws, limit=display)
            ]

        url = (
            f"{LAW_SEARCH_API}?OC={urllib.parse.quote(self.law_oc)}"
            f"&target={target}&type=JSON"
            f"&vcode={urllib.parse.quote(open_code)}"
            f"&lj=jo&query={urllib.parse.quote(keyword)}"
            f"&page={page}&display={display}"
        )
        if target == "admrul":
            url = (
                f"{LAW_SEARCH_API}?OC={urllib.parse.quote(self.law_oc)}"
                f"&target=admrul&type=JSON"
                f"&vcode={urllib.parse.quote(open_code)}"
                f"&query={urllib.parse.quote(keyword)}"
                f"&page={page}&display={display}"
            )

        try:
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=20)
            resp.encoding = "utf-8"
            data = resp.json()
        except Exception:
            laws = vconf.get("laws") or []
            return self.search_laws_in_scope(keyword, laws, limit=display)

        return self._parse_article_search(data, vcode_key)

    def _parse_article_search(self, data: dict, vcode_key: str) -> list[dict[str, Any]]:
        """API 응답을 통일 스키마로 변환."""
        items: list[dict[str, Any]] = []
        root = data.get("CouseLsSearch", data.get("AdmrulSearch", data))
        if isinstance(root, dict):
            rows = root.get("law", root.get("admrul", []))
            if isinstance(rows, dict):
                rows = [rows]
            for row in rows or []:
                law_name = row.get("법령명한글", row.get("행정규칙명", row.get("법령명", "")))
                items.append(
                    {
                        "법령명": law_name,
                        "조문번호": row.get("조문번호", row.get("조문가지번호", "")),
                        "조문제목": row.get("조문제목", ""),
                        "조문내용": (row.get("조문내용") or "")[:2000],
                        "법령ID": row.get("법령ID", row.get("행정규칙ID", "")),
                        "시행일자": _format_date(row.get("시행일자")),
                        "url": law_url(law_name) if law_name else "",
                        "vcode": vcode_key,
                        "source": "api",
                    }
                )
        return items

    def get_law_detail(self, law_id: str) -> dict[str, Any]:
        if not self.law_oc or not law_id:
            return {}
        url = (
            f"{LAW_DETAIL_API}?OC={urllib.parse.quote(self.law_oc)}"
            f"&target=law&type=JSON&ID={urllib.parse.quote(str(law_id))}"
        )
        resp = requests.get(url, headers=REQUEST_HEADERS, timeout=20)
        resp.encoding = "utf-8"
        return resp.json()

    def search_precedents(self, keyword: str, page: int = 1) -> dict[str, Any]:
        url = (
            f"{LAW_SEARCH_API}?OC={urllib.parse.quote(self.law_oc)}"
            f"&target=prec&type=JSON"
            f"&query={urllib.parse.quote(keyword)}"
            f"&page={page}&display={DISPLAY_PER_PAGE}"
        )
        resp = requests.get(url, headers=REQUEST_HEADERS, timeout=20)
        resp.encoding = "utf-8"
        return resp.json()

    def load_article_cache(self, vcode_key: str) -> list[dict[str, Any]]:
        path = CACHE_DIR / f"{vcode_key}.json"
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))

    def search_cache(self, keyword: str, vcode_keys: list[str], limit: int = 10) -> list[dict]:
        results: list[dict] = []
        kw = keyword.lower()
        for vk in vcode_keys:
            for row in self.load_article_cache(vk):
                text = f"{row.get('조문제목', '')} {row.get('조문내용', '')} {row.get('법령명', '')}"
                if kw in text.lower():
                    results.append(row)
                if len(results) >= limit:
                    return results
        return results[:limit]
