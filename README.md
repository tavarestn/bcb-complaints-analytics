# Central Bank Complaints Analytics (Brazil)

![tests](https://github.com/tavarestn/bcb-complaints-analytics/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.12-blue)
![duckdb](https://img.shields.io/badge/SQL-DuckDB-yellow)
![data](https://img.shields.io/badge/data-Banco%20Central%20do%20Brasil-009c3b)
![license](https://img.shields.io/badge/license-MIT-green)

**Which Brazilian banks and fintechs generate the most upheld complaints per customer, and how has that
changed since 2022?** A reproducible pipeline over the Central Bank of Brazil's public complaints ranking.

I worked for years on the receiving end of these complaints, answering regulator-mediated cases in an
ombudsman team. This project looks at the same system from the outside, with open data only.

## Data

[Ranking de Instituições por Índice de Reclamações](https://dadosabertos.bcb.gov.br/dataset/ranking-de-instituicoes-por-indice-de-reclamacoes),
published quarterly by the Banco Central do Brasil under an open licence.
The **complaint index** is the number of upheld regulated complaints per one million clients.

Two practical problems had to be solved before any analysis:

1. **The file layout changed twice** (2022, 2024-Q2, 2024-Q3). Columns are mapped by meaning, not position.
2. **Institutions were renamed** (`NUBANK` to `NU PAGAMENTOS`, `C6 BANK` to `BANCO C6`, and others).
   A canonical name table keeps each conglomerate as one time series.

18 quarters from 2022-Q1 to 2026-Q3 (2022-Q2 is not published as a quarterly file).

## Findings (2026-Q3)

![Latest ranking](docs/latest_ranking.png)

1. Among the 15 largest institutions, the index ranges from **5.98 (99Pay)** to **57.23 (Bradesco)**, a 10x gap.
2. Weighted by clients, digital players average **23.3** against **34.2** for the five incumbent banks.
3. Size does not explain complaints: the correlation between clients and index is **0.10**. Caixa, the
   largest institution by clients (161 million), has the fourth-lowest index.
4. **Nubank** is the most stable large institution over the last eight quarters (standard deviation 1.3);
   **Inter** the most volatile (from 18.4 to 96.4).
5. **Methodology matters.** From 2024-Q2 the Central Bank counts extrapolated upheld complaints, and the
   index rises for every large institution present on both sides of the change. Trends that cross that
   line say more about the method than about service quality.

![Segment trend](docs/segment_trend.png)

Full tables in [docs/FINDINGS.md](docs/FINDINGS.md).

## Pipeline

```mermaid
flowchart LR
    A[BCB open data<br/>quarterly CSVs] --> B[ingest.py<br/>layout mapping + canonical names]
    B --> C[data/processed/ranking_quarterly.csv]
    C --> D[(DuckDB)]
    D --> E[latest_ranking.sql]
    D --> F[segment_trend.sql]
    D --> G[volatility.sql]
    E & F & G --> H[analyze.py<br/>charts + FINDINGS.md]
```

## Run it

```bash
git clone https://github.com/tavarestn/bcb-complaints-analytics.git
cd bcb-complaints-analytics
pip install -r requirements.txt
PYTHONPATH=src python -m bcb_complaints.ingest    # download new quarters and rebuild
PYTHONPATH=src python -m bcb_complaints.analyze   # charts and findings
pytest -q
```

Raw files are committed so results are reproducible even if the source changes.

## Limitations

- The index covers only complaints filed with the Central Bank, not those resolved directly by the institution.
- Upheld does not mean every complaint is a failure of the institution; it means the complaint was
  considered well-founded under regulation.
- Segment labels (digital vs incumbent) are my own classification.

---
Built by **Antonio Tavares**: KYC, financial crime, data and AI automation. Personal project using public data only.
