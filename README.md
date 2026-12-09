# Agri Innovation Policy

**Structural Changes in Agriculture and the Direction of Technological Innovation: The Moderating Role of Government R&D Policy**

Collaborative research repository for the paper draft, literature, meetings, data, and analysis.  
[Advisor](https://www.linkedin.com/in/sang-min-park-%EB%B0%95%EC%83%81%EB%AF%BC-34008785/)

Research proposal: [references/agricultural_innovation_RP_final.md](references/agricultural_innovation_RP_final.md)

---

## Purpose

Induced Innovation Theory holds that relative scarcity and price changes of production factors shape the direction of technological innovation. Even under similar structural change in agriculture, however, innovation responses can differ across countries.

This study empirically examines:

1. How changes in agricultural **factor constraints** (labor, land, capital) affect the **direction of technological innovation**
2. How that relationship varies by **country and technology type**
3. Whether **government agricultural R&D investment** **strengthens (moderates)** that relationship

The key distinction is classifying patents and government R&D projects under a **common technology-purpose taxonomy**, to test whether public investment actually steers innovation in ways aligned with structural change.

### Research questions

| ID | Question |
|----|----------|
| RQ1 | How do changes in factor constraints affect the direction of technological innovation? |
| RQ2 | How do those responses differ by country and technology type? |
| RQ3 | Does government agricultural R&D investment strengthen those responses? |

---

## How we proceed

Starting from the conceptual model in the research proposal (RP), we narrow from design → data & classification → empirics → paper.

1. **Finalize research design**  
   Agree first on country coverage, the technology-purpose taxonomy, endogeneity, and links to technology demand markets.
2. **Organize prior literature** (`literature/`)  
   Summarize induced-innovation and patent-based empirics; fold distinctions and limits into the paper background.
3. **Build data** (`data/`)  
   Collect and align factor constraints (ILO, FAOSTAT, World Bank, etc.), patents (PATSTAT/KIPRIS), and government R&D (NTIS and national R&D statistics).
4. **Quantify technology purpose** (`analysis/`)  
   Use LLMs to classify patents and government R&D projects into the same purpose taxonomy.
5. **Empirical analysis**  
   Estimate moderation models (fixed effects; PPML where the outcome is patent counts) for RQ1–RQ3.
6. **Write the paper** (`paper/`)  
   Draft in `paper/paper.md`; keep figures in `paper/figures/` so the full manuscript is readable in Markdown.
7. **Meetings and feedback** (`meetings/`)  
   Log regular discussions and lock next steps as action items.

### Expected contributions (brief)

- **Theory:** empirical test of induced innovation plus the moderating role of government R&D
- **Methods:** LLM-based purpose classification of patents and R&D projects
- **Policy:** evidence for R&D priorities aligned with agricultural structural change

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
