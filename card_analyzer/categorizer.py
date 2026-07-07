"""가맹점명을 categories.json 매핑에 따라 카테고리로 분류한다."""
import json
from pathlib import Path
from typing import Dict, List, Optional

DEFAULT_CATEGORIES_PATH = Path(__file__).parent / "categories.json"
UNCLASSIFIED = "기타"


def load_categories(path: Optional[str] = None) -> Dict[str, List[str]]:
    target = Path(path) if path else DEFAULT_CATEGORIES_PATH
    with open(target, encoding="utf-8") as f:
        return json.load(f)


def categorize(merchant: str, categories: Dict[str, List[str]]) -> str:
    normalized = merchant.replace(" ", "").upper()
    for category, keywords in categories.items():
        for keyword in keywords:
            if keyword.replace(" ", "").upper() in normalized:
                return category
    return UNCLASSIFIED
