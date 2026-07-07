"""카드사 승인 알림 텍스트(문자 캡처, PC 이용내역 복사본 등)를 파싱한다."""
import re
from dataclasses import dataclass
from typing import List, Optional

CARD_ALIASES = [
    "신한카드", "신한", "KB국민카드", "국민카드", "KB국민",
    "삼성카드", "삼성", "현대카드", "현대", "롯데카드", "롯데",
    "NH농협카드", "농협카드", "농협", "하나카드", "하나",
    "우리카드", "우리", "BC카드", "비씨카드", "BC",
    "씨티카드", "씨티", "카카오뱅크카드", "케이뱅크", "토스뱅크카드",
    "IBK기업카드", "기업카드",
]
CARD_ALIASES_SORTED = sorted(set(CARD_ALIASES), key=len, reverse=True)

AMOUNT_RE = re.compile(r'\d{1,3}(?:,\d{3})*\s*원')
DATE_TIME_RE = re.compile(r'\d{1,2}[./-]\d{1,2}\s+\d{1,2}:\d{2}')
DATE_ONLY_RE = re.compile(r'\d{1,2}[./-]\d{1,2}')
TIME_ONLY_RE = re.compile(r'\d{1,2}:\d{2}')
CARD_LAST4_RE = re.compile(r'\(\d{2,4}\)')
PERSON_NAME_RE = re.compile(r'[가-힣]{2,4}님')
CUMULATIVE_RE = re.compile(r'누적[^\n]{0,10}?\d{1,3}(?:,\d{3})*\s*원')
BALANCE_RE = re.compile(r'잔액[^\n]{0,10}?\d{0,3}(?:,\d{3})*\s*원?')
LONGNUM_RE = re.compile(r'\d{6,}')
INSTALLMENT_RE = re.compile(r'할부\s*\d*\s*개월?')
NOISE_WORDS = ["Web발신", "승인", "취소", "일시불", "해외", "국내", "(주)"]


@dataclass
class Transaction:
    raw: str
    card_company: Optional[str]
    date: Optional[str]
    time: Optional[str]
    amount: Optional[int]
    merchant: str


def _split_records(text: str) -> List[str]:
    """빈 줄로 구분되어 있으면 블록 단위로, 아니면 줄 단위로 거래를 나눈다."""
    blocks = [b.strip() for b in re.split(r'\n\s*\n', text) if b.strip()]
    if len(blocks) > 1:
        return blocks
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if lines:
        return lines
    return [text.strip()] if text.strip() else []


def _extract_card_company(text: str) -> Optional[str]:
    for alias in CARD_ALIASES_SORTED:
        if alias in text:
            return alias
    return None


def _extract_amount(text: str) -> Optional[int]:
    stripped = CUMULATIVE_RE.sub(' ', text)
    stripped = BALANCE_RE.sub(' ', stripped)
    m = AMOUNT_RE.search(stripped)
    if not m:
        return None
    digits = re.sub(r'[^\d]', '', m.group())
    return int(digits) if digits else None


def _extract_date_time(text: str):
    m = DATE_TIME_RE.search(text)
    if m:
        date_str, time_str = m.group().split()
        return date_str, time_str
    date_str = None
    time_str = None
    md = DATE_ONLY_RE.search(text)
    if md:
        date_str = md.group()
    mt = TIME_ONLY_RE.search(text)
    if mt:
        time_str = mt.group()
    return date_str, time_str


def _extract_merchant(text: str) -> str:
    working = text
    for alias in CARD_ALIASES_SORTED:
        working = working.replace(alias, ' ')
    working = CARD_LAST4_RE.sub(' ', working)
    working = PERSON_NAME_RE.sub(' ', working)
    working = CUMULATIVE_RE.sub(' ', working)
    working = BALANCE_RE.sub(' ', working)
    working = INSTALLMENT_RE.sub(' ', working)
    working = DATE_TIME_RE.sub(' ', working)
    working = DATE_ONLY_RE.sub(' ', working)
    working = TIME_ONLY_RE.sub(' ', working)
    working = AMOUNT_RE.sub(' ', working)
    working = LONGNUM_RE.sub(' ', working)
    for w in NOISE_WORDS:
        working = working.replace(w, ' ')
    working = re.sub(r'\s+', ' ', working).strip(" \t\n-:()[]|,.*")
    return working if working else "알수없음"


def _parse_delimited_line(line: str) -> Optional[Transaction]:
    """PC에서 표 형태(엑셀/웹 이용내역)를 탭 구분으로 붙여넣은 경우를 처리한다."""
    if '\t' not in line:
        return None
    cols = [c.strip() for c in line.split('\t') if c.strip()]
    if len(cols) < 2:
        return None

    amount = None
    date_str = None
    time_str = None
    card_company = None
    merchant_parts = []

    for col in cols:
        if amount is None and re.fullmatch(r'[\d,]+원?', col):
            digits = re.sub(r'[^\d]', '', col)
            if digits:
                amount = int(digits)
                continue
        if date_str is None and (DATE_TIME_RE.fullmatch(col) or DATE_ONLY_RE.fullmatch(col)):
            parts = col.split()
            date_str = parts[0]
            if len(parts) > 1:
                time_str = parts[1]
            continue
        if card_company is None:
            alias = _extract_card_company(col)
            if alias:
                card_company = alias
                continue
        merchant_parts.append(col)

    if amount is None:
        return None
    merchant = ' '.join(merchant_parts).strip() or "알수없음"
    return Transaction(
        raw=line, card_company=card_company,
        date=date_str, time=time_str, amount=amount, merchant=merchant,
    )


def parse_transactions(text: str) -> List[Transaction]:
    records = _split_records(text)
    transactions = []
    for record in records:
        delimited = _parse_delimited_line(record)
        if delimited is not None:
            transactions.append(delimited)
            continue

        if not AMOUNT_RE.search(CUMULATIVE_RE.sub(' ', record)):
            continue  # 금액이 없으면 거래로 보지 않는다

        date_str, time_str = _extract_date_time(record)
        transactions.append(Transaction(
            raw=record,
            card_company=_extract_card_company(record),
            date=date_str,
            time=time_str,
            amount=_extract_amount(record),
            merchant=_extract_merchant(record),
        ))
    return transactions
