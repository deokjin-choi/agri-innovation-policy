# WP1a 미해결 항목 (unresolved)

- 작성일: 2026-12-09 · 관련 파일: `literature/_parts/matrix_wp1a.csv`, `data/_logs/collection_log_wp1a.csv`
- 원칙: 유료 원문은 우회하지 않았다. 비공식 사본(강의자료에 게시된 JSTOR PDF 등)은 사용하지 않았다.

---

## 1. Burmeister (1987) [A04] — 한국 사례 핵심 문헌
- **자료명**: The South Korean Green Revolution: Induced or Directed Innovation? *Economic Development and Cultural Change* 35(4):767–790, doi:10.1086/451621
- **출처**: University of Chicago Press (유료)
- **확보 실패 이유**: 합법적 OA 사본을 찾지 못했다. 초록도 Crossref에 등록되어 있지 않다.
- **시도한 방법**: OpenAlex OA 위치 조회, 웹 검색, 동일 저자 1988년 단행본 공개 미리보기(목차) 열람.
- **대체 자료**: Burmeister (1988), *Research, Realpolitik, and Development in Korea* (Westview). 목차만 확인했다.
- **필요한 후속 조치**: 소속기관 구독(JSTOR/UChicago)으로 원문을 확보한다. 이후 유발혁신 대 국가주도(directed) 판단 근거, 변수, 자료를 매트릭스에 보완하고 fulltext_status를 갱신한다.

## 2. 고전 유료 문헌 — metadata_only / abstract_only
- **자료명**:
  - Ruttan (1977) [A03], Food Policy
  - Lin (1991) [A05], EDCC
  - Olmstead & Rhode (1993) [A06], JPE
  - Ruttan (1997) [A07], EJ
- **출처**: Elsevier, UChicago Press, Wiley/OUP (모두 유료)
- **확보 실패 이유**: 합법적 OA 사본이 없다.
- **시도한 방법**: OpenAlex OA 위치 조회, 웹 검색.
- **대체 자료**:
  - [A06]은 초록 수준으로만 반영했다.
  - [A03]과 [A05]는 서지만 반영했다.
  - Hayami–Ruttan 계열은 AgEcon 원고판을 활용했다.
- **필요한 후속 조치**: 기관 구독으로 원문을 확인한다. 특히 [A06]의 주·지역 변수 정의와 [A05]의 요소부존 측정 방식을 X 비교표(`literature/induced_innovation_review.md` 3절)에 추가해야 한다.

## 3. AgEcon Search 원고판 PDF — Hayami & Ruttan [A01], Binswanger [A02]
- **자료명**:
  - Staff Paper 14172 (doi:10.22004/ag.econ.14172)
  - Staff Paper P74-3 (doi:10.22004/ag.econ.14152)
- **출처**: AgEcon Search (University of Minnesota)
- **확보 실패 이유**: PDF를 요청하면 HTTP 202 봇 확인(challenge) 페이지가 반환되었다.
- **시도한 방법**: requests로 직접 요청했다. 웹 조회 도구로 본문 텍스트를 열람하는 데는 성공했다.
- **대체 자료**: 웹 조회로 얻은 텍스트. 매트릭스에서는 full_text_read로 처리했다.
- **필요한 후속 조치**: 브라우저에서 수동으로 다운로드해 `literature/pdfs/A01_Hayami_1970.pdf`와 `A02_Binswanger_1974.pdf`로 저장한다. 저장 후 collection log의 status를 Collected로 갱신한다.

## 4. NBER·MIT 서버 오류 — Clemens et al. [A14], Acemoglu 2002 [A16], Acemoglu 2010 [A17], Griliches [A25]
- **자료명**: NBER w23125, w8287, w14809, w3301; MIT DSpace hdl 1721.1/61785
- **출처**: NBER, MIT DSpace
- **확보 실패 이유**: NBER에서 502/504 오류가 반복되었고, DSpace에서는 429(요청 제한)가 발생했다.
- **시도한 방법**: 서로 다른 시간대에 2–3회 재시도했다. PMC와 Europe PMC 경로(Clemens)도 시도했으나 403이었다.
- **대체 자료**:
  - [A14], [A16], [A17]: 웹 조회로 본문 텍스트를 열람했다.
  - [A25]: 초록만 반영했다.
- **필요한 후속 조치**: 시간을 두고 NBER에서 재다운로드한다. Griliches [A25]는 원문을 확보한 뒤 특허지표 한계 서술을 본문 근거로 보강하고 fulltext_status를 갱신한다.

## 5. Liu & Shumway (2009) [A08] 저자 원고
- **자료명**: Induced Innovation in U.S. Agriculture, AJAE 91(1), doi:10.1111/j.1467-8276.2008.01165.x
- **출처**: WSU 저자 페이지(기존 URL)
- **확보 실패 이유**: URL이 PDF 대신 HTML을 반환했다(이전되었거나 삭제된 것으로 추정).
- **시도한 방법**: 직접 요청.
- **대체 자료**: 초록.
- **필요한 후속 조치**: 기관 구독으로 원문을 확인하거나 WSU 리포지토리를 다시 검색한다.

## 6. 유영봉 (2003) — 서지 검증 실패, 매트릭스 제외
- **자료명**: 한국농업의 성장과 기술변화의 특성: 1951–2000, 『농업경제연구』 44(2)
- **출처**: papersearch.net(집계 사이트), 인용 목록
- **확보 실패 이유**: DOI가 없고 Crossref/OpenAlex 레코드를 찾지 못했다. OpenAlex는 일일 할당량을 소진했다. KCI와 RISS 상세 레코드에도 접근하지 못했다.
- **시도한 방법**: 웹 검색(KCI·RISS 키워드).
- **대체 자료**: 매트릭스의 한국 사례는 Shim (2007) [A10], Kim (2009) [A11], 남경수 외 (2021) [A09]로 구성했다.
- **필요한 후속 조치**: KCI(kci.go.kr) 또는 한국농업경제학회에서 서지를 확인한다. 확인되면 매트릭스에 추가할 것을 권장한다. 초록상 1951–2000년 한국 농업의 BC→M 전환과 Hayami–Ruttan 부합을 다루므로 3.1절의 핵심 한국 근거가 된다.

## 7. 한국어 문헌 체계 검색(KCI/RISS/KREI) 미완료
- **자료명**: '유발적 기술혁신', '기술변화 편향', '농업 기계화 노동력', '농업 특허 기술분류' 관련 한국어 학술논문
- **출처**: KCI, RISS, KREI 리포지토리
- **확보 실패 이유**: OpenAlex API 일일 할당량을 소진했다(retry-after 약 60,000초). KCI 검색 결과 페이지는 자동 조회가 제한되었다.
- **시도한 방법**: 웹 검색, KREI 리포지토리 직접 조회([A09], [A10] 확보).
- **대체 자료**: 없음.
- **필요한 후속 조치**: KCI 상세검색으로 위 키워드를 검색하고, 국내 학술지(농업경제연구, 농촌경제, 기술혁신연구, 기술혁신학회지)의 농업 특허 분석 논문을 3–5편 추가 검증한다.

## 8. 워킹페이퍼·원고판과 출판본의 차이
- **자료명**:
  - Moscona & Sastry [A23]: 2022년 원고
  - Mann & Püttmann [A27]: 2020년 DIW판
  - Montobbio et al. [A28]: IZA DP판
  - Acemoglu & Restrepo [A21]: 2021년 원고
  - Popp [A18]: NBER WP 및 KU WP판
- **출처**: 저자 및 기관 사이트
- **확보 실패 이유**: 출판본은 유료이다(A22는 CC BY-NC 출판본 확보).
- **시도한 방법**: OA 버전을 확보했다.
- **대체 자료**: 원고판 수치(매트릭스 key_findings).
- **필요한 후속 조치**: 논문에 인용하기 전에 출판본으로 핵심 수치를 대조한다. 대상 수치는 [A15]의 3.3%, [A18]의 0.354와 3.71년, [A21]의 1.6대, [A23]의 20%와 13%, [A27]의 23%→59%, [A28]의 1,276건이다.

## 9. Popp (2002) [A18] PDF 텍스트층 판독 불가
- **자료명**: NBER w8284 PDF
- **출처**: NBER
- **확보 실패 이유**: 파일은 저장했으나 pypdf와 pdfplumber 모두 텍스트를 추출하지 못했다(인코딩 손상).
- **시도한 방법**: pypdf, pdfplumber.
- **대체 자료**: KU 워킹페이퍼판 텍스트(기술군 특허 비율을 종속변수로 한 정의 확인)와 NBER 요약.
- **필요한 후속 조치**: 필요하면 OCR로 텍스트를 추출하거나 AER 출판본을 기관 구독으로 확인한다.
