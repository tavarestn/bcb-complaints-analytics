"""Download and harmonise the Central Bank of Brazil complaints ranking (Ranking de Reclamações).

Source: Banco Central do Brasil open data, "Ranking de Instituições por Índice de Reclamações".
The CSV layout changed twice between 2022 and 2024, so columns are mapped by meaning, not position.
"""
from __future__ import annotations

import io
import re
import urllib.request
from pathlib import Path

import pandas as pd

URL = ("https://www3.bcb.gov.br/rdrweb/rest/ext/ranking/arquivo"
       "?ano={year}&periodicidade=TRIMESTRAL&periodo={quarter}&tipo=Bancos+e+financeiras")

# Short, stable names for the large conglomerates (the ranking renamed several of them over time).
CANONICAL = {
    "NUBANK": "Nubank", "NU PAGAMENTOS": "Nubank",
    "C6 BANK": "C6 Bank", "BANCO C6": "C6 Bank",
    "PAGBANK-PAGSEGURO": "PagBank", "PAGSEGURO": "PagBank",
    "NEON": "Neon", "NEON PAGAMENTOS IP": "Neon",
    "MERCADO PAGO": "Mercado Pago", "MERCADO PAGO IP": "Mercado Pago",
    "99PAY": "99Pay", "99PAY IP": "99Pay",
    "ITAU": "Itaú", "BRADESCO": "Bradesco", "SANTANDER": "Santander", "BB": "Banco do Brasil",
    "CAIXA ECONÔMICA FEDERAL": "Caixa", "INTER": "Inter", "BTG PACTUAL/BANCO PAN": "BTG/Pan",
    "PICPAY": "PicPay", "CLOUDWALK IP": "CloudWalk", "ORIGINAL": "Original", "VOTORANTIM": "Votorantim",
    "AME DIGITAL": "Ame Digital", "MERCADO CRÉDITO": "Mercado Crédito", "BMG": "BMG", "STONE IP": "Stone",
}
INCUMBENTS = {"Itaú", "Bradesco", "Santander", "Banco do Brasil", "Caixa"}
DIGITAL = {"Nubank", "Inter", "C6 Bank", "PicPay", "Mercado Pago", "PagBank", "Neon", "99Pay", "CloudWalk"}


def _num(s: pd.Series) -> pd.Series:
    s = s.astype(str).str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(s.replace({"": None, "nan": None}), errors="coerce")


def _pick(cols: list[str], *must: str, avoid: tuple[str, ...] = ()) -> str | None:
    for c in cols:
        lc = c.lower()
        if all(m in lc for m in must) and not any(a in lc for a in avoid):
            return c
    return None


def parse(raw: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(raw), sep=";", encoding="latin-1", dtype=str)
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    cols = list(df.columns)
    total = _pick(cols, "total de reclama", avoid=("analisadas",))
    upheld = (_pick(cols, "procedentes extrapoladas") or _pick(cols, "procedentes", avoid=("outras",)))
    out = pd.DataFrame({
        "year": df["Ano"].astype(int),
        "quarter": df["Trimestre"].str.extract(r"(\d)")[0].astype(int),
        "group": df["Categoria"].str.strip(),
        "entity_type": df["Tipo"].str.strip(),
        "cnpj": df["CNPJ IF"].str.strip().replace("", None),
        "institution_raw": df["Instituição financeira"].str.strip(),
        "complaint_index": _num(df[_pick(cols, "ndice")]),
        "complaints_total": _num(df[total]),
        "complaints_upheld": _num(df[upheld]),
        "clients": _num(df[_pick(cols, "total de clientes")]),
    })
    base = out.institution_raw.str.replace(r"\s*\(conglomerado\)\s*$", "", regex=True)
    out["institution"] = base.map(CANONICAL).fillna(base.str.title())
    out["is_large"] = out.group.str.contains("Top", case=False)
    out["segment"] = out.institution.map(
        lambda n: "Incumbent bank" if n in INCUMBENTS else ("Digital / fintech" if n in DIGITAL else "Other"))
    out["period"] = out.year.astype(str) + "-Q" + out.quarter.astype(str)
    return out


def download(years=range(2022, 2027), raw_dir: str | Path = "data/raw") -> list[Path]:
    raw_dir = Path(raw_dir); raw_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for y in years:
        for q in range(1, 5):
            dest = raw_dir / f"ranking_{y}_Q{q}.csv"
            if dest.exists():
                saved.append(dest); continue
            try:
                with urllib.request.urlopen(URL.format(year=y, quarter=q), timeout=30) as r:
                    body = r.read()
            except Exception:
                continue
            if body.strip():
                dest.write_bytes(body); saved.append(dest)
    return saved


def build(raw_dir: str | Path = "data/raw") -> pd.DataFrame:
    frames = [parse(p.read_bytes()) for p in sorted(Path(raw_dir).glob("ranking_*.csv"))]
    df = pd.concat(frames, ignore_index=True)
    return df.sort_values(["year", "quarter", "institution"]).reset_index(drop=True)


if __name__ == "__main__":
    download()
    data = build()
    out = Path("data/processed/ranking_quarterly.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(out, index=False)
    print(f"{len(data):,} rows, {data.period.nunique()} quarters -> {out}")
