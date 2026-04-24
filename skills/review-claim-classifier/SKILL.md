---
name: review-claim-classifier
description: 네이버 스마트스토어/브랜드스토어 리뷰 xlsx(또는 raw JSON)를 입력받아 80건/배치로 병렬 에이전트가 claim 단위 감성·주제·타겟을 분류하고, 4시트 표준 분석 xlsx(집계 / 리뷰분류체계 / Claim상세 / 리뷰상세)를 생성한다. naver-review-scraper 출력과 자사 스마트스토어 다운로드 xlsx 둘 다 입력 가능. TV 거치대/스탠드 카테고리 분류표 내장 — 8대분류(디자인·안정성·편의성·설치조립·품질·배송서비스·가격·기타) × 29소분류 + 4감성(긍정·부정·중립·건의) + 14타겟. "리뷰 분류해줘", "claim 단위 분석", "감성·주제 분석", "리뷰 분석 결과 xlsx", "리뷰 분류체계 분석" 같은 표현에 트리거. 한 달 사용 후기는 reviewType=='AFTER_USE'로 자동 분리.
---

# 리뷰 claim 분류 파이프라인

리뷰를 **claim unit으로 분절 → 4감성 × 8대분류 × 29소분류 × 14타겟 분류 → 4시트 분석 xlsx 생성**까지 자동화한다. naver-review-scraper와 직접 연동된다.

## 실행 순서

### Step 1 — 입력 파일 식별
사용자가 가리키는 xlsx/JSON을 식별:
- **naver-review-scraper 출력**: `output/naver.com/<채널>_<상품번호>/<channel>_<model>_reviews_<TS>.xlsx` (14컬럼)
- **자사 스마트스토어 다운로드**: `리뷰 분석/.rawdata/review_*.xlsx` (스마트스토어 표준 컬럼)
- **raw JSON**: `_raw_merged.json` (naver-review-scraper의 중간 산출물)

각 형식의 컬럼 매핑은 `references/run_workflow.md` 참조.

### Step 2 — 작업 폴더 생성
```
<리뷰 분석 폴더>/<제품명>/
├── 배치리뷰/        batch_NN_reviews_<YYMMDD_YYMMDD>.json
├── 분석결과/        batch_NN_results_<YYMMDD_YYMMDD>.json + all_claims_<TS>.json
├── manifest.json   배치 분할 메타
└── <제품명>_<YYMMDD_YYMMDD>_리뷰분석_결과.xlsx
```

날짜 suffix는 데이터 내 실제 첫/마지막 날짜 (다운로드 날짜 X).

### Step 3 — 80건/배치 분할
1,631건 → 21배치 (20×80 + 1×31). 각 배치 JSON 행 형식:
```json
{
  "review_id": 1, "date": "26.04.23.", "rating": "5",
  "writer": "dndu*****", "option": "제품: SMB86W",
  "content": "...", "is_month_review": true
}
```

**`is_month_review` 판정**: API의 `reviewType` 필드 — `AFTER_USE` → `true`, `NORMAL` → `false`. 본문 키워드 매칭 금지.

### Step 4 — 병렬 에이전트 분류
N개 배치 = N개 `general-purpose` 에이전트, **모두 한 번의 메시지에서 동시 발사** (`run_in_background: true`).

각 에이전트 프롬프트 핵심:
1. `references/classification_guide.md` 전체 Read (요약 금지)
2. 자기 배치 JSON Read
3. 각 review를 claim unit으로 분절·분류
4. 결과 JSON 배열을 자기 출력 경로에 Write
5. "배치 NN 완료: claim N개, 감성 분포 긍/부/중/건 = a/b/c/d" 한 줄 보고

**해석 일관성 절대 규칙** (반드시 박제):
- topic_lv2 전환 시점에서만 claim 분절
- 단순 인사/총평/감사("감사합니다", "추천합니다", "잘 쓰겠습니다")는 별도 claim 만들지 말고 앞뒤 의견에 포함. 다른 평가가 전혀 없을 때만 "기타>전체만족" 1건
- TV 스펙 서술("65인치 LG TV입니다") 같은 사실 서술은 claim 안 만듦
- 건의 vs 독자 대상 발언:
  - "~해주세요/~하면 좋겠다" 회사 요청 → **건의**
  - "두분이서 하세요/조심하세요" 다른 구매자 팁 → 부정 뉘앙스면 **부정**, 아니면 **중립**
- 부정의 부정 = 긍정 ("흔들리지 않아요", "어렵지 않았어요")
- 가격 "비싸지만 잘 샀다" → 부정 1건 (가격부담). 분절하지 않음
- topic_lv1은 8개 정확히: 디자인 / 안정성 / 편의성 / 설치조립 / 품질 / 배송서비스 / 가격 / 기타. 약어/오타 금지
- "한 달 사용 후기" 안에 `[이전리뷰: ...]` 부분은 분석 제외, 본문만

### Step 5 — 검증·통합
모든 배치 완료 후:
1. `all_claims_<TS>.json`으로 병합
2. `expected_ids = set(range(1, total+1))` 와 `covered = set(c['review_id'] for c in all_claims)` 비교 → 누락 review_id 점검
3. **자주 발생하는 형식 오류 자동 패치**: 일부 에이전트가 `sentiment` 필드 자리에 `rating` 값 / `rating` 필드 자리에 sentiment 값을 넣는 케이스. 발견 시 원본 배치에서 별점 복구 후 sentiment 정상 위치로 이동
4. 감성·topic_lv1 분포 출력

(상세 코드: `references/run_workflow.md`의 "Phase E — 검증·통합" 섹션)

### Step 6 — 4시트 xlsx 생성
표준 빌드 스크립트:
```bash
python "<skill_dir>/scripts/build_xlsx.py" \
  --claims 분석결과/all_claims_<TS>.json \
  --reviews_dir 배치리뷰 \
  --output <제품명>_<TS>_리뷰분석_결과.xlsx
```

4시트:
- **집계**: 감성 분포 + 대분류별 감성 + 소분류 TOP 15
- **리뷰분류체계**: 대분류 → 소분류 매트릭스 (필터+행고정)
- **Claim상세**: 모든 claim 행 (감성 색상)
- **리뷰상세**: 원 리뷰 + claim 수

## 4가지 원칙

### 1. 구현 전에 생각하라
입력 파일이 어떤 형식인지(naver-review-scraper 출력 vs 자사 다운로드) 1줄로 사용자에게 확인 후 진행. 배치 수와 예상 시간도 미리 알림.

### 2. 단순함 우선
배치 분할은 **80건/배치 균등 분배** 고정. (검증값 — 100건도 가능하지만 80이 정확도와 속도 균형점)

### 3. 수술적 변경
한 번 생성된 배치 결과 JSON은 절대 덮어쓰지 않음. 재실행 시 다른 timestamp suffix 사용.

### 4. 목표 중심 실행
"잘 분류됐다"는 다음 4가지로 판단:
- (a) 모든 review_id가 빠짐없이 covered
- (b) sentiment·topic_lv1이 정의된 enum에 정확히 일치
- (c) 4시트 xlsx 정상 생성
- (d) 사용자 샘플 확인 OK

## 후속 파이프라인 — PDF 인사이트 리포트 (선택)

이 스킬의 출력 xlsx + `all_claims.json` 기반으로 HTML/CSS 인사이트 리포트 → Playwright PDF 변환 가능. 별도 스킬로 분리 운영. 트리거: "이 분류 결과로 인사이트 리포트 만들어줘".

## 성능 기준값 (검증 측정)

| 리뷰 수 | 배치 | 분류 시간 | 통합·xlsx |
|---------|------|----------|-----------|
| 280 | 4 | ~2분 | <10초 |
| 839 | 11 | ~3분 | <10초 |
| 1,631 | 21 | ~5분 | <10초 |

병렬 에이전트 동시 실행이 핵심. 배치 수가 늘어도 시간은 거의 일정.

## 흔한 실패와 대응

| 증상 | 원인 | 대응 |
|------|------|------|
| 일부 review_id 누락 | 에이전트가 일부 리뷰 스킵 | 누락 review_id만 추출해 단일 에이전트 재실행 |
| sentiment 필드 누락 | rating 자리에 sentiment 값 들어감 | Step 5의 자동 패치 로직 적용 |
| topic_lv1에 "디자인성" 같은 약어 | 에이전트가 정의 무시 | 정규화 매핑 후 재배치 (또는 해당 배치 재실행) |
| xlsx 한글 깨짐 | 환경 인코딩 | `PYTHONIOENCODING=utf-8` 설정 |

## 참조

- `references/classification_guide.md` — ★ 8대분류 / 29소분류 / 4감성 / 14타겟 / 경계 판정 규칙. 분류 전 반드시 전체 Read.
- `references/run_workflow.md` — 단계별 상세 절차 (배치 분할 규칙, 검증 코드, xlsx 사양 포함)
- `scripts/build_xlsx.py` — 4시트 표준 빌더
