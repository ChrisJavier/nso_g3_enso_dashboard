from collections import defaultdict
from contextlib import closing
from datetime import date
from pathlib import Path
from sqlite3 import connect

from enso_dashboard.domain.catalog import CantonCoverage


def list_products(database: Path) -> tuple[str, ...]:
    uri = f"{database.resolve().as_uri()}?mode=ro"
    with closing(connect(uri, uri=True)) as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT prod_name
            FROM dom_market_prices
            WHERE prod_name IS NOT NULL AND trim(prod_name) <> ''
            ORDER BY prod_name COLLATE NOCASE
            """
        ).fetchall()
    return tuple(row[0] for row in rows)


def list_cantons(database: Path, product: str) -> tuple[CantonCoverage, ...]:
    uri = f"{database.resolve().as_uri()}?mode=ro"
    with closing(connect(uri, uri=True)) as connection:
        rows = connection.execute(
            """
            WITH coverage AS (
                SELECT canton_code, MIN(time_id) AS first_month, MAX(time_id) AS last_month
                FROM dom_market_prices
                WHERE prod_name = ? AND avg_price_usd_per_kg > 0
                  AND time_id IS NOT NULL AND canton_code IS NOT NULL
                GROUP BY canton_code
            )
            SELECT c.province_code, p.province_name, c.canton_code, c.canton_name,
                   t.month_start, date(last.month_start, '+1 month') AS next_month
            FROM coverage
            JOIN dom_dim_canton AS c USING (canton_code)
            JOIN dom_dim_province AS p USING (catalog_year, province_code)
            JOIN dom_dim_time AS last ON last.time_id = coverage.last_month
            JOIN dom_dim_time AS t ON t.time_id BETWEEN coverage.first_month AND coverage.last_month
            WHERE c.catalog_year = (
                SELECT MAX(catalog_year) FROM dom_dim_canton WHERE canton_code = c.canton_code
            )
            ORDER BY c.canton_name, c.canton_code, t.time_id
            """,
            (product,),
        ).fetchall()

    months_by_canton = defaultdict(list)
    for province, province_name, canton, canton_name, month, next_month in rows:
        months_by_canton[(province, province_name, canton, canton_name, next_month)].append(
            date.fromisoformat(month)
        )
    return tuple(
        CantonCoverage(province, province_name, canton, canton_name, (*months[1:], date.fromisoformat(next_month)))
        for (province, province_name, canton, canton_name, next_month), months in months_by_canton.items()
    )
