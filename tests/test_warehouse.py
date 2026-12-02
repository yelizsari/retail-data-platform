"""Kurulmuş ambar üzerinde uçtan uca kontroller (dbt testlerini tamamlayan iş kuralları)."""


def q(con, sql):
    return con.execute(sql).fetchall()


def test_all_layers_exist(warehouse):
    tables = {(s, t) for s, t in q(warehouse, "select table_schema, table_name from information_schema.tables")}
    for expected in [("raw", "transactions"), ("staging", "stg_transactions"), ("core", "fct_transactions"),
                     ("core", "dim_customer_segment"), ("marts", "mart_brand_monthly_kpis"),
                     ("marts", "mart_customer_rfm"), ("marts", "mart_cohort_retention")]:
        assert expected in tables


def test_only_fictional_brands(warehouse):
    names = {r[0] for r in q(warehouse, "select brand_name from core.dim_brand")}
    assert names == {"Aurelle", "Rive", "Atlas Men"}


def test_fact_grain_one_row_per_order(warehouse):
    total, distinct = q(warehouse, "select count(*), count(distinct order_id) from core.fct_transactions")[0]
    assert total == distinct > 0


def test_point_in_time_segment_differs_from_current(warehouse):
    # SCD2'nin anlamı: bazı siparişler, müşterinin bugünkü segmentinden farklı bir segmentte verilmiş olmalı
    n = q(warehouse, """
        select count(*) from core.fct_transactions f
        join core.dim_customer_brand cb using (customer_id, brand_code)
        where f.segment_at_order <> cb.current_segment
    """)[0][0]
    assert n > 0


def test_monthly_kpis_cover_every_brand_month(warehouse):
    brands, months, rows = q(warehouse, """
        select count(distinct brand_code), count(distinct month_start), count(*) from marts.mart_brand_monthly_kpis
    """)[0]
    assert brands == 3 and rows == brands * months


def test_retention_decreases_on_average(warehouse):
    by_month = dict(q(warehouse, """
        select months_since_first_order, avg(retention_rate) from marts.mart_cohort_retention
        where months_since_first_order in (0, 1, 12, 36) group by 1
    """))
    assert by_month[0] == 1
    assert by_month[0] > by_month[1] > by_month[36]


def test_champions_are_most_valuable(warehouse):
    rows = dict(q(warehouse, "select rfm_segment, avg(monetary) from marts.mart_customer_rfm group by 1"))
    assert rows["champions"] == max(rows.values())
