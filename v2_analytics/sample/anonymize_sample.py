"""
Second anonymization pass for the sample DuckDB.

generate_sample_db.py already replaces client, provider and worker names.
This pass removes what could still identify the company, its clients or
its owner:

- Project names and keys: "CLIENTE ALPHA - OBRA 01 - 18/04/2024".
- Free text (payment concepts, observations, invoice numbers, personal
  expense descriptions): set to NULL. No model, query or chart uses them.
- Material descriptions: only common ones (3+ purchases) are kept, so
  "CEMENTO" stays and one-off notes that name people are dropped.
- Amounts: every money column is multiplied by the same random factor,
  which is not stored anywhere. Percentages, rankings, Pareto classes and
  month-over-month trends stay the same; absolute amounts stop being real.

Usage:
    python v2_analytics/sample/anonymize_sample.py
Then rebuild the models with `dbt run` (see README).
"""

import random
from pathlib import Path

import duckdb

SAMPLE_DB = Path(__file__).resolve().parent / "js_construcciones_sample.duckdb"

# Columns whose content is free text written by people.
FREE_TEXT = {
    "fact_ingreso": ["Concepto", "Observaciones", "NumeroFactura"],
    "fact_pago": ["Concepto"],
    "fact_compra": ["Observaciones", "NumeroDocumento"],
    "fact_compras_personal": ["Descripcion"],
    "fact_deuda": ["Observaciones"],
    "fact_pago_deuda": ["Observaciones"],
    "fact_facturacion_subcontratista": ["Observaciones", "NumeroFactura"],
    "fact_presupuesto_cliente": ["Observaciones"],
    "fact_presupuesto_subcontratista": ["Observaciones"],
    "dim_obras": ["Descripcion"],
}

MIN_REPEATS_TO_KEEP_DESCRIPTION = 3


def _money_columns(con):
    """(table, column) pairs in raw that hold guaraní amounts."""
    return con.execute(
        """
        select table_name, column_name
        from information_schema.columns
        where table_schema = 'raw'
          and regexp_matches(column_name, '^(Monto|Precio)')
          and data_type in ('BIGINT', 'INTEGER', 'DOUBLE', 'DECIMAL', 'HUGEINT')
        order by 1, 2
        """
    ).fetchall()


def anonymize(con) -> None:
    # 1. Project names and keys, built from the already-fake client names.
    con.execute(
        """
        create or replace temp table obra_map as
        select
            o.airtable_id,
            'OBRA ' || lpad(cast(row_number() over (order by o."ObraNro") as varchar), 2, '0') as nombre,
            coalesce(c."NombreCliente", 'SIN CLIENTE') as cliente,
            o."FechaInicio" as fecha
        from raw.dim_obras o
        left join raw.dim_clientes c on c.airtable_id = o."ClienteID"
        """
    )
    con.execute(
        """
        update raw.dim_obras o
        set "NombreObra" = m.nombre,
            "Clave" = m.cliente || ' - ' || m.nombre
                      || coalesce(' - ' || strftime(try_cast(m.fecha as date), '%d/%m/%Y'), '')
        from obra_map m
        where o.airtable_id = m.airtable_id
        """
    )

    # 2. Free text.
    for table, cols in FREE_TEXT.items():
        sets = ", ".join(f'"{c}" = NULL' for c in cols)
        con.execute(f"update raw.{table} set {sets}")

    # 3. Material descriptions: keep only the common ones.
    con.execute(
        f"""
        update raw.fact_compra
        set "Descripcion" = NULL
        where "Descripcion" in (
            select "Descripcion" from raw.fact_compra
            group by 1 having count(*) < {MIN_REPEATS_TO_KEEP_DESCRIPTION}
        )
        """
    )

    # 4. Amounts: one random factor for everything, never stored.
    factor = random.SystemRandom().uniform(0.35, 0.85)
    for table, col in _money_columns(con):
        con.execute(
            f'update raw.{table} set "{col}" = round("{col}" * {factor} / 1000) * 1000'
        )


def main():
    con = duckdb.connect(str(SAMPLE_DB))
    anonymize(con)
    print("Money columns scaled:", ", ".join(f"{t}.{c}" for t, c in _money_columns(con)))
    con.close()
    print(f"Anonymized: {SAMPLE_DB}")


if __name__ == "__main__":
    main()
