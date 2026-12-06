from __future__ import annotations

from configparser import ConfigParser
from contextlib import closing
from datetime import date
from pathlib import Path
from sqlite3 import connect

from enso_dashboard.domain.catalog import ForecastCatalog, Market


def load_catalog(config_path: Path, database: Path | None) -> ForecastCatalog:
    config = ConfigParser(interpolation=None)
    with config_path.open(encoding="utf-8") as stream:
        config.read_file(stream)

    if database is None:
        database = config_path.parent.parent / config["sqlite"]["path"]
    uri = f"{database.resolve().as_uri()}?mode=ro"
    series = config["shared"]
    product = series["product"]
    markets = []
    with closing(connect(uri, uri=True)) as connection:
        for value in config["shared_markets"].values():
            canton, name = (part.strip() for part in value.split(",", 1))
            rows = connection.execute(
                """
                WITH coverage AS (
                    SELECT MIN(time_id) AS first_month, MAX(time_id) AS last_month
                    FROM dom_market_prices
                    WHERE prefix = ? AND market_type = ? AND market_name = ?
                      AND canton_code = ? AND prod_name = ? AND packaging = ?
                      AND quantity = ? AND unit_of_measure = ?
                      AND avg_price_usd_per_kg > 0
                )
                SELECT c.province_code, p.province_name, c.canton_name, t.month_start,
                       date(last.month_start, '+1 month')
                FROM dom_dim_canton AS c
                JOIN dom_dim_province AS p USING (catalog_year, province_code)
                CROSS JOIN coverage
                JOIN dom_dim_time AS first ON first.time_id = coverage.first_month
                JOIN dom_dim_time AS last ON last.time_id = coverage.last_month
                JOIN dom_dim_time AS t
                  ON t.month_start >= first.month_start AND t.month_start <= last.month_start
                WHERE c.canton_code = ?
                  AND c.catalog_year = (
                      SELECT MAX(catalog_year) FROM dom_dim_canton WHERE canton_code = ?
                  )
                ORDER BY t.month_start
                """,
                (
                    series["prefix"], series["market_type"], name, canton, product,
                    series["packaging"], series.getfloat("quantity"), series["unit"], canton, canton,
                ),
            ).fetchall()
            if rows:
                province, province_name, canton_name, _, next_month = rows[0]
                months = tuple(date.fromisoformat(row[3]) for row in rows[1:])
                markets.append(Market(
                    name, province, province_name, canton, canton_name,
                    (*months, date.fromisoformat(next_month)),
                ))
    return ForecastCatalog(product, tuple(sorted(markets, key=lambda market: market.name)))
