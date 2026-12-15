# TalentPulse: India's Data & AI Job Market

An end-to-end analysis of 6,409 Naukri job postings for five data roles (Data Engineer, Data Scientist, Data Analyst, ML Engineer, BI Analyst/Developer): cleaning, skill extraction, SQL, statistics, association rules, a role classifier and a Power BI dashboard.

**Live site:** https://RachitKathuria-14.github.io/talentpulse/
**Report:** [reports/research_report.pdf](reports/research_report.pdf) · **Dashboard export:** [dashboard/TalentPulse_dashboard.pdf](dashboard/TalentPulse_dashboard.pdf)

## Main findings
- Python (46.6%) and SQL (44.0%) are the most mentioned skills, and rank first and second in an outside benchmark too.
- Machine Learning separates roles most (Cramér's V 0.68), then AI, Statistics, ETL and Spark.
- Median stated salary: Data Analyst 6.0 LPA, others 17.0 to 19.0. The gap holds within mid-level postings (Cliff's delta 0.60 to 0.63).
- A TF-IDF + Logistic Regression model predicts role from posting text with titles removed: test macro F1 **0.704**, accuracy 77.6%, on companies it never saw.

## Method
| Stage | Where |
|---|---|
| Data audit and cleaning (103,657 → 95,153 → 6,409 rows) | `notebooks/01_data_audit.ipynb`, `02_data_cleaning.ipynb`, `src/talentpulse/cleaning.py` |
| Skill extraction (79 skills; test on 30 reviewed postings: precision 0.980, recall 0.902, F1 0.939) | `notebooks/04_skill_extraction.ipynb`, `src/talentpulse/skill_extraction.py` |
| Exploratory analysis | `notebooks/03_exploratory_analysis.ipynb` |
| MySQL 8.4 schema and 10 analytical queries (CTEs, window functions, self-joins) | `sql/`, `src/talentpulse/load_mysql.py` |
| Statistics (Kruskal-Wallis, Mann-Whitney with Holm, chi-square, Spearman) | `notebooks/05_statistical_analysis.ipynb` |
| Skill associations (Apriori) and skill network | `notebooks/06_skill_association.ipynb` |
| Role classification | `notebooks/07_role_classification.ipynb` |
| Comparison with Jobspiq aggregates | `notebooks/08_benchmark_comparison.ipynb` |
| Power BI dashboard (star schema, DAX) | exported to `dashboard/TalentPulse_dashboard.pdf` |

## Limits
- Two Naukri search files (data scientist, software engineer) from late 2024. Role shares describe this sample, and no trends are claimed.
- Roles come from job-title rules; most postings fell outside the five roles and were not forced into one.
- Only 9.5% of postings state a salary.
- Skill labels were drafted by an AI assistant and reviewed by me, so validation scores are probably optimistic.
- Associations and correlations are not causes.

## Data and licences
Raw and job-level data are **not** in this repository. This repo contains only aggregated results.
- Postings: [muhammetakkurt/naukri-jobs-dataset](https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset) on Hugging Face (CC BY-NC 4.0, non-commercial). The uploader's licence does not prove Naukri permitted the collection.
- Benchmark: [Jobspiq](https://jobspiq.in/data), CC BY 4.0, snapshot 2026-12-12.

To rerun, download the Naukri files into `data/raw/naukri/` (see `data/README.md`), then run the notebooks in order.

## Setup
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
jupyter notebook
```
MySQL 8.0 or later is needed for `sql/` (it uses CTEs and window functions).

Code is MIT licensed (see `LICENSE`). Data keeps its own licences above.
