# Science and Public Policy(SPP) 저널 분석과 포지셔닝 (WP1b, §3.5)

- 작성일: 2026-12-09 · 담당: WP1b
- 표기: **[확인]** 공식 페이지·Crossref 메타데이터·초록에서 직접 확인 / **[추론]** 해석·제안 / **[미확인]** 미검증
- 출처:
  - SPP 공식 페이지: [About](https://academic.oup.com/spp/pages/About), [Author guidelines](https://academic.oup.com/spp/pages/author-guidelines) (2026-12-09 조회)
  - 논문 목록: Crossref REST API `journals/0302-3427/works`
  - 대표 논문 상세: `literature/_parts/matrix_wp1b.csv` B43–B54

> **방법 메모**: 과업 지시는 OpenAlex 사용이었지만, 작업 중 OpenAlex 일일 호출 한도가 소진됐다(→ `data/_logs/unresolved_wp1b.md`). 그래서 같은 범위(2019-01-01 – 2026-12-31)를 Crossref 저널 엔드포인트로 전수 조회했다. Crossref에는 OpenAlex의 concept/topic 태그가 없다. 주제 분류는 제목·초록 키워드 규칙으로 했고, 최종 표의 논문은 초록을 직접 읽고 선별했다.

---

## 1. SPP 개요와 투고 규정 [확인]

| 항목 | 내용 |
|---|---|
| 범위(scope) | "public policies for science, technology and innovation"에 관한 국제 저널. 선진국·개도국의 모든 과학기술 분야를 다룸 |
| 논문 유형 | Articles, Perspective Papers(제목이 "Perspectives:"로 시작, 5쪽 이하, 편집진 검토), Special Sections. Letters to the Editor는 1,000단어 이하 |
| 분량 | Article 8,000–10,000단어. **제목, 초록, 표, 그림, 참고문헌을 모두 포함** |
| 초록 | 150단어 이하, 인용 금지. **"원고가 SPP에 갖는 중요성(importance to Science and Public Policy)"을 분명히 밝혀야 함** |
| 심사 | double-anonymized peer review |
| AI 사용 | AI는 저자가 될 수 없음. 콘텐츠 생성, 코드 작성, **데이터 처리**, 번역 등에 AI를 썼다면 **cover letter와 본문 Methods 또는 Acknowledgements 양쪽에 공개** |
| 데이터 | data availability statement 필수. 데이터·코드 공개를 강하게 권장 |
| 인용 양식 | Oxford HUMSOC |
| 지표(2025) | Impact Factor 2.8, 5-year IF 3.5, CiteScore 5.2, SNIP 1.301, Cited half-life 7.5년. 순위: Public Administration 32/97(IF), Management 228/426 |

**[추론] 본 연구에 대한 함의**
- LLM이 핵심 데이터 처리 수단이므로 AI 사용 공개 의무가 직접 적용된다. 모델, 버전, 프롬프트, 검증 절차를 Methods에 기술하고 cover letter에도 명시해야 한다.
- 참고문헌을 포함해 10,000단어 상한이므로, 코드북·검증표·프롬프트는 온라인 부록(supplementary)으로 돌려야 한다.

## 2. SPP 2019–2026 출판 지형 (Crossref 전수 조회)

- **[확인]** 조회 결과 692건(연도별: 2019 60, 2020 73, 2021 94, 2022 82, 2023 85, 2024 94, 2025 89, 2026 115).
- 키워드 태그(제목+초록, 중복 허용, 오탐 포함 가능): 정부 R&D·보조금 114, 특허·과제 57, 이질성·조절 50, 텍스트·AI·LLM 49, 농업·식품 25, 한국 18.
- **[추론] 관찰된 패턴**
  1. 미션지향·변혁적 혁신정책(directionality) 논의가 SPP의 핵심 의제 중 하나다 [B50][B51][B52]. 하지만 대부분 개념 연구이거나 정성 사례연구다.
  2. 정량 정책평가는 기업 패널 기반 보조금 효과 연구가 주류다(중국·스페인·서발칸 등) [B46][B47]. 조절효과 설계도 흔하다 [B49].
  3. 텍스트·LLM 방법 논문이 2024–2026년에 늘었다 [B43][B44][B54].
  4. **농업·식품 연구는 대부분 정성적이다**(미션 공동창출, 생태계, 데이터 인프라) [B50]. 농업 기술혁신의 방향을 정량 분석한 연구는 드물다.
  5. 한국 연구는 국가R&D 과제 성과 [B49], 전략 R&D [B48], CGE 정책 시뮬레이션, 대학 폐교와 지역혁신 등이 있다.

## 3. 최근 관련 논문 목록 [확인: 서지·초록]

대표 논문(B43–B54, 매트릭스 수록)과 추가 관련 논문이다. 추가 논문은 Crossref 초록으로만 확인했고 매트릭스에는 넣지 않았다.

| # | 제목 | 연도 | DOI | 주제 | 데이터 | 방법 |
|---|---|---|---|---|---|---|
| B43 | Mapping capabilities for Smart Specialisation: an LLM-based approach | 2026 | 10.1093/scipol/scag038 | LLM 기술영역×적용분야 교차 분류 | 포르투갈 특허·논문·R&D 과제 | LLM 분류 + 교차 매핑 |
| B44 | Do scientific research funds support emerging topic research in Chinese humanities and social sciences? | 2024 | 10.1093/scipol/scae001 | 연구기금의 주제 방향 유도 | 중국 국가 연구기금 과제·논문 | LDA |
| B45 | How does policy focus influence scientific research? | 2020 | 10.1093/scipol/scz051 | 표적 공적자금과 연구 방향 | 일본 줄기세포(iPSC) 연구비 | 회귀(세부 미확인) |
| B46 | Multilevel innovation policy mix in China: do local programmes complement national programmes? | 2023 | 10.1093/scipol/scad044 | 국가·지방 정책 보완/대체 | 중국 기업 443개 패널 | 패널 회귀, 혁신단계별 이질성 |
| B47 | Multilevel innovation policy mix: impact of regional, national, and European R&D grants | 2024 | 10.1093/scipol/scad057 | 지원 출처 조합 효과 | 스페인 기업 10,045개 | conditional DiD |
| B48 | Neither isolated nor dependent: Strategic R&D as a pathway to technology sovereignty | 2026 | 10.1093/scipol/scag074 | 한국 소부장 전략 R&D additionality | 한국 MPE 프로그램 | additionality 분석 |
| B49 | Role of professional autonomy and project commitment in the Korean government–funded R&D projects | 2022 | 10.1093/scipol/scab047 | 국가R&D 과제 성과 결정요인 | 한국 정부지원 과제 1,087건 | 회귀 + 조절효과 |
| B50 | Mission cocreation or domination? Explorative and exploitative forces in shaping mission-oriented innovation systems | 2025 | 10.1093/scipol/scae061 | 농업 미션의 정치 | 네덜란드 순환농업 미션 | 정성 사례연구 |
| B51 | The politics of directionality in innovation policy through the lens of policy process frameworks | 2025 | 10.1093/scipol/scae083 | 방향성의 정치 | 개념 | 이론 종합 |
| B52 | A framework for mission-oriented innovation policy: Alternative pathways through the problem–solution space | 2020 | 10.1093/scipol/scaa027 | 미션 유형화 | 개념 | 개념 틀 |
| B53 | Key technology and development of industry–academia collaboration patents derived from the government subsidy program | 2024 | 10.1093/scipol/scae015 | 정부보조 산학협력 특허 | 정부보조 특허(국가 미확인) | 기술 네트워크 분석 |
| B54 | The European Union's use of scientific knowledge in SDG policymaking: a topic model approach | 2026 | 10.1093/scipol/scag032 | 과학–정책 주제 정렬과 시차 | 논문 초록, EU 법률문서 | LDA + beta regression |
| – | R&D and innovation policy in the Western Balkans: Are there additionality effects? | 2019 | 10.1093/scipol/scz036 | input/output/behavioural additionality | 서발칸 6개국 중소기업 | matching(behavioural additionality만 확인) |
| – | The relationship between organizational interdependence and additionality obtained from innovation ecosystem participation | 2019 | 10.1093/scipol/scz002 | 생태계 참여 additionality | 핀란드 혁신기업 473개 | 통계분석(세부 미확인) |
| – | Variation in patent impact by organization type: An investigation of government, university, and corporate patents | 2019 | 10.1093/scipol/scz010 | 출원인 유형별 특허 영향 | 기업·대학·정부기관 특허(국가 미확인) | 피인용·일반성 회귀 |
| – | Does the high-tech enterprise certification policy promote innovation in China? | 2020 | 10.1093/scipol/scaa050 | 인증정책과 혁신 | 중국 상장사 2006–2015 | 정책효과 추정 |
| – | Inter-provincial differences of technical innovation efficiency among farmer professional cooperatives in China | 2020 | 10.1093/scipol/scaa022 | 농업 협동조합 혁신효율 | 중국 31개 성 | 3단계 DEA |
| – | CGE analysis of R&D investment policy considering trade-offs between economic growth and stability | 2021 | 10.1093/scipol/scaa068 | 한국 R&D 투자 거시효과 | 한국 | 동태 CGE(TEMIP) |
| – | Governing varieties of mission-oriented innovation policies: A new typology | 2021 | 10.1093/scipol/scab044 | 미션 유형론 | 개념 | 개념 틀 |
| – | Transformative outcomes: assessing and reorienting experimentation with transformative innovation policy | 2021 | 10.1093/scipol/scab045 | 변혁적 혁신정책 평가 | 4년간 협업 프로그램(초록 일부) | 정성·실험적 평가 |
| – | How policies emerge and interact with each other? A bibliometric analysis of policies in China | 2022 | 10.1093/scipol/scab091 | 정책문서 진화 | 중국 혁신·창업 정책문서 | 인용 네트워크 + NLP |
| – | The spatial distribution of public support for AI research | 2022 | 10.1093/scipol/scac008 | SBIR AI 과제 분포 | 미국 SBIR Phase II(FY2020) | 공간 분포 분석 |
| – | Is renewable energy more favorable to diversity than conventional energy sources on R&D performance? | 2022 | 10.1093/scipol/scac016 | 공공 에너지 R&D 성과 | 한국 공공 R&D 과제 538건 | 인력 다양성–성과 분석(세부 미확인) |
| – | An assessment of the US SBIR program: A study of project failure | 2022 | 10.1093/scipol/scac049 | 과제 실패율 | NRC SBIR 과제 자료 | 과제 단위 분석 |
| – | Environmental policy and R&D productivity: A case study from the Korean Emissions Trading Scheme | 2022 | 10.1093/scipol/scac053 | 환경규제와 R&D 생산성 | 한국 ETS 참여 제조업 | 총요소 R&D 생산성 |
| – | Mission-oriented innovation policy as a hybridisation process: the case of transforming a national fertilising system | 2023 | 10.1093/scipol/scad004 | 비료(영양소 순환) 미션 | 핀란드 사례 | 정성 사례연구 |
| – | Exploring indicators for monitoring sociotechnical system transitions through portfolio networks | 2023 | 10.1093/scipol/scad015 | 과제 포트폴리오 모니터링 | EIT Climate-KIC 식품시스템 과제 | 사회연결망 분석 |
| – | Government subsidies, private R&D, and global value chains position: the moderating role of task complexity | 2023 | 10.1093/scipol/scad042 | 보조금 효과의 조절변수 | 중국 지역 자료 2005–2016 | 패널 + 조절효과 |
| – | Diversity and directionality: friends or foes in sustainability transitions? | 2024 | 10.1093/scipol/scae044 | 방향성과 다양성(1차·2차 방향성) | 바헤닝언 대체단백질 생태계 | 정성 단일사례 |
| – | The study of policy coordination: an approach to integrate expert assessment with automated content analysis | 2024 | 10.1093/scipol/scae074 | 정책목표 의미 정렬 지표 | 정책문서 | 자동 텍스트 분석 + 전문가 검증 |
| – | The evolution of Industry 4.0 capacities across regions in EU research programmes | 2024 | 10.1093/scipol/scae077 | EU 과제와 지역 기술다각화 | EU FP 과제 14년 | 지역 다각화 분석(세부 미확인) |
| – | The impact of winning funding on researcher productivity, results from a randomized trial | 2024 | 10.1093/scipol/scae045 | 연구비 효과 RCT | 뉴질랜드 추첨 연구비 88명 | 무작위 실험(효과 불명확) |
| – | University closures and declining regional innovation: evidence from South Korea | 2025 | 10.1093/scipol/scaf017 | 대학 폐교와 지역혁신 | 한국 2011–2021 | 2단계 DiD(지재권 등록 16% 감소) |
| – | Shaping food innovation ecosystems: roles and activities of a focal actor | 2025 | 10.1093/scipol/scaf060 | 식품 혁신생태계 | EIT Food | 다중방법 사례연구 |
| – | Why do researchers change their research directions? Evidence from biomedical scientists | 2025 | 10.1093/scipol/scaf063 | 연구 방향 전환 | 생의학 연구자 인터뷰 | 정성 |
| – | Machinery industry as a digital catalyst: evaluating R&D portfolios and trade-offs using a CGE-based analysis | 2026 | 10.1093/scipol/scaf096 | 한국 R&D 포트폴리오 재배분 | 한국 2019–2030 | 동태 CGE(TEMIP) |
| – | How Brazil's Scientific Development Fund affects researcher productivity | 2026 | 10.1093/scipol/scag029 | 공적 연구기금 효과 | 브라질 1995–2016 | DiD |
| – | Generative AI in public administration: evaluating a fine-tuned large language model for policy briefing notes | 2026 | 10.1093/scipol/scag026 | 행정 분야 LLM 평가 | 캐나다 정책 브리핑 | fine-tuned LLM 평가 |

## 4. 대표 논문 12편 분석 [확인: 초록, 일부 원문 / 추론: 시사점]

원문을 읽은 논문은 B50, B51, B52이고 나머지는 초록 수준이다. 원문을 읽지 못한 논문의 분석방법 세부는 확인하지 못했다.

| 구분 | 논문 | 이론·방법·정책 기여 구성 | 본 연구에 주는 시사점 [추론] |
|---|---|---|---|
| 방법론 경쟁 | B43 Mamede 외 | 방법(LLM) + 정책(스마트 전문화) | 공통분류 아이디어가 이미 SPP에 게재됨. 본 연구는 이를 **설명 모형·조절효과·측정오차 보정**으로 확장해야 차별화 가능 |
| 방향성 정량 | B44 Xiang, B45 Kishi | 기금 설계가 연구 방향을 바꾼다는 정량 근거 | "정책이 방향을 바꾼다"는 주장을 과학 → 기술(특허)로 확장하는 연결고리 |
| 정책 혼합·조절 | B46 Shi 외, B47 Acebo 외, B49 Baek & Lee | 지원 출처·강도·과제 특성을 조절변수로 둔 계량 분석 | SPP 심사자에게 익숙한 조절효과 설계. M의 출처·단계별 분해와 연결 |
| 한국 전략 R&D | B48 Yu 외 | 일반 R&D와 구분되는 전략 프로그램의 고유 효과 | 한국 사례의 SPP 수용성 확인. 농업 R&D도 "전략적 방향 부여"로 프레이밍 가능 |
| 방향성 이론 | B51 de Graaff 외, B52 Wanzenböck 외 | 방향 부여와 시스템적 방향성의 구분, 미션 유형 | 본 연구의 X(시스템적 방향) × M(정책 방향) 구조를 이 개념 틀에 연결하면 이론 기여가 분명해짐 |
| 농업 미션 | B50 Klerkx 외 | 농업 미션이 기존 경로 세력에 지배되는 정성 근거 | β3가 약하거나 음(-)일 때 "포획" 해석의 이론적 근거 |
| 텍스트·시차 | B54 Hemmes 외 | 토픽모델 + 시차별 정렬 회귀 | 텍스트 기반 측정과 시차 정렬 분석이 SPP에 수용됨 |
| 특허·정부보조 | B53 Chang | 정부보조 특허의 기술 네트워크 | 정부지원 특허를 별도 집단으로 분석하는 선례 |

**공통적으로 관찰되는 성공 요인 [추론]**
1. 정책 질문이 분명하다(어떤 정책 수단이 무엇을 바꾸는가).
2. 이론 틀(미션·방향성·정책혼합)에 명시적으로 기여한다.
3. 한국·중국 등 단일국 사례도 정책 함의를 일반화해 제시하면 수용된다.

## 5. 경쟁·유사 연구

| 경쟁 강도 | 연구 | 겹치는 부분 | 본 연구의 차별점 [추론] |
|---|---|---|---|
| **높음** | B43 Mamede 외(SPP 2026) | LLM으로 특허·과제를 같은 분류체계에 배치 | 요소제약 유도혁신 이론, commodity × 목적 패널, 정부 R&D 조절효과, 검증표본 기반 측정오차 보정 |
| 높음(SPP 밖) | B16 Moscona & Sastry(QJE 2023) | 작물별 유도혁신, 특허·품종 측정 | 기후가 아니라 노동·토지·자본 제약을 다루고, 정부 R&D의 조절 역할을 분석. 한국 자료 |
| 높음(SPP 밖) | B42 Garg 외(LSE CEP 2026) | LLM으로 혁신 방향(노동절약/보완, 녹색) 라벨링 | 농업 특화, 정부 과제 포트폴리오를 같은 체계로 측정 |
| 중간 | B44, B45, B54 | 정책 → 연구 방향, 텍스트, 시차 | 과학이 아닌 기술(특허)과 민간 혁신 방향 |
| 중간 | B48, B49, B55(EINT) | 한국 국가R&D 성과·additionality | 과제·기업 단위가 아니라 영역(셀) 단위 방향 분석 |
| 낮음 | B17 KREI | 한국 농업 R&D 과제 성과 | 과제 내부 성과가 아니라 전체 특허 방향 |

## 6. 포지셔닝 제안 [추론]

1. **SPP용 핵심 질문(안)**: "구조변화가 유도하는 농업 기술혁신의 방향을 정부 R&D 포트폴리오의 방향이 증폭하는가, 아니면 상쇄하는가?" 미션·방향성 논의 [B19][B51][B52]에 **정량적 정렬(alignment) 검정**을 제공하는 논문으로 위치시킨다.
2. **기여 서술의 세 축**
   - (i) 이론: 유도혁신(시장 신호)과 방향성 정책(정책 신호)의 상호작용.
   - (ii) 방법: 특허와 국가R&D 과제를 같은 LLM 코드북으로 분류하고, 검증표본으로 측정오차를 보정 [B30][B38]. [B43]보다 한 단계 나아간 추론 설계다.
   - (iii) 정책: 한국 농업 R&D의 방향 설정 역량과 연구단계·수행주체별 설계 함의.
3. **초록(150단어)**: 마지막 문장에 SPP 중요성을 명시한다(지시사항). 예: "... informs how directional R&D policy can be aligned with structural change in agriculture."
4. **분량 배분(10,000단어 상한, 참고문헌 포함) 예시**: 서론 1,100 / 이론·문헌 1,500 / 데이터·LLM 분류·검증 1,800 / 실증전략 900 / 결과 1,900 / 논의·정책함의 1,200 / 참고문헌 약 1,400. 코드북·프롬프트·검증표·강건성은 부록으로 돌린다.
5. **리스크**:
   - 심사자가 [B43]과의 차별성을 물을 가능성이 높다. 서론과 문헌 절에서 명시적으로 비교해야 한다.
   - AI 사용 공개 의무가 있다.
   - 농업 정책 독자보다 STI 정책 독자를 겨냥해 프레이밍해야 한다.

## 7. 대안 저널 비교

각 저널의 공식 aims/scope 페이지는 이번 작업에서 조회하지 못했다. 적합도는 아래의 Crossref 확인 게재 사례에 근거한 **[추론]**이다.

| 저널 | Crossref로 확인한 관련 게재 사례 [확인] | 적합도·고려사항 [추론] |
|---|---|---|
| Research Policy | Choi & Lee 2017 [B07]; Schot & Steinmueller 2018 [B20]; Weber & Rohracher 2012 [B21]; Arts 외 2021 [B34]; Dimos & Pugh 2016 [B03] | 이론·방법 기여가 크면 최상위 선택지. 진입장벽이 높고 농업 특화성은 약점일 수 있음 |
| Technological Forecasting and Social Change | Bekamiri 외 2024 [B33] | 텍스트·특허 방법론 비중을 키우면 적합. 정책 기여 서술은 상대적으로 덜 요구될 가능성 |
| Economics of Innovation and New Technology | Choi & Lee 2023 [B55]; Antonelli, Orsatti & Pialli 2025, "The capital saving, intangible, and skill intensive direction of technological change in Europe" (10.1080/10438599.2025.2540409) | 기술변화의 *방향*과 계량 분석에 친화적. 유도혁신 이론 강조 시 적합 |
| Food Policy | Ragasa, Spielman & Lynam 2025, "Agricultural innovation frames, policies, and instruments: evolution, lessons, and future research" (10.1016/j.foodpol.2025.103008) | 농업 혁신정책 독자층. 농업경제 계량 관례(식별 전략)에 대한 요구가 높을 가능성 |
| Agricultural Systems | Kok & Klerkx 2023, "Addressing the politics of mission-oriented agricultural innovation systems" (10.1016/j.agsy.2023.103747); Stræte 외 2022, "Critical support for different stages of innovation in agriculture: What, when, how?" (10.1016/j.agsy.2022.103526) | 농업 혁신체계·미션 논의와 직접 연결. 계량 특허 분석은 상대적으로 드묾 |

**권고 [추론]**: 1순위는 SPP다. 정책 방향성 논의, 한국 R&D 사례, 텍스트·LLM 방법이 모두 최근 게재 흐름과 맞는다. 방법론 비중이 커지면 TFSC, 유도혁신·기술변화 방향 이론을 앞세우면 EINT, 농업정책 독자를 겨냥하면 Food Policy를 대안으로 둔다.
