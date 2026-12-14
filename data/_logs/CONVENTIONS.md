# 자료 수집 공통 규약 (Collection Conventions)

모든 Work Package(WP)가 따르는 규칙. 작업 기준일: 2026-12-09.

## 1. 저장 위치

| 대상 | 위치 | git |
|------|------|-----|
| 원본 데이터 (CSV/XLSX/API 응답) | `data/<area>/raw/` | 제외 (로컬 보관) |
| NTIS 파일럿 데이터 | `data/ntis/pilot/` | 제외 |
| 논문 원문 PDF | `literature/pdfs/` | 제외 |
| 정책 문서 원문 | `references/policy_docs/` | 제외 (README만 추적) |
| 메타데이터 CSV, 보고서 MD | 각 WP 산출물 경로 | 추적 |
| 수집 스크립트 | `scripts/` | 추적 |

파이썬: `/Users/gisadomars/Research/agri-innovation-policy/.venv/bin/python` (requests, pandas, openpyxl, xlrd, pdfplumber, pypdf, beautifulsoup4, lxml 설치됨).

## 2. 수집 상태 (status)

| 값 | 의미 |
|----|------|
| `Collected` | 실제 다운로드 및 내용 확인 완료 |
| `Partially collected` | 일부 연도 또는 일부 항목만 확보 |
| `Identified` | 자료의 존재와 출처만 확인 |
| `Access restricted` | 로그인, 승인, 인증키 등의 제약 |
| `Unavailable` | 대체 경로를 탐색했으나 확보하지 못함 |
| `Not verified` | 자료의 존재 또는 제공 범위를 확인하지 못함 |

상태마다 `status_reason`에 판단 근거를 적는다.

## 3. WP별 로그 파일 (병렬 작업 충돌 방지)

각 WP는 자기 파일에만 쓴다. 최종 단계에서 `data/collection_log.csv`, `data/unresolved_items.md`로 병합한다.

- `data/_logs/collection_log_<wp>.csv`
- `data/_logs/unresolved_<wp>.md`

`collection_log_<wp>.csv` 열 (UTF-8, 헤더 포함):

```
item_id,wp,title,source_org,url,access_method,status,status_reason,local_path,format,coverage_period,license_terms,collected_date,notes
```

`unresolved_<wp>.md` 항목 형식: 자료명 / 출처 / 확보 실패 이유 / 시도한 방법 / 대체 자료 / 필요한 후속 조치(연구자가 할 일).

## 4. 금지·주의 사항

1. 논문, DOI, 통계, URL, 수치를 임의로 생성하지 않는다. 확인하지 못했으면 `Not verified`.
2. 로그인·인증키·기관 승인·유료 구독이 필요한 경우 우회하지 않는다. 필요한 절차를 기록하고 다음 작업으로 넘어간다.
3. 확인된 사실 / 추론 / 미확인 사항을 문서에서 구분한다 (예: **[확인]**, **[추론]**, **[미확인]**).
4. 연구자 개인정보, 인증정보, 재배포 제한 자료, 저작권 원문은 git 추적 경로에 두지 않는다.
5. 문서는 한국어 기본, 주요 학술 용어·변수명은 영어 병기.
6. 전체 특허 수집, 전체 NTIS LLM 분류, 본격 회귀분석은 하지 않는다 (설계 확정 전).
