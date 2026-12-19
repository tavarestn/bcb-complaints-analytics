from pathlib import Path

import pandas as pd
import pytest

from bcb_complaints.analyze import run_sql
from bcb_complaints.ingest import build, parse

ROOT = Path(__file__).resolve().parents[1]

OLD = ("Ano;Trimestre;Categoria;Tipo;CNPJ IF;Instituição financeira;Índice;"
       "Quantidade de reclamações reguladas procedentes;Quantidade de reclamações reguladas - outras;"
       "Quantidade de reclamações não reguladas;Quantidade total de reclamações;"
       "Quantidade total de clientes  CCS e SCR;Quantidade de clientes  CCS;Quantidade de clientes  SCR;\n"
       "2022;1º;Top 15 - Bancos, Financeiras e Instituições de Pagamento;Conglomerado; ;NUBANK (conglomerado);"
       "7,52;400;10;20;1.200;53.000.000;52.000.000;1.000.000;\n")
NEW = ("Ano;Trimestre;Categoria;Tipo;CNPJ IF;Instituição financeira;Índice;"
       "Quantidade total de reclamações respondidas;Quantidade de reclamações procedentes;"
       "Quantidade de reclamações procedentes extrapoladas;Quantidade total de reclamações analisadas;"
       "Quantidade total de clientes  CCS e SCR;Quantidade de clientes  CCS;Quantidade de clientes  SCR;\n"
       "2026;3º;Top 15 - Bancos, Financeiras e Instituições de Pagamento;Conglomerado; ;NU PAGAMENTOS (conglomerado);"
       "10,68;29782;500;1277;900;119583925;119000000;583925;\n")


@pytest.mark.parametrize("raw", [OLD, NEW])
def test_parse_both_layouts(raw):
    df = parse(raw.encode("latin-1"))
    r = df.iloc[0]
    assert r.institution == "Nubank" and r.is_large and r.segment == "Digital / fintech"
    assert r.complaint_index in (7.52, 10.68)
    assert r.clients > 1_000_000


def test_extrapolated_column_preferred():
    assert parse(NEW.encode("latin-1")).iloc[0].complaints_upheld == 1277


def test_processed_dataset():
    df = pd.read_csv(ROOT / "data" / "processed" / "ranking_quarterly.csv")
    assert df.period.nunique() >= 12
    assert not df.duplicated(["period", "institution_raw", "cnpj"]).any()
    large = df[df.is_large]
    assert large.groupby("period").size().between(10, 16).all()


def test_rebuild_matches_processed():
    rebuilt = build(ROOT / "data" / "raw")
    stored = pd.read_csv(ROOT / "data" / "processed" / "ranking_quarterly.csv")
    assert len(rebuilt) == len(stored)


def test_queries_run():
    df = pd.read_csv(ROOT / "data" / "processed" / "ranking_quarterly.csv")
    latest = run_sql(df, "latest_ranking")
    assert latest.complaint_index.is_monotonic_increasing and len(latest) >= 10
    trend = run_sql(df, "segment_trend")
    assert set(trend.segment) == {"Digital / fintech", "Incumbent bank"}
