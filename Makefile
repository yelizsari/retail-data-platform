# Tek komut: make all  (varsayılan ölçek 0.1 ≈ 800 bin işlem, ~20 sn + ilk kurulum)
SCALE ?= 0.1
VENV  ?= .venv
PY    := $(VENV)/bin/python
DBT   := $(VENV)/bin/dbt --no-use-colors
export DBT_PROFILES_DIR := $(CURDIR)

.PHONY: all setup pipeline data load build report test docs incremental-demo airflow-test clean

all: setup pipeline test   ## kurulum + uçtan uca pipeline + pytest

setup: $(VENV)/.installed
$(VENV)/.installed: requirements.txt
	python3 -m venv $(VENV)
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -r requirements.txt
	touch $@

pipeline: setup               ## DAG ile aynı adımlar: üret -> yükle -> dbt build -> rapor
	$(PY) -m pipeline.run --scale $(SCALE)

data: setup                   ## sadece kaynak veriyi üret
	$(PY) -m ingest.generate --scale $(SCALE) --out data/raw

load: setup
	$(PY) -m ingest.load --src data/raw --db warehouse/retail.duckdb

build: setup
	$(DBT) deps && $(DBT) build

report: setup
	$(PY) -m reporting.quality_report

test: setup                   ## pytest (ambar kuruluysa uçtan uca testler de koşar)
	$(PY) -m pytest -q

docs: setup                   ## dbt docs + lineage grafiği: http://localhost:8080
	$(DBT) docs generate && $(DBT) docs serve --port 8080

incremental-demo: setup       ## fact'i inkremental modda tekrar çalıştır (sadece son N gün işlenir)
	$(DBT) run --select fct_transactions && $(DBT) test --select fct_transactions

airflow-test:                 ## opsiyonel: Airflow kurup DAG testini koş (ayrı venv)
	python3 -m venv .venv-airflow && .venv-airflow/bin/pip install -q -r requirements-airflow.txt
	.venv-airflow/bin/python -m pytest -q tests/test_dag.py tests/test_pipeline_graph.py

clean:
	rm -rf data warehouse reports target dbt_packages logs
