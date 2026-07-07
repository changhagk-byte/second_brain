"""카테고리별 집계 결과를 계산하고 텍스트 표로 포맷한다."""
from collections import defaultdict
from typing import List, Tuple

from .parser import Transaction

SummaryRow = Tuple[str, int, int, float]


def build_summary(records: List[Tuple[Transaction, str]]) -> Tuple[List[SummaryRow], int]:
    totals = defaultdict(int)
    counts = defaultdict(int)
    for tx, category in records:
        if tx.amount:
            totals[category] += tx.amount
            counts[category] += 1

    grand_total = sum(totals.values())
    rows = []
    for category in sorted(totals, key=lambda c: totals[c], reverse=True):
        pct = (totals[category] / grand_total * 100) if grand_total else 0.0
        rows.append((category, counts[category], totals[category], pct))
    return rows, grand_total


def format_report(rows: List[SummaryRow], grand_total: int) -> str:
    header = f"{'카테고리':<14}{'건수':>6}{'금액':>14}{'비율':>8}"
    lines = [header, "-" * len(header)]
    for category, count, total, pct in rows:
        lines.append(f"{category:<14}{count:>6}{total:>14,}{pct:>7.1f}%")
    lines.append("-" * len(header))
    total_count = sum(row[1] for row in rows)
    lines.append(f"{'합계':<14}{total_count:>6}{grand_total:>14,}{100.0 if grand_total else 0.0:>7.1f}%")
    return "\n".join(lines)
