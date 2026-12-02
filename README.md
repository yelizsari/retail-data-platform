# Perakende Veri Platformu — DuckDB + dbt + Airflow

[![ci](https://github.com/yelizsari/retail-data-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/yelizsari/retail-data-platform/actions/workflows/ci.yml)

> **English summary.** An end-to-end, locally runnable retail data warehouse. A source system
> (the customer/transaction simulator from my [retail-churn-model](https://github.com/yelizsari/retail-churn-model)
> project, pinned to a commit) is extracted and loaded into DuckDB, then modelled with dbt in
> three layers — staging → core (star schema, SCD2 loyalty segments, incremental fact) → marts
> (monthly brand KPIs, RFM, cohort retention) — guarded by 120 data tests, orchestrated by an
> Airflow DAG, and run in CI. One command: `make all`.

Üç kurgusal moda markası (**Aurelle**, **Rive**, **Atlas Men**) için 2019–2026 arası müşteri ve
sipariş verisinden, sıfırdan katmanlı bir veri ambarı. Amaç; bir şirkette ilk veri ambarını
kurarken verilen kararları (katman sınırları, grain, SCD, inkremental yükleme, veri kalitesi
sözleşmeleri, orkestrasyon, CI) küçük ama gerçekçi bir örnekte göstermek.

- **Tek komut:** `make all` → veri üret → yükle → `dbt build` (modeller + 120 test) → kalite raporu → pytest. Varsayılan ölçekte (~800 bin sipariş) ~10 sn; ilk kurulum hariç.
- **Gerçek bir veri kalitesi bulgusu:** kaynak sistemin segment geçmişinde çakışan SCD2 aralıkları var. Ambar bunu tespit ediyor, çözüyor ve raporluyor ([aşağıda](#kaynakta-bulunan-veri-kalitesi-sorunu)).
- **Tüm marka/şirket isimleri kurgusaldır.**

## Mimari

```mermaid
flowchart LR
    subgraph SRC["Kaynak sistem"]
        SIM["churnsim simülatörü<br/>(retail-churn-model @196fc1e)"]
    end
    subgraph EL["Extract & Load (Python)"]
        GEN["ingest.generate<br/>data/raw/*.parquet + _manifest.json"]
        LOAD["ingest.load<br/>raw şeması + load_audit"]
    end
    subgraph DW["DuckDB ambarı · dbt"]
        RAW[("raw")]
        STG["staging<br/>(view)"]
        CORE["core<br/>boyutlar + fact"]
        MART["marts<br/>KPI · RFM · kohort"]
        REF[("reference<br/>seed'ler")]
    end
    REP["reporting.quality_report<br/>reports/quality_report.md"]

    SIM --> GEN --> LOAD --> RAW --> STG --> CORE --> MART
    REF --> CORE
    MART --> REP

    AF{{"Airflow DAG<br/>retail_data_platform"}} -.orkestre eder.-> GEN
    AF -.-> LOAD
    AF -.-> STG
    AF -.-> REP
```

| Bileşen | Seçim | Neden |
|---|---|---|
| Ambar | **DuckDB** | Kurulum gerektirmeyen, kolonlu, analitik SQL motoru. Aynı dbt modelleri küçük adaptör değişikliğiyle Snowflake/BigQuery/Postgres'e taşınır. |
| Dönüşüm | **dbt-core + dbt-duckdb** | Katmanlar, testler, lineage ve dokümantasyon tek yerde; `dbt build` her modelden hemen sonra testlerini koşar, hatalı veri aşağı akmaz. |
| Orkestrasyon | **Airflow** (opsiyonel) | Üretim zamanlaması için DAG. Yerelde Airflow gerekmez: DAG ve `make all` aynı adım tanımını (`pipeline/steps.py`) kullanır. |
| CI | **GitHub Actions** | Her push'ta küçük ölçekte tam pipeline + tüm testler; ayrı job'da Airflow kurulup DAG yapısı doğrulanır. |

## Veri kaynağı: kardeş projeyle bağlantı

Kaynak sistem, [retail-churn-model](https://github.com/yelizsari/retail-churn-model) projesindeki
`churnsim` simülatörü (müşteriler, mağazalar, ~8M sipariş, sadakat segment geçmişi). Seçenekler ve karar:

| Seçenek | Sorun |
|---|---|
| Simülatör kodunu bu depoya kopyalamak | İki kopya zamanla ayrışır. |
| `pip install git+…` | Kaynak depo paket olarak yayınlanmıyor (pyproject yok). Sadece bunun için o depoyu değiştirmek gerekirdi. |
| Hazır parquet dosyalarını depoya koymak | Yüzlerce MB; ölçek seçilemez. |
| **Sabit commit'te sparse checkout (seçilen)** | `ingest/simulator_source.py` depoyu yalnızca `churnsim/` klasörüyle, **sabit bir commit'te** `.cache/` altına klonlar. Tek doğruluk kaynağı korunur, aynı seed + ölçek her yerde birebir aynı veriyi üretir, CI'da da ek ayar gerekmez. |

Ağ olmadan çalışmak için yerel bir kopya gösterilebilir: `CHURNSIM_PATH=../churn-model make all`.
Simülatörün gizli "gerçek" parametreleri (`_truth`) bir kaynak sistemde bulunmayacağı için ambara alınmaz.

## Katmanlar

| Katman | Şema | Materyalizasyon | Ne yapar |
|---|---|---|---|
| **raw** | `raw` | tablo (Python yükler) | Kaynağın dönüşümsüz kopyası. Her yükleme `raw.load_audit`'e tablo başına beklenen/yüklenen satır sayısı yazar; uyuşmazlıkta yükleme geri alınır. |
| **staging** | `staging` | view | Kaynak başına bir model: tip dönüşümü, isimlendirme (`brand` → `brand_code`), 2 ondalık para tipi, eksik değer gösterimlerinin birleştirilmesi (doğum tarihi `1900-01-01` → null + bayrak, cinsiyet → `F/M/U`). İş kuralı yok. |
| **core** | `core` | tablo / inkremental | Yıldız şema: boyutlar + işlem fact'i. İş kuralları ve kaynak hatalarının düzeltilmesi burada. |
| **marts** | `marts` | tablo | İş sorularına cevap veren, raporlamaya hazır tablolar. |
| reference | `reference` | seed | Marka, kategori grubu, kanal referans listeleri. |

### Core: yıldız şema

```mermaid
erDiagram
    fct_transactions }o--|| dim_date : date_key
    fct_transactions }o--|| dim_customer : customer_id
    fct_transactions }o--|| dim_brand : brand_code
    fct_transactions }o--o| dim_store : store_id
    fct_transactions }o--|| dim_channel : channel_code
    fct_transactions }o--|| dim_product_category : product_category_key
    fct_transactions }o--o| dim_customer_segment : customer_segment_key
    dim_customer ||--o{ dim_customer_segment : "SCD2 geçmişi"
    dim_customer ||--o{ dim_customer_brand : "marka ilişkisi"
    dim_store }o--|| dim_brand : brand_code
```

| Model | Grain | Not |
|---|---|---|
| `fct_transactions` | sipariş (`order_id`) | **İnkremental** (`delete+insert`): normal çalıştırmada yalnızca son yüklenen tarihten 3 gün geriye kadar olan siparişler yeniden işlenir (geç gelen/düzeltilen kayıtlar). Segment, siparişin verildiği **gündeki** değerdir (SCD2 point-in-time join). |
| `dim_customer_segment` | müşteri × marka × geçerlilik aralığı | **SCD Tip 2** sadakat segmenti (`no_tx → mass → massclusive → exclusive`), `valid_from/valid_to/is_current`. Kaynaktaki çakışmalar burada düzeltilir. |
| `dim_customer` | müşteri | SCD1. Yaş bandı, mağaza olan şehirde yaşıyor mu, iletişim izni, çok markalı mı. |
| `dim_customer_brand` | müşteri × marka | İlk/son alışveriş, kohort ayı, ömür boyu değer, güncel segment. Marts'ın ortak tabanı. |
| `dim_product_category` | marka × kategori | Kaynakta SKU yok; en ince ürün seviyesi bu. Surrogate key (`dbt_utils.generate_surrogate_key`). |
| `dim_store`, `dim_brand`, `dim_channel`, `dim_date` | — | Standart boyutlar. |

### Marts

| Model | Cevapladığı soru |
|---|---|
| `mart_brand_monthly_kpis` | Marka × ay: sipariş, aktif / yeni / geri dönen müşteri, brüt-net ciro, indirim derinliği, AOV, ürün/sipariş, iade oranı (adet ve tutar), online payı, üst segment ciro payı, MoM / YoY büyüme. |
| `mart_customer_rfm` | Marka bazında R/F/M skorları (1–5, eşit değerler aynı skoru alır) ve aksiyon alınabilir segment: `champions`, `loyal`, `new`, `potential_loyalist`, `cant_lose`, `at_risk`, `hibernating`, `need_attention`; değer dilimi (decile). |
| `mart_cohort_retention` | İlk alışveriş ayı kohortlarının sonraki her ayda tekrar alışveriş oranı (bireysel müşteriler). |

### Lineage

```mermaid
flowchart LR
    classDef src fill:#eee,stroke:#999
    classDef seed fill:#fff7d6,stroke:#c9a227
    r_tx[raw.transactions]:::src --> stg_tx[stg_transactions]
    r_cu[raw.customers]:::src --> stg_cu[stg_customers]
    r_st[raw.stores]:::src --> stg_st[stg_stores]
    r_sh[raw.segment_history]:::src --> stg_sh[stg_segment_history]
    r_th[raw.segment_thresholds]:::src --> stg_th[stg_segment_thresholds]

    s_b[brands]:::seed --> dim_brand
    s_b --> dim_store
    s_c[categories]:::seed --> dim_product_category
    s_ch[channels]:::seed --> dim_channel

    stg_st --> dim_brand
    stg_st --> dim_store
    stg_tx --> dim_date
    stg_cu --> dim_customer
    stg_tx --> dim_customer
    stg_st --> dim_customer
    stg_sh --> dim_customer_segment

    stg_tx --> fct[fct_transactions]
    dim_customer --> fct
    dim_customer_segment --> fct
    dim_product_category --> fct

    fct --> dim_customer_brand
    dim_customer --> dim_customer_brand
    dim_customer_segment --> dim_customer_brand

    fct --> mart_brand_monthly_kpis
    dim_customer_brand --> mart_brand_monthly_kpis
    dim_brand --> mart_brand_monthly_kpis
    dim_customer_brand --> mart_customer_rfm
    dim_customer_brand --> mart_cohort_retention
    fct --> mart_cohort_retention
```

Etkileşimli lineage grafiği ve kolon dokümantasyonu için: `make docs` → http://localhost:8080

## Kaynakta bulunan veri kalitesi sorunu

Modelleri kurarken bir test, kaynak sistemin segment geçmişinde **çakışan geçerlilik aralıkları**
buldu: aynı müşteri × marka için aynı gün başlayan iki kayıt ya da yeni kayıt açılırken kapatılmamış
eski kayıt (tam ölçekte ~5M kayıtta 200 kayıt). Küçük bir oran ama sonucu büyük: siparişe
"o günkü segment" eklenirken bu siparişler **iki kez** sayılır, ciro şişer.

Ambar bunu üç katmanda ele alıyor:

1. **İzleme** – `assert_source_segment_overlaps_monitored` ham veride çakışmaları sayar; `warn`
   seviyesinde (akışı durdurmaz, raporda görünür), eşik aşılırsa (`max_source_segment_overlaps`) `error`.
2. **Düzeltme** – `dim_customer_segment` deterministik bir kuralla çözer (aynı gün → en yüksek segment;
   sonraki kayıt başladıysa önceki bir gün önce kapanır) ve düzeltilen satırları `is_overlap_corrected` ile işaretler.
3. **Koruma** – `assert_segment_scd2_no_overlap` temizlenmiş boyutta çakışma kalmadığını,
   `assert_fact_row_count_matches_source` de fact'in kaynakla birebir aynı satır sayısında olduğunu
   garanti eder. Düzeltme kaldırılırsa bu test kırılır (0.1 ölçekte 53 fazladan satır).

## Nasıl çalıştırılır

Gereksinim: Python 3.11+ ve `git`. (Airflow gerekmez.)

```bash
make all
```

Bu komut `.venv` oluşturur, bağımlılıkları kurar, pipeline'ı (`python -m pipeline.run`) ve pytest'i çalıştırır.
Sonuçlar: ambar `warehouse/retail.duckdb`, rapor `reports/quality_report.md`.

```bash
make all SCALE=0.02   # CI ölçeği, ~160 bin sipariş
```

```bash
make pipeline SCALE=1 # tam ölçek, ~8M sipariş: M-serisi bir dizüstünde ~30 sn
```

Tam ölçekli bir çalıştırmanın kalite raporu: [docs/sample_quality_report_full_scale.md](docs/sample_quality_report_full_scale.md)

| Hedef | Ne yapar |
|---|---|
| `make pipeline` | DAG ile aynı adımlar: üret → yükle → `dbt deps` → `dbt build` → kalite raporu |
| `make data` / `make load` / `make build` / `make report` | Adımları tek tek çalıştırır |
| `make incremental-demo` | Fact'i inkremental modda tekrar çalıştırır (sadece son 3 gün işlenir) ve testlerini koşar |
| `make docs` | dbt dokümantasyonu + lineage grafiği |
| `make airflow-test` | Ayrı bir venv'e Airflow kurar, DAG yapı testini koşar |
| `make test` | pytest |
| `make clean` | Üretilen veri, ambar ve dbt çıktılarını siler |

Ambarı sorgulamak için:

```bash
.venv/bin/python -c "import duckdb; print(duckdb.connect('warehouse/retail.duckdb').sql('select brand_name, month_start, net_revenue, active_customers, net_revenue_yoy from marts.mart_brand_monthly_kpis order by month_start desc limit 6'))"
```

### Airflow

`dags/retail_platform_dag.py` (Airflow 2.x ve 3.x uyumlu):

```
extract_generate ──► load_raw ──┐
                                ├──► dbt_build ──► quality_report
dbt_deps ───────────────────────┘                  (trigger_rule=all_done)
```

- Görevler `pipeline/steps.py`'den üretilir: yerelde `make all` ne çalıştırıyorsa Airflow da onu çalıştırır.
- `quality_report` testler başarısız olsa da çalışır (`all_done`); rapor tam da o durumda gereklidir.
- `dbt_build`, `dbt build` kullanır: her model kurulduktan hemen sonra testleri koşar ve hatalı bir modelin
  altındaki modelleri atlar.
- Ölçek ve proje klasörü ortam değişkeniyle: `RETAIL_PLATFORM_SCALE`, `RETAIL_PLATFORM_DIR`.

## Testler

### dbt: 120 veri testi

| Tür | Adet | Örnekler |
|---|---:|---|
| `unique` / `not_null` | 15 / 29 | Tüm birincil anahtarlar; `store_id` yalnızca mağaza siparişlerinde zorunlu (`where` koşullu) |
| `relationships` | 14 | Fact'in tüm yabancı anahtarları (tarih, müşteri, marka, kanal, mağaza, ürün, SCD2 segment kaydı) |
| `accepted_values` | 17 | Marka, kanal, cinsiyet, segment, mağaza tipi, RFM segmenti, yaş bandı |
| Özel generic `non_negative` | 9 | Tutarlar, iade, indirim, recency (`data_tests/generic/non_negative.sql`) |
| `dbt_utils` | 20 | `unique_combination_of_columns`, `accepted_range` (iade oranı bandı, skorlar 1-5), `expression_is_true` |
| Kaynak testleri | 6 | Ham tablolarda anahtar tekilliği |
| **Singular (iş kuralı)** | **10** | aşağıda |

| Singular test | Neyi korur |
|---|---|
| `assert_fact_row_count_matches_source` | Fact = ham tablo = yükleme manifest'i (satır kaybı/çoğalması yok) |
| `assert_revenue_reconciles_across_layers` | Net ciro ham → fact → aylık mart boyunca 1 TL toleransla aynı |
| `assert_amounts_consistent` | Net ≤ brüt, iade ≤ net, iade bayrağı ile iade tutarı tutarlı |
| `assert_brand_return_rate_reasonable` | Marka iade oranı %2–20 bandında (iade akışı kırıldıysa yakalar) |
| `assert_store_orders_match_brand` | Mağaza siparişi kendi markasının mağazasında; online siparişte mağaza yok |
| `assert_no_orders_before_registration` | Kayıt tarihinden önce sipariş yok |
| `assert_segment_scd2_no_overlap` | Temiz SCD2: çakışma yok, her müşteri × marka için tek `is_current` |
| `assert_source_segment_overlaps_monitored` | Kaynaktaki çakışmaların izlenmesi (warn → eşik üstünde error) |
| `assert_cohort_month0_full_retention` | Kohortun 0. ayı tanım gereği %100 |
| `assert_monthly_series_complete` | KPI serisinde hiçbir marka için boş ay yok |

### pytest

| Dosya | Kapsam |
|---|---|
| `tests/test_pipeline_graph.py` | Adım grafiği: görevler, bağımlılıklar, döngü / bilinmeyen bağımlılık tespiti, raporun her koşulda çalışması |
| `tests/test_dag.py` | Airflow DAG'ı import edilir; görevler, bağımlılıklar, trigger rule (Airflow yoksa atlanır) |
| `tests/test_ingest.py` | Yükleme: audit kaydı, manifest uyuşmazlığında geri alma, tekrar yüklemede idempotentlik |
| `tests/test_warehouse.py` | Kurulmuş ambarda: tüm katmanlar var, sadece kurgusal markalar, fact grain'i, point-in-time segmentin güncelden farklılaşması, KPI serisinin tamlığı, tutma eğrisinin azalması, `champions`'ın en değerli segment olması |

## Proje yapısı

```
├── ingest/              # Extract & Load: simülatörü çek, parquet üret, DuckDB raw'a yükle
├── models/
│   ├── staging/         # stg_* (view) + kaynak tanımları
│   ├── core/            # dim_*, fct_transactions (inkremental), dim_customer_segment (SCD2)
│   └── marts/           # mart_brand_monthly_kpis, mart_customer_rfm, mart_cohort_retention
├── seeds/               # brands, categories, channels (kurgusal referans verisi)
├── data_tests/          # singular testler + generic/non_negative
├── macros/              # şema adı, quintile_score
├── pipeline/            # adım tanımı (DAG + yerel çalıştırıcı için ortak)
├── dags/                # Airflow DAG
├── reporting/           # kalite raporu
├── tests/               # pytest
├── Makefile
└── .github/workflows/ci.yml
```

## Sınırlar ve sonraki adımlar

- Veri sentetik ve her çalıştırmada baştan üretiliyor; bu yüzden fact `--full-refresh` ile kurulur.
  İnkremental mantık `make incremental-demo` ile gösterilir. Gerçek bir kaynakta `ingest` adımı
  sadece yeni günleri çekecek, fact de varsayılan olarak inkremental çalışacaktı.
- Segment geçmişi kaynakta zaten SCD2 olarak geldiği için `dbt snapshot` yerine boyut modelinde
  temizlenmiş SCD2 kuruldu. Değişen bir müşteri tablosu olsaydı (ör. iletişim izinleri) snapshot eklenirdi.
- Sonraki adımlar: dbt semantic layer / metrik tanımları, kaynak tazeliği (freshness) kontrolleri,
  bir BI aracı (ör. Metabase/Evidence) ile mart'ların görselleştirilmesi.
