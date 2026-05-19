"""Law_Sync: 맞춤형 조문 목록을 로컬 캐시에 저장 (스케줄/수동 실행)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# code 디렉터리를 path에 추가
sys.path.insert(0, str(Path(__file__).resolve().parent))

from constants import CACHE_DIR, VCODES_PATH
from law_client import LawClient
from profiles import MVP_VCODES

# 조문 단위 동기화용 넓은 키워드
SYNC_QUERIES = [
    "임용",
    "승진",
    "휴가",
    "연가",
    "징계",
    "소청",
    "보수",
    "겸직",
    "출장",
    "고충",
]


def sync_vcode(client: LawClient, vcode_key: str, max_pages: int = 3) -> int:
    all_rows: list[dict] = []
    seen: set[str] = set()
    for q in SYNC_QUERIES:
        for page in range(1, max_pages + 1):
            batch = client.search_custom_articles(q, vcode_key, page=page, display=100)
            if not batch:
                break
            for row in batch:
                key = f"{row.get('법령명')}|{row.get('조문번호')}|{row.get('조문제목')}"
                if key not in seen:
                    seen.add(key)
                    all_rows.append(row)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out = CACHE_DIR / f"{vcode_key}.json"
    out.write_text(json.dumps(all_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(all_rows)


def run_sync(vcodes: list[str] | None = None, pages: int = 2) -> str:
    vcodes = vcodes or MVP_VCODES
    cfg = json.loads(VCODES_PATH.read_text(encoding="utf-8"))
    client = LawClient()
    lines: list[str] = []
    total = 0
    for vk in vcodes:
        label = cfg.get("vcodes", {}).get(vk, {}).get("label", vk)
        count = sync_vcode(client, vk, max_pages=pages)
        lines.append(f"{vk} ({label}): {count}건")
        total += count
    lines.append(f"완료. 총 {total}건 → {CACHE_DIR}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="법령 조문 캐시 동기화")
    parser.add_argument("--vcodes", nargs="*", default=None)
    parser.add_argument("--pages", type=int, default=2)
    args = parser.parse_args()
    print(run_sync(vcodes=args.vcodes, pages=args.pages))


if __name__ == "__main__":
    main()
