"""공무원 법령 봇 공통 상수."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
PROFILES_DIR = DATA_DIR / "profiles"
CACHE_DIR = DATA_DIR / "cache"
VCODES_PATH = CONFIG_DIR / "vcodes.json"

_default_csv = DATA_DIR / "법령검색목록_법령.csv"
LAW_CSV_PATH = Path(os.getenv("LAW_CSV_PATH", _default_csv))
ENV_PATH = Path(os.getenv("ENV_PATH", ROOT / ".env"))

LAW_SEARCH_API = "http://www.law.go.kr/DRF/lawSearch.do"
LAW_DETAIL_API = "http://www.law.go.kr/DRF/lawService.do"
DISPLAY_PER_PAGE = 10

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

KEYWORD_NOISE_WORDS = [
    "판례",
    "법령",
    "법률",
    "사건",
    "검색",
    "조회",
    "관련",
    "에 대한",
    "에 관한",
    "공무원",
]

DISCLAIMER = (
    "\n\n※ 본 답변은 법률 자문이 아니며, "
    "최종 해석은 소관 기관·소청·행정심판 등 공식 절차를 따릅니다."
)
