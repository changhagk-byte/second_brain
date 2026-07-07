"""카드 승인내역 텍스트 파일을 카테고리별로 분석하는 CLI."""
import argparse
import csv
from pathlib import Path

from .categorizer import UNCLASSIFIED, categorize, load_categories
from .parser import parse_transactions
from .report import build_summary, format_report


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="카드 승인내역 텍스트를 카테고리별로 분석합니다.")
    parser.add_argument("--input", "-i", required=True, help="승인내역이 담긴 텍스트 파일 경로")
    parser.add_argument("--categories", "-c", help="커스텀 카테고리 매핑 JSON 경로 (미지정 시 기본값 사용)")
    parser.add_argument("--csv", help="거래 내역 상세를 저장할 CSV 파일 경로")
    args = parser.parse_args(argv)

    text = Path(args.input).read_text(encoding="utf-8")
    transactions = parse_transactions(text)
    categories = load_categories(args.categories)
    records = [(tx, categorize(tx.merchant, categories)) for tx in transactions]

    print(f"총 {len(transactions)}건의 거래를 인식했습니다.\n")

    rows, grand_total = build_summary(records)
    print(format_report(rows, grand_total))

    unclassified = sorted({tx.merchant for tx, category in records if category == UNCLASSIFIED})
    if unclassified:
        print(f"\n[미분류 가맹점] {args.categories or 'card_analyzer/categories.json'}에 키워드를 추가하면 더 정확해집니다:")
        for merchant in unclassified:
            print(f"  - {merchant}")

    if args.csv:
        with open(args.csv, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["날짜", "시간", "카드사", "가맹점", "금액", "카테고리"])
            for tx, category in records:
                writer.writerow([tx.date or "", tx.time or "", tx.card_company or "", tx.merchant, tx.amount or "", category])
        print(f"\n상세 내역을 {args.csv} 에 저장했습니다.")


if __name__ == "__main__":
    main()
