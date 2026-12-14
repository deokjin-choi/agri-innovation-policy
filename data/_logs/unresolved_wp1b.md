# WP1b 미해결 항목 (2026-12-09)

형식: 자료명 / 출처 / 확보 실패 이유 / 시도한 방법 / 대체 자료 / 필요한 후속 조치

---

## 1. SPP 논문 OpenAlex 조회
- **출처**: OpenAlex API (`primary_location.source.issn:0302-3427`)
- **확보 실패 이유**: 작업 도중 OpenAlex 일일 호출 한도 소진("Rate limit exceeded … daily_budget")
- **시도한 방법**: 초기 문헌 검증과 검색은 OpenAlex로 수행. 한도 소진 후 재시도했으나 같은 오류
- **대체 자료**: Crossref `journals/0302-3427/works`로 2019–2026년 692건을 전수 조회하고, 키워드 태깅 후 초록을 직접 검토
- **필요한 후속 조치**: 한도가 회복되면 OpenAlex concept/topic 필터로 같은 범위를 재조회해 누락 논문이 있는지 대조(특히 농업·식품, 텍스트·AI 주제)

## 2. NBER working paper PDF (B04, B06, B09, B25, B27)
- **출처**: nber.org (w20889, w26483, w1454, w23276, w30957)
- **확보 실패 이유**: 서버 502/504 응답 반복
- **시도한 방법**: 3회 재시도(시간 간격). B04는 Europe PMC도 시도했으나 403
- **대체 자료**: 초록 수준으로 매트릭스 작성(abstract_only, B09는 metadata_only)
- **필요한 후속 조치**: 브라우저에서 NBER 페이지로 직접 다운로드(합법 OA). 특히 B06(crowding-in 탄력성)과 B09(R&D–특허 시차)는 원문으로 수치를 확인

## 3. 봇 차단으로 받지 못한 OA·저자원고 PDF (B02, B12, B14, B20, B24, B35, B47, B54)
- **출처**: gredos.usal.es(503), Iowa State 리포지토리(직접 PDF 없음), AgEcon Search(202), Sussex SRO·figshare(202), OECD iLibrary(403), MIT Press QSS(403, gold OA), Universidad de León buleria(직접 링크 없음), OUP SPP(403, B54는 OA 표기)
- **확보 실패 이유**: 자동 요청 차단이나 일시 장애. 유료벽 문제가 아님
- **시도한 방법**: Unpaywall이 제시한 OA 위치로 직접 요청. `%PDF` 시그니처 검증 실패
- **대체 자료**: 초록 기반 정리
- **필요한 후속 조치**: 연구자가 브라우저에서 수동 다운로드한 뒤 `literature/pdfs/`에 `Bxx_저자_연도.pdf`로 저장하고 매트릭스 `fulltext_status`를 갱신

## 4. 합법 OA 원문이 없는 핵심 문헌
- **대상**:
  - SPP 경쟁·대표 논문: B43 Mamede 외 2026(**최우선**), B44, B45, B46, B48, B49, B53
  - 방법·이론 문헌: B05 Howell 2017, B11 Myers & Lanahan 2022, B16 Moscona & Sastry 2023, B07 Choi & Lee 2017, B55 Choi & Lee 2023, B10, B21, B36, B01, B03
- **확보 실패 이유**: 출판사 유료. Unpaywall OA 위치 없음. SSRN 등 저자 원고는 자동 다운로드 불가
- **시도한 방법**: Unpaywall, Semantic Scholar openAccessPdf, arXiv 검색
- **대체 자료**: 초록 기반 정리(분석방법 세부는 [미확인]으로 표기)
- **필요한 후속 조치**: 기관 구독으로 원문 확보. 특히 **B43(LLM 분류 방법·검증 여부)**은 차별화 서술에 필수이므로 원문을 정독해야 함. B16, B11의 측정 방식(특허–작물 연결, 기술근접성)도 원문 확인 필요

## 5. 원문·초록 모두 미확인 (metadata_only: B08, B09, B13)
- **출처**: Technovation(B08), IER(B09), Global Food Security(B13)
- **확보 실패 이유**: Crossref·OpenAlex에 초록 없음, OA 없음
- **시도한 방법**: Crossref, Semantic Scholar 초록 조회
- **대체 자료**: 제목 수준 정보만 사용(본문에서 결과 인용하지 않음)
- **필요한 후속 조치**: 기관 구독으로 초록·원문 확인

## 6. KCI 국내 논문 원문 (B18 정진화 외 2008, 추가 국내 문헌)
- **출처**: KCI / 농업경제연구
- **확보 실패 이유**: KCI 원문 다운로드 조건을 확인하지 못해 시도하지 않음
- **시도한 방법**: KCI 서지·초록 확인
- **대체 자료**: 초록 기반
- **필요한 후속 조치**: KCI·RISS에서 원문 확보. 추가로 KISTEP·STEPI·KREI의 **NTIS 성과(특허) 연계 분석 보고서**, 농진청 R&D 성과분석 보고서를 표적 탐색해야 함. 이번 탐색에서는 실재와 서지를 검증한 문헌이 없어 매트릭스에서 제외함

## 7. 서지 세부 미검증
- **B52 Wanzenböck 외 2020**: 권·호(47(4))는 확인. 쪽수는 Crossref에 없음(OUP PDF 경로상 474쪽 시작으로 보이나 [미확인])
- **B53 Chang 2024**: 분석 대상 국가 미확인(대만 추정, [미확인])
- **B22 Lee 외 2020**: 본문의 연구비 단위 표기(예: "USD 210 billion")가 NTIS 그래핀 과제 규모와 맞지 않아 보임. 원 통화·단위 확인 전에는 수치를 인용하지 않음
- **B33 PatentSBERTa**: preprint 버전 수치(정확도 54%, F1 > 66%)를 사용. 출판본(TFSC 2024)과의 차이는 미확인
- **B31 Ludwig 외**: arXiv 버전으로 정독. ARE 2026 출판본과의 차이는 미확인

## 8. 본 연구 설계상 연구자가 결정·확인해야 할 사항
- **NTIS 필드 가용성**: 연구개발단계(기초/응용/개발), 수행주체, 부처, 성과특허 번호 필드의 연도별 가용성 확인(NTIS 담당 WP와 협의)
- **정부과제 연계 특허 식별 방법**: NTIS 성과정보의 특허번호와 KIPRIS의 매칭 가능 여부, KIPRIS의 국가R&D 지원 표기 여부는 [미확인]. Y의 기계적 상관을 분리하는 데 필요함
- **기술목적 코드북 범주와 commodity 체계**: KOSIS 품목과의 정합성 확정
- **gold-standard 표본 규모와 코더 확보**: 전문가 2인 이상 필요
- **대안 저널 aims/scope**: 공식 페이지 미조회(적합도는 게재 사례 기반 추론)
