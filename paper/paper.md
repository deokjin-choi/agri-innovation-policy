# 농업의 구조적 변화와 기술혁신의 방향성: 정부 R&D 정책의 조절효과

**Structural Changes in Agriculture and the Direction of Technological Innovation: The Moderating Role of Government R&D Policy**

> 전체 논문을 이 파일에서 작성·열람합니다. 그림은 [`figures/`](figures/)에 두고 아래에서 링크로 삽입합니다.  
> 연구계획서: [`../references/agricultural_innovation_RP_final.md`](../references/agricultural_innovation_RP_final.md)

## 초록

(작성 예정)

## 1. 서론

유도혁신이론에 따르면 생산요소의 상대적 희소성과 가격 변화는 기술혁신의 방향에 영향을 미친다. 그러나 한 국가 안에서도 동일한 농업의 구조적 변화에 대한 기술혁신의 반응은 품목별로 다르게 나타날 수 있다.

본 연구는 한국을 대상으로 농업의 생산요소 제약 변화가 기술혁신의 방향에 미치는 영향을 분석하고, 정부 R&D 정책이 이러한 관계를 강화하거나 약화하는지 실증적으로 검증한다. 정책은 수립된 뒤 연구과제로 구체화되어 집행되므로, 그 집행 결과가 기록된 NTIS 과제 데이터로 정책을 측정한다.

<!-- 예시:
![그림 1. 연구 모형](figures/fig01_model.png)
**그림 1.** 연구 모형
-->

## 2. 선행연구 및 이론적 배경

(작성 예정 — `literature/` 요약과 연동)

주요 앵커 문헌:

- Induced Innovation and Agricultural Development (Food Policy, 1977)
- Induced Innovation in American Agriculture: A Reconsideration (JPE, 1993)
- Induced Automation Innovation: Evidence from Firm-Level Patent Data (JPE, 2025)

## 3. 연구 질문 및 가설

- **RQ1.** 농업의 생산요소 제약 변화는 기술혁신의 방향에 어떠한 영향을 미치는가?
- **RQ2.** 생산요소 제약 변화에 대한 기술혁신의 반응은 품목별·기술 목적별로 어떠한 차이를 보이는가?
- **RQ3.** 정부의 농업 R&D 정책(NTIS 과제로 집행된 투자)은 생산요소 제약 변화에 대한 기술혁신의 반응을 강화하는가?

## 4. 연구 방법

### 4.1 모형

$$
Y_{it} = \alpha + \beta_1 X_{it} + \beta_2 M_{it} + \beta_3 (X_{it} \times M_{it}) + \gamma Z_{it} + \mu_i + \lambda_t + \varepsilon_{it}
$$

- $i$: 품목 × 기술 목적, $t$: 연도
- $\beta_1$: 생산요소 제약 ↔ 기술혁신 방향
- $\beta_2$: 정부 R&D 정책(NTIS 과제 투자) ↔ 기술혁신
- $\beta_3$: 정부 R&D 정책의 조절효과
- $\mu_i$, $\lambda_t$: 품목 × 기술 목적, 연도 고정효과

특허 출원량 종속변수 시 PPML 등을 고려한다.

### 4.2 분석 단위

한국 내 **품목 × 기술 목적 × 연도** 패널. 기술 목적은 유도혁신이론의 요소절약 방향(노동절약형, 토지절약형, 자본절약형)을 따른다.

### 4.3 변수와 데이터

| 구분 | 변수 | 측정 | 출처(후보) |
|------|------|------|------------|
| IV | 노동·토지·자본 제약 | 품목별 노동투입·고용노임, 토지용역비·지가, 자본용역비 | KOSIS (농축산물생산비조사, 농림어업총조사, 농가경제조사) |
| DV | 기술혁신 방향 | 품목 × 기술 목적별 특허 출원량·비중 | KIPRIS |
| Moderator | 정부 R&D 정책 | 정책이 과제로 집행된 품목 × 기술 목적별 연구비 | NTIS |
| Controls | 시장·기술 환경 | 품목별 생산액·재배면적, 기존 특허 스톡 | KOSIS, KIPRIS |

특허와 NTIS 과제를 **동일한 품목 × 기술 목적 체계**로 분류하는 것이 핵심이며, LLM 기반 정량화를 활용한다.

## 5. 분석 결과

(작성 예정)

## 6. 논의

(작성 예정)

차별점: 정부가 농업 R&D를 단순 확대하는 수준을 넘어, 구조적 변화에 부합하는 방향으로 혁신을 촉진하는지 검증.

설계 단계에서 우선 검토: 품목 분류 체계, 품목 × 기술 목적별 NTIS 데이터 확보, 특허–수요시장(품목) 연결, 정책 내생성.

## 7. 결론

(작성 예정)

## 참고문헌

(작성 예정 — `literature/bib/`와 연동)
