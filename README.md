# review-claim-classifier

리뷰 xlsx(또는 raw JSON)를 입력받아 **80건/배치 병렬 에이전트가 claim 단위 감성·주제·타겟 분류**를 수행하고, **4시트 표준 분석 xlsx**(집계 / 리뷰분류체계 / Claim상세 / 리뷰상세)를 생성하는 Claude Code 스킬.

- ✅ naver-review-scraper 출력 + 자사 스마트스토어 다운로드 xlsx 둘 다 입력 가능
- ✅ 80건/배치 균등 분배 → N개 배치 = N개 에이전트 동시 발사 (1,631건 ~5분)
- ✅ 8대분류 × 29소분류 × 4감성 × 14타겟 — TV 거치대/스탠드 카테고리 분류표 내장
- ✅ 한 달 사용 후기는 `reviewType=='AFTER_USE'`로 자동 분리
- ✅ 자주 발생하는 형식 오류(sentiment-rating 스왑) 자동 패치
- ✅ 4시트 xlsx: 집계 + 리뷰분류체계(필터+행고정) + Claim상세(감성색상) + 리뷰상세

---

## 설치

### 사전 요건 (한 번만)

PC에 없는 것만 다운받아 설치한 뒤 **PC를 한 번 재시작**해주세요.

| 도구 | 다운로드 | 설치 시 주의 |
|------|----------|-------------|
| **Node.js (LTS)** | https://nodejs.org | 기본 옵션 |
| **Python 3.x** | https://python.org/downloads/ | ⚠ 첫 화면 **"Add python.exe to PATH" 반드시 체크**. Microsoft Store의 Python은 사용 금지 |
| **git** | https://git-scm.com | Windows는 Git for Windows |

#### 🪟 Windows 사용자 추가 1단계

PowerShell을 **관리자 권한**으로 한 번만 열어:
```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

> 이미 [naver-review-scraper](https://github.com/chanjupark-951019/naver-review-scraper) 설치하신 분은 사전 요건 모두 끝난 상태입니다. 바로 다음 단계로.

---

### 설치 — Claude Code 채팅창에 그대로 붙여넣기

> ⚠ **터미널 직접 만지지 마세요.** Claude Code 채팅창에 아래 박스를 통째로 복사해서 붙여넣고 Enter.
>
> 💡 설치 도중 승인 팝업이 5~7번 뜹니다. 모두 **허용**.

```
이 GitHub 스킬을 ~/.claude/skills/ 에 설치해줘:
https://github.com/chanjupark-951019/review-claim-classifier

다음 순서로 진행해줘. 각 단계 끝마다 어디까지 끝났는지 한 줄 보고만 하고, 코드 분석/테스트/검증 같은 부가 작업은 일절 하지 마.

1. 사전 점검: node --version, npm --version, git --version 출력. python은 `python --version` 시도, 응답 없거나 Windows Store alias이면 `python3 --version`도 시도. 둘 다 실패면 사용자에게 "python.org에서 받고 Add to PATH 체크 후 PC 재시작" 안내 후 즉시 중단. node/git 중 없는 것도 같은 방식.

2. python -m pip install openpyxl 실행 (`pip` 직접 호출보다 안전).

3. git clone https://github.com/chanjupark-951019/review-claim-classifier 임시 폴더(OS 표준 temp)에 받은 뒤, skills/review-claim-classifier 폴더만 ~/.claude/skills/ 안으로 복사. 기존에 같은 이름 폴더 있으면 먼저 삭제. 임시 폴더 정리.

4. 완료. 사용자에게 정확히 다음 두 줄 안내:
   - "Claude Code를 한 번 종료했다가 다시 열어주세요. (Desktop은 트레이→Quit / VSCode는 Ctrl+Shift+P → 'Developer: Reload Window' / CLI는 새 터미널)"
   - "재시작 후 채팅창에 '이 리뷰 xlsx 분류해줘 — <파일 경로>' 형태로 입력하시면 됩니다."

주의:
- /plugin 명령은 이 환경에서 안 됨. 사용 금지.
- 다른 에이전트 설정·MCP·hooks는 전혀 건드리지 마.
- 단계별 결과만 짧게 한 줄 보고.
- bash/powershell 명령 실행 시 사용자 승인이 필요하면 그냥 진행하고, 거부되면 다음 단계로 넘기지 말고 사용자에게 "허용 클릭이 필요합니다"만 한 줄 안내.
- 사용자명/경로에 한글이나 공백이 있어도 따옴표로 감싸서 처리.
```

설치 끝나면 Claude가 재시작 안내를 줍니다. 그대로 따라주세요.

---

## 사용법

설치 후 Claude Code 채팅창에 자연어로:

```
이 리뷰 xlsx 분류해줘 —
C:\Users\<나>\OneDrive\Desktop\리뷰분석\엣지월_TV스탠드_reviews_20260423.xlsx
```

또는 naver-review-scraper로 막 수집한 직후라면:

```
방금 수집한 리뷰 분류·분석해서 4시트 엑셀로 만들어줘
```

자동으로:
1. 입력 형식 식별 (naver-review-scraper 출력 vs 자사 스마트스토어 다운로드)
2. 작업 폴더 생성 (`<리뷰 분석 폴더>/<제품명>/`)
3. 80건/배치 균등 분할 → batch_NN_reviews_*.json 저장
4. N개 병렬 에이전트 동시 발사 (각자 classification_guide.md 전체 Read 후 claim 분류)
5. 통합 + 자동 패치 (sentiment 누락 등) + all_claims_*.json 저장
6. 4시트 xlsx 생성

소요 시간: 1,000건 기준 약 5분 (병렬 에이전트 동시 실행).

---

## 분류 체계 (요약)

전체 정의는 `skills/review-claim-classifier/references/classification_guide.md` 참조.

**4감성**: 긍정 · 부정 · 중립 · 건의 (회사 대상 개선 요청만 건의, 다른 구매자 대상 팁은 부정/중립으로 구분)

**8대분류 × 29소분류**:
- 디자인 → 외관디자인 / 인테리어효과 / 색상·마감 / 슬림디자인 / 공간활용
- 안정성 → 안정성 / 흔들림
- 편의성 → 벽밀착 / 벽손상없음 / 선정리 / 이동성 / 호환성 / 각도조절 / 높이조절
- 설치조립 → 조립난이도 / 조립방식 / 설명서
- 품질 → 마감품질 / 내구성 / 부품품질
- 배송서비스 → 배송만족 / 포장만족 / CS만족
- 가격 → 가성비만족 / 가격부담
- 기타 → 전체만족 / 전체불만 / 구매배경 / 기타의견

**14타겟**: 제품전체 / 프레임 / 바퀴 / 브라켓 / 나사·볼트 / 설명서 / 포장재 / 도장면 / 케이블홀더 / 배송 / 고객센터 / 선반 / 베이스 / 기둥

> 다른 카테고리(화장품·의류 등)에 적용하려면 `references/classification_guide.md`만 교체.

---

## 트러블슈팅

### "사전 점검 실패"
node/python/git 중 하나가 없거나 PC 재시작 안 함. 재부팅 후 프롬프트 다시 입력.

### 일부 review_id가 "누락"으로 보고됨
1~2개라면 단일 에이전트로 누락 ID만 재분류 요청. 많이 누락되면 해당 배치 전체 재실행.

### sentiment 필드 누락 (rating 자리에 sentiment 값 들어감)
스킬 내 자동 패치 로직이 처리. 만약 통과되었으면 사용자에게 "X건 자동 패치"로 보고됨.

### topic_lv1에 정의되지 않은 값(약어/오타) 등장
정규화 매핑 후 재집계. 빈도 높으면 해당 배치 재실행 권장.

### xlsx 한글 깨짐
`PYTHONIOENCODING=utf-8` 환경변수 설정 (Windows: setx 사용 후 새 셸).

### 캡차/로그인은 이 스킬 영역 아님
리뷰 수집 단계의 [naver-review-scraper](https://github.com/chanjupark-951019/naver-review-scraper) 책임.

---

## 후속: PDF 인사이트 리포트

이 스킬 출력 xlsx + `all_claims.json`을 기반으로 HTML/CSS 인사이트 리포트 → Playwright PDF 변환이 가능합니다. 채팅창에:

```
이 분류 결과로 인사이트 리포트 PDF 만들어줘 —
<all_claims_*.json 경로>
```

리포트는 케이스별 디자인이 다양해 별도 스킬로 분리 운영합니다.

---

## 무엇이 들어있나

```
.claude-plugin/plugin.json
README.md
skills/review-claim-classifier/
├── SKILL.md                          # 메인 스킬 정의 (Claude가 자동 로드)
├── references/
│   ├── classification_guide.md       # ★ 8대분류·29소분류·4감성·14타겟·경계 판정
│   └── run_workflow.md               # 단계별 절차 (배치 분할·검증 코드·xlsx 사양)
└── scripts/
    └── build_xlsx.py                 # 4시트 표준 빌더
```

## 업데이트·제거

- **업데이트**: 위 설치 프롬프트 다시 입력 → 최신 버전 덮어씀.
- **제거**: Claude한테 "`~/.claude/skills/review-claim-classifier` 폴더 삭제해줘".

## 라이선스
MIT
