from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


class ExportService:
    def export_workbook(
        self,
        catalog_df: pd.DataFrame,
        collection_df: pd.DataFrame,
        summary: dict[str, float | int],
        repeated_df: pd.DataFrame,
        missing_df: pd.DataFrame,
        path: str | Path,
    ) -> None:
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        with pd.ExcelWriter(export_path, engine="openpyxl") as writer:
            pd.DataFrame([summary]).to_excel(writer, sheet_name="summary", index=False)
            collection_df.to_excel(writer, sheet_name="collection", index=False)
            repeated_df.to_excel(writer, sheet_name="repeated", index=False)
            missing_df.to_excel(writer, sheet_name="missing", index=False)
            catalog_df.drop(columns=["number_normalized"]).to_excel(writer, sheet_name="catalog", index=False)

    def export_share_summary_json(
        self,
        summary: dict[str, float | int],
        offers_df: pd.DataFrame,
        wants_df: pd.DataFrame,
        path: str | Path,
    ) -> None:
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "summary": summary,
            "offers": offers_df.to_dict(orient="records"),
            "wants": wants_df.to_dict(orient="records"),
        }
        with export_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)

    def export_share_summary_html(
        self,
        summary: dict[str, float | int],
        offers_df: pd.DataFrame,
        wants_df: pd.DataFrame,
        path: str | Path,
    ) -> None:
        export_path = Path(path)
        export_path.parent.mkdir(parents=True, exist_ok=True)

        offers_html = offers_df.to_html(index=False) if not offers_df.empty else "<p>Sem repetidas para troca.</p>"
        wants_html = wants_df.head(50).to_html(index=False) if not wants_df.empty else "<p>Album completo.</p>"

        html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>My Vision Album - Share Summary</title>
  <style>
    body {{
      font-family: Helvetica, Arial, sans-serif;
      background: #f7f4eb;
      color: #1b1b1b;
      margin: 2rem;
    }}
    .card {{
      background: #ffffff;
      border: 1px solid #d9d2c1;
      border-radius: 12px;
      padding: 1rem 1.25rem;
      margin-bottom: 1rem;
    }}
    table {{
      border-collapse: collapse;
      width: 100%;
    }}
    th, td {{
      border: 1px solid #e2dbc9;
      padding: 0.5rem;
      text-align: left;
    }}
    th {{
      background: #f0eadb;
    }}
  </style>
</head>
<body>
  <h1>My Vision Album</h1>
  <div class="card">
    <h2>Resumo</h2>
    <p>Total: {summary['total_stickers']}</p>
    <p>Obtidas: {summary['owned_unique']}</p>
    <p>Faltantes: {summary['missing_total']}</p>
    <p>Repetidas: {summary['duplicate_copies']}</p>
    <p>Progresso: {summary['completion_rate']:.1f}%</p>
  </div>
  <div class="card">
    <h2>Disponiveis para troca</h2>
    {offers_html}
  </div>
  <div class="card">
    <h2>Procurando</h2>
    {wants_html}
  </div>
</body>
</html>
"""
        with export_path.open("w", encoding="utf-8") as handle:
            handle.write(html)

