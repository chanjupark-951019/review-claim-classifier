# -*- coding: utf-8 -*-
"""
리뷰 분석 결과 xlsx 생성 (통합 표준 서식)

사용법:
    python build_xlsx.py --claims all_claims.json --reviews_dir 배치리뷰/ --output 결과.xlsx

또는 Python에서 직접 호출:
    from build_xlsx import build_review_xlsx
    build_review_xlsx(claims, reviews, output_path)
"""
import json, os, sys, argparse
from collections import Counter, defaultdict

import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ═══════════════════════════════════════════════════════
# 표준 스타일 정의
# ═══════════════════════════════════════════════════════
FNT = "맑은 고딕"
HDR_FILL = PatternFill("solid", fgColor="2E75B6")
HDR_FONT = Font(name=FNT, size=9, color="FFFFFF", bold=True)
BODY = Font(name=FNT, size=9)
BOLD = Font(name=FNT, size=9, bold=True)
CTR = Alignment(horizontal="center", vertical="center", wrap_text=True)
WRP = Alignment(horizontal="left", vertical="top", wrap_text=True)
BDR = Border(
    left=Side('thin', color='D9D9D9'), right=Side('thin', color='D9D9D9'),
    top=Side('thin', color='D9D9D9'), bottom=Side('thin', color='D9D9D9'))

SENT_FILL = {
    "긍정": PatternFill("solid", fgColor="E2EFDA"),
    "부정": PatternFill("solid", fgColor="FCE4EC"),
    "중립": PatternFill("solid", fgColor="F5F5F5"),
    "건의": PatternFill("solid", fgColor="FFF3E0"),
}

SECTION_FONT = Font(name=FNT, size=10, bold=True)
SECTION_FILL = PatternFill("solid", fgColor="F2F2F2")

TOPIC_ORDER = ["디자인", "안정성", "편의성", "설치조립", "품질", "배송서비스", "가격", "기타"]


def _apply_filter_and_freeze(ws, freeze_row=2):
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = f'A{freeze_row}'


def _write_header(ws, headers, widths):
    for c, (h, w) in enumerate(zip(headers, widths), 1):
        cl = ws.cell(row=1, column=c, value=h)
        cl.fill = HDR_FILL
        cl.font = HDR_FONT
        cl.alignment = CTR
        cl.border = BDR
        ws.column_dimensions[get_column_letter(c)].width = w


def _write_row(ws, row, values, font=None, alignment=None, wrap_cols=None):
    """행 쓰기 헬퍼. wrap_cols = set of 1-based column indices for wrap alignment"""
    if font is None:
        font = BODY
    if wrap_cols is None:
        wrap_cols = set()
    for ci, v in enumerate(values, 1):
        cl = ws.cell(row=row, column=ci, value=v)
        cl.font = font
        cl.alignment = WRP if ci in wrap_cols else CTR
        cl.border = BDR


# ═══════════════════════════════════════════════════════
# Sheet 1: 집계
# ═══════════════════════════════════════════════════════
def _build_sheet_summary(wb, claims):
    ws = wb.active
    ws.title = "집계"

    sent_counter = Counter(c['sentiment'] for c in claims)
    total = len(claims)

    # --- 감성 분포 ---
    row = 1
    ws.cell(row=row, column=1, value="[ 감성 분포 ]").font = SECTION_FONT
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = SECTION_FILL
        ws.cell(row=row, column=c).border = BDR

    row = 2
    for ci, h in enumerate(["감성", "건수", "비율"], 1):
        cl = ws.cell(row=row, column=ci, value=h)
        cl.fill = HDR_FILL; cl.font = HDR_FONT; cl.alignment = CTR; cl.border = BDR

    for sent in ["긍정", "부정", "중립", "건의"]:
        row += 1
        cnt = sent_counter.get(sent, 0)
        pct = f"{cnt/total*100:.1f}%" if total else "0%"
        _write_row(ws, row, [sent, cnt, pct])
        ws.cell(row=row, column=1).fill = SENT_FILL.get(sent, PatternFill())

    # --- 대분류별 감성 분포 ---
    row += 2
    ws.cell(row=row, column=1, value="[ 대분류별 감성 분포 ]").font = SECTION_FONT
    for c in range(1, 7):
        ws.cell(row=row, column=c).fill = SECTION_FILL
        ws.cell(row=row, column=c).border = BDR

    row += 1
    for ci, h in enumerate(["대분류", "긍정", "부정", "중립", "건의", "합계"], 1):
        cl = ws.cell(row=row, column=ci, value=h)
        cl.fill = HDR_FILL; cl.font = HDR_FONT; cl.alignment = CTR; cl.border = BDR

    lv1_sent = defaultdict(Counter)
    for c in claims:
        lv1_sent[c['topic_lv1']][c['sentiment']] += 1

    for lv1 in TOPIC_ORDER:
        if lv1 not in lv1_sent:
            continue
        row += 1
        cnt = lv1_sent[lv1]
        t = sum(cnt.values())
        _write_row(ws, row, [lv1, cnt.get('긍정',0), cnt.get('부정',0), cnt.get('중립',0), cnt.get('건의',0), t])

    # --- 소분류 TOP 15 ---
    row += 2
    ws.cell(row=row, column=1, value="[ 소분류 TOP 15 ]").font = SECTION_FONT
    for c in range(1, 8):
        ws.cell(row=row, column=c).fill = SECTION_FILL
        ws.cell(row=row, column=c).border = BDR

    row += 1
    for ci, h in enumerate(["대분류", "소분류", "긍정", "부정", "중립", "건의", "합계"], 1):
        cl = ws.cell(row=row, column=ci, value=h)
        cl.fill = HDR_FILL; cl.font = HDR_FONT; cl.alignment = CTR; cl.border = BDR

    lv2_data = defaultdict(lambda: {"lv1": "", "cnt": Counter()})
    for c in claims:
        key = c['topic_lv2']
        lv2_data[key]["lv1"] = c['topic_lv1']
        lv2_data[key]["cnt"][c['sentiment']] += 1

    top15 = sorted(lv2_data.items(), key=lambda x: -sum(x[1]["cnt"].values()))[:15]
    for lv2, data in top15:
        row += 1
        cnt = data["cnt"]
        t = sum(cnt.values())
        _write_row(ws, row, [data["lv1"], lv2, cnt.get('긍정',0), cnt.get('부정',0), cnt.get('중립',0), cnt.get('건의',0), t])

    # Column widths
    for ci, w in enumerate([12, 16, 8, 8, 8, 8, 8], 1):
        ws.column_dimensions[get_column_letter(ci)].width = w


# ═══════════════════════════════════════════════════════
# Sheet 2: 리뷰분류체계
# ═══════════════════════════════════════════════════════
def _build_sheet_taxonomy(wb, claims):
    ws = wb.create_sheet("리뷰분류체계")

    headers = ["대분류", "소분류", "긍정", "부정", "중립", "건의", "합계"]
    widths = [12, 16, 8, 8, 8, 8, 8]
    _write_header(ws, headers, widths)

    summary = defaultdict(Counter)
    for c in claims:
        summary[(c['topic_lv1'], c['topic_lv2'])][c['sentiment']] += 1

    row = 2
    for lv1 in TOPIC_ORDER:
        lv2s = sorted(
            set(k[1] for k in summary if k[0] == lv1),
            key=lambda x: -sum(summary[(lv1, x)].values())
        )
        for lv2 in lv2s:
            cnt = summary[(lv1, lv2)]
            t = sum(cnt.values())
            _write_row(ws, row, [lv1, lv2, cnt.get('긍정',0), cnt.get('부정',0), cnt.get('중립',0), cnt.get('건의',0), t])
            row += 1

    # Totals
    total_cnt = Counter(c['sentiment'] for c in claims)
    _write_row(ws, row, ["합계", "", total_cnt['긍정'], total_cnt['부정'], total_cnt['중립'], total_cnt['건의'], len(claims)], font=BOLD)

    _apply_filter_and_freeze(ws)


# ═══════════════════════════════════════════════════════
# Sheet 3: Claim상세
# ═══════════════════════════════════════════════════════
def _build_sheet_claims(wb, claims):
    ws = wb.create_sheet("Claim상세")

    headers = ["claim_id", "review_id", "날짜", "별점", "감성", "대분류", "소분류", "타겟", "claim 내용", "구매옵션"]
    widths = [10, 10, 12, 6, 8, 12, 14, 12, 55, 30]
    _write_header(ws, headers, widths)

    for i, c in enumerate(claims, 2):
        vals = [
            c.get('claim_id', ''), c.get('review_id', ''), c.get('date', ''),
            c.get('rating', ''), c.get('sentiment', ''), c.get('topic_lv1', ''),
            c.get('topic_lv2', ''), c.get('target', ''), c.get('claim_text', ''),
            c.get('option', '')
        ]
        _write_row(ws, i, vals, wrap_cols={9})
        sent = c.get('sentiment', '')
        if sent in SENT_FILL:
            ws.cell(row=i, column=5).fill = SENT_FILL[sent]

    _apply_filter_and_freeze(ws)


# ═══════════════════════════════════════════════════════
# Sheet 4: 리뷰상세
# ═══════════════════════════════════════════════════════
def _build_sheet_reviews(wb, reviews, claims):
    ws = wb.create_sheet("리뷰상세")

    headers = ["No", "날짜", "별점", "작성자", "구매옵션", "리뷰내용", "한달사용", "claim수"]
    widths = [6, 12, 6, 12, 30, 65, 8, 8]
    _write_header(ws, headers, widths)

    claim_count = Counter(c['review_id'] for c in claims)
    for i, rv in enumerate(reviews, 2):
        rid = rv['review_id']
        vals = [
            rid, rv.get('date', ''), rv.get('rating', ''), rv.get('writer', ''),
            rv.get('option', ''), rv.get('content', ''),
            '한달' if rv.get('is_month_review') else '',
            claim_count.get(rid, 0)
        ]
        _write_row(ws, i, vals, wrap_cols={6})

    _apply_filter_and_freeze(ws)


# ═══════════════════════════════════════════════════════
# 메인 함수
# ═══════════════════════════════════════════════════════
def _normalize_claim(c, review_map=None):
    """claim dict 키를 표준 형식으로 정규화"""
    nc = {}
    nc['claim_id'] = c.get('claim_id', '')
    nc['review_id'] = c.get('review_id', c.get('review_no', ''))
    nc['sentiment'] = c.get('sentiment', '')
    nc['topic_lv1'] = c.get('topic_lv1', '')
    nc['topic_lv2'] = c.get('topic_lv2', '')
    nc['target'] = c.get('target', '')
    nc['claim_text'] = c.get('claim_text', '')

    # date, rating, option: claim에 있으면 사용, 없으면 review에서 가져오기
    if 'date' in c and c['date']:
        nc['date'] = c['date']
        nc['rating'] = c.get('rating', '')
        nc['option'] = c.get('option', '')
    elif review_map and nc['review_id'] in review_map:
        rv = review_map[nc['review_id']]
        nc['date'] = rv.get('date', '')
        nc['rating'] = rv.get('rating', '')
        nc['option'] = rv.get('option', '')
    else:
        nc['date'] = ''
        nc['rating'] = ''
        nc['option'] = ''

    return nc


def _normalize_review(rv):
    """review dict 키를 표준 형식으로 정규화"""
    nr = {}
    nr['review_id'] = rv.get('review_id', rv.get('no', ''))
    nr['date'] = rv.get('date', '')
    nr['rating'] = rv.get('rating', '')
    nr['writer'] = rv.get('writer', rv.get('registered_by', ''))
    nr['option'] = rv.get('option', '')
    nr['content'] = rv.get('content', rv.get('text', ''))
    nr['is_month_review'] = rv.get('is_month_review', False)
    return nr


def build_review_xlsx(claims, reviews, output_path):
    """
    claims: list of claim dicts (자사/타사 어떤 형식이든 가능)
    reviews: list of review dicts (자사/타사 어떤 형식이든 가능)
    output_path: xlsx 저장 경로
    """
    # 정규화
    norm_reviews = [_normalize_review(rv) for rv in reviews]
    review_map = {nr['review_id']: nr for nr in norm_reviews}
    norm_claims = [_normalize_claim(c, review_map) for c in claims]

    wb = openpyxl.Workbook()
    _build_sheet_summary(wb, norm_claims)
    _build_sheet_taxonomy(wb, norm_claims)
    _build_sheet_claims(wb, norm_claims)
    _build_sheet_reviews(wb, norm_reviews, norm_claims)
    wb.save(output_path)
    return output_path


def main():
    parser = argparse.ArgumentParser(description="리뷰 분석 결과 xlsx 생성")
    parser.add_argument("--claims", required=True, help="all_claims JSON 경로")
    parser.add_argument("--reviews_dir", required=True, help="배치리뷰 폴더 경로")
    parser.add_argument("--output", required=True, help="출력 xlsx 경로")
    args = parser.parse_args()

    with open(args.claims, 'r', encoding='utf-8') as f:
        claims = json.load(f)

    reviews = []
    for fn in sorted(os.listdir(args.reviews_dir)):
        if fn.endswith('.json'):
            with open(os.path.join(args.reviews_dir, fn), 'r', encoding='utf-8') as f:
                reviews.extend(json.load(f))

    out = build_review_xlsx(claims, reviews, args.output)
    print(f"Saved: {out}")
    print(f"  Claims: {len(claims)}, Reviews: {len(reviews)}")


if __name__ == "__main__":
    main()
