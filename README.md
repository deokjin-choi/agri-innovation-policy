# Agri Innovation Policy

**Structural Changes in Agriculture and the Direction of Technological Innovation: The Moderating Role of Government R&D Policy**

Collaborative research repository for the paper draft, literature, meetings, data, and analysis, with [Advisor](https://www.linkedin.com/in/sang-min-park-%EB%B0%95%EC%83%81%EB%AF%BC-34008785/).

---

## Purpose

Induced Innovation Theory holds that relative scarcity and price changes of production factors shape the direction of technological innovation. Yet even within one country, the same structural change can trigger different innovation responses across agricultural commodities.

This study focuses on **Korea** and empirically examines:

1. How changes in agricultural **factor constraints** (labor, land, capital) affect the **direction of technological innovation**
2. How that relationship varies across **commodities and technology purposes** within Korea
3. Whether **government agricultural R&D policy**, as implemented through funded projects recorded in **NTIS**, **strengthens (moderates)** that relationship

R&D policy is set first and then carried out as funded research projects; NTIS records those projects and their budgets, so we observe policy through its project-level implementation. The key distinction is classifying patents and NTIS projects under a **common commodity × technology-purpose taxonomy**, to test whether policy actually steers innovation in ways aligned with structural change. Technology purpose follows the factor-saving direction of induced innovation (labor-saving, land-saving, capital-saving).

### Research model

```mermaid
flowchart LR
    P["R&D<br/>policy"] --> N["NTIS<br/>projects"]
    X["X<br/>Constraints"] --- J(("×")) --> Y["Y<br/>Innovation"]
    N -. M .-> J
```

| Symbol | Meaning | Measure | Source |
|--------|---------|---------|--------|
| X | Structural change in agriculture (factor constraints) | Labor (L), land (A), capital (K) scarcity and prices by commodity | KOSIS |
| Y | Direction of technological innovation | Patents by technology purpose: labor-, land-, capital-saving | KIPRIS |
| M | Government R&D policy, implemented as funded projects | Project funding by commodity and technology purpose | NTIS |

$$
Y_{it} = \alpha + \beta_1 X_{it} + \beta_2 M_{it} + \beta_3 (X_{it} \times M_{it}) + \gamma Z_{it} + \mu_i + \lambda_t + \varepsilon_{it}
$$

$\beta_3$ captures whether R&D policy, as realized in NTIS project funding, amplifies the innovation response to factor constraints. Here $i$ indexes commodity × technology-purpose cells and $t$ indexes years.

### Research questions

| ID | Question |
|----|----------|
| RQ1 | How do changes in factor constraints affect the direction of technological innovation? |
| RQ2 | How do those responses differ across commodities and technology purposes within Korea? |
| RQ3 | Does government agricultural R&D policy, as implemented through NTIS projects, strengthen those responses? |

---

## How we proceed

Starting from the conceptual model in the research proposal (RP), we narrow from design → data & classification → empirics → paper.

1. **Finalize research design**  
   Agree first on the commodity classification, the technology-purpose taxonomy, endogeneity, and links to technology demand markets.
2. **Organize prior literature** (`literature/`)  
   Summarize induced-innovation and patent-based empirics; fold distinctions and limits into the paper background.
3. **Build data** (`data/`)  
   Collect and align Korean factor-constraint statistics (Statistics Korea / KOSIS), patents (KIPRIS), and government R&D policy as implemented in funded projects (NTIS).
4. **Quantify technology purpose** (`analysis/`)  
   Use LLMs to classify patents and NTIS projects by commodity and technology purpose.
5. **Empirical analysis**  
   Estimate moderation models (fixed effects; PPML where the outcome is patent counts) for RQ1–RQ3.
6. **Write the paper** (`paper/`)  
   Draft in `paper/paper.md`; keep figures in `paper/figures/` so the full manuscript is readable in Markdown.
7. **Meetings and feedback** (`meetings/`)  
   Log regular discussions and lock next steps as action items.

```mermaid
flowchart TB
    A["Agricultural<br/>statistics<br/>(KOSIS)"] --> A2["Quantify<br/>factor<br/>constraints<br/>(X)"]
    B["Patents<br/>abstracts ·<br/>claims<br/>(KIPRIS)"] --> B2["Classify by<br/>technology<br/>purpose<br/>(Y)"]
    C["R&D policy →<br/>projects ·<br/>budgets<br/>(NTIS)"] --> C2["Classify by<br/>technology<br/>purpose<br/>(M)"]
    A2 & B2 & C2 --> D["Korea panel<br/>commodity ×<br/>tech purpose<br/>× year"]
    D --> E["Econometric<br/>analysis<br/>panel ·<br/>heterogeneity<br/>· moderation"]
    E --> F["Policy<br/>direction ·<br/>R&D<br/>priorities"]
```

### Expected contributions (brief)

- **Theory:** empirical test of induced innovation plus the moderating role of government R&D policy
- **Methods:** LLM-based purpose classification of patents and NTIS projects
- **Policy:** evidence for Korean agricultural R&D priorities aligned with structural change

---

## Repository layout

| Path | Use |
|------|-----|
| `paper/` | Manuscript (`paper.md`), outline, `figures/` |
| `literature/` | Prior research: bib, summaries, thematic reviews |
| `meetings/` | Agendas, discussion notes, action items |
| `data/` | Dataset inventory, sources, build notes |
| `analysis/` | Classification and empirical scripts/notebooks |
| `references/` | RP, policy docs, and other non-academic materials |
| `scripts/ntis/` | NTIS bulk inventory, Parquet build, exploratory analysis |
| `docs/ntis/` | Data dictionary, population rules, EDA report, simple EDA report, EDA summary |
| `outputs/ntis/` | Aggregate tables, figures, local dashboard |

NTIS 조사·분석 배포본을 Parquet과 DuckDB로 만드는 방법과 탐색 결과의 위치는 [`docs/ntis/RUNBOOK.md`](docs/ntis/RUNBOOK.md)에 있다. 읽기 쉬운 탐색 요약은 [`docs/ntis/agriculture_eda_simple_report.md`](docs/ntis/agriculture_eda_simple_report.md)이고, 해석을 붙인 요약본은 [`docs/ntis/agriculture_innovation_eda_summary.md`](docs/ntis/agriculture_innovation_eda_summary.md)이다. 원본 ZIP, Parquet, DuckDB는 git에 올리지 않는다.
