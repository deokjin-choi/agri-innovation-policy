# Agri Innovation Policy

**Structural Changes in Agriculture and the Direction of Technological Innovation: The Moderating Role of Government R&D Policy**

Collaborative research repository for the paper draft, literature, meetings, data, and analysis, with [Advisor](https://www.linkedin.com/in/sang-min-park-%EB%B0%95%EC%83%81%EB%AF%BC-34008785/).

---

## Purpose

Induced Innovation Theory holds that relative scarcity and price changes of production factors shape the direction of technological innovation. Yet even within one country, the same structural change can trigger different innovation responses across agricultural commodities.

This study focuses on **Korea** and empirically examines:

1. How changes in agricultural **factor constraints** (labor, land, capital) affect the **direction of technological innovation**
2. How that relationship varies across **commodities and technology purposes** within Korea
3. Whether **government agricultural R&D investment**, measured from **NTIS** projects, **strengthens (moderates)** that relationship

The key distinction is classifying patents and NTIS R&D projects under a **common commodity × technology-purpose taxonomy**, to test whether public investment actually steers innovation in ways aligned with structural change. Technology purpose follows the factor-saving direction of induced innovation (labor-saving, land-saving, capital-saving).

### Research model

```mermaid
flowchart LR
    X["<b>X · Structural change in agriculture</b><br/>Labor decline · wage increase<br/>Land · capital constraints"]
    J(("×"))
    Y["<b>Y · Direction of technological innovation</b><br/>Labor-saving technology<br/>Land- · capital-saving technology"]
    M["<b>M · Government R&D (NTIS)</b><br/>Investment by technology purpose"]

    X --- J --> Y
    M -. moderation .-> J
```

$$
Y_{it} = \alpha + \beta_1 X_{it} + \beta_2 M_{it} + \beta_3 (X_{it} \times M_{it}) + \gamma Z_{it} + \mu_i + \lambda_t + \varepsilon_{it}
$$

$\beta_3$ captures whether government R&D amplifies the innovation response to factor constraints. Here $i$ indexes commodity × technology-purpose cells and $t$ indexes years.

### Research questions

| ID | Question |
|----|----------|
| RQ1 | How do changes in factor constraints affect the direction of technological innovation? |
| RQ2 | How do those responses differ across commodities and technology purposes within Korea? |
| RQ3 | Does government agricultural R&D investment (NTIS) strengthen those responses? |

---

## How we proceed

Starting from the conceptual model in the research proposal (RP), we narrow from design → data & classification → empirics → paper.

1. **Finalize research design**  
   Agree first on the commodity classification, the technology-purpose taxonomy, endogeneity, and links to technology demand markets.
2. **Organize prior literature** (`literature/`)  
   Summarize induced-innovation and patent-based empirics; fold distinctions and limits into the paper background.
3. **Build data** (`data/`)  
   Collect and align Korean factor-constraint statistics (Statistics Korea / KOSIS), patents (KIPRIS), and government R&D policies and projects (NTIS).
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
    A["Agricultural statistics<br/>(KOSIS)"] --> A2["Quantify factor constraints · X"]
    B["Patents<br/>(KIPRIS)"] --> B2["Classify by technology purpose · Y"]
    C["Government R&D<br/>(NTIS)"] --> C2["Classify by technology purpose · M"]
    A2 & B2 & C2 --> D["Korea panel: commodity × technology purpose × year"]
    D --> E["Econometric analysis<br/>panel · heterogeneity · moderation"]
    E --> F["Policy direction and R&D investment priorities"]
```

### Expected contributions (brief)

- **Theory:** empirical test of induced innovation plus the moderating role of government R&D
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
