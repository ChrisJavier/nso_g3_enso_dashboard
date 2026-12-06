from collections import defaultdict
from contextlib import closing
from datetime import date
from pathlib import Path
from sqlite3 import connect

from enso_dashboard.domain.catalog import ForecastCatalog, Market


PILOT_PRODUCT = "Papa superchola"


def load_catalog(database: Path) -> ForecastCatalog:
    uri = f"{database.resolve().as_uri()}?mode=ro"
    with closing(connect(uri, uri=True)) as connection:
        rows = connection.execute(
            """
            WITH coverage AS (
                SELECT market_name, canton_code,
                       MIN(time_id) AS first_month, MAX(time_id) AS last_month
                FROM dom_market_prices
                WHERE prefix = 'SIPA' AND market_type = 'MAYORISTA'
                  AND prod_name = ? AND packaging = 'QUINTAL'
                  AND quantity = 100 AND unit_of_measure = 'LIBRA'
                  AND avg_price_usd_per_kg > 0 AND time_id IS NOT NULL
                  AND market_name IS NOT NULL AND trim(market_name) <> ''
                GROUP BY market_name, canton_code
            ),
            unambiguous AS (
                SELECT canton_code
                FROM coverage
                GROUP BY canton_code
                HAVING COUNT(*) = 1
            )
            SELECT coverage.market_name, c.province_code, p.province_name,
                   c.canton_code, c.canton_name, t.month_start,
                   date(last.month_start, '+1 month') AS next_month
            FROM coverage
            JOIN unambiguous USING (canton_code)
            JOIN dom_dim_canton AS c USING (canton_code)
            JOIN dom_dim_province AS p USING (catalog_year, province_code)
            JOIN dom_dim_time AS last ON last.time_id = coverage.last_month
            JOIN dom_dim_time AS t ON t.time_id BETWEEN coverage.first_month AND coverage.last_month
            WHERE c.catalog_year = (
                SELECT MAX(catalog_year) FROM dom_dim_canton WHERE canton_code = c.canton_code
            )
            ORDER BY coverage.market_name, c.canton_code, t.time_id
            """,
            (PILOT_PRODUCT,),
        ).fetchall()

    months_by_market = defaultdict(list)
    for name, province, province_name, canton, canton_name, month, next_month in rows:
        months_by_market[(name, province, province_name, canton, canton_name, next_month)].append(
            date.fromisoformat(month)
        )
    markets = tuple(
        Market(name, province, province_name, canton, canton_name, (*months[1:], date.fromisoformat(next_month)))
        for (name, province, province_name, canton, canton_name, next_month), months in months_by_market.items()
    )
    return ForecastCatalog(PILOT_PRODUCT, markets)
