# Veri Kalitesi Raporu

_Oluşturulma: 2026-12-02 18:48 UTC · dbt 1.12.8 · durum: **BAŞARILI**_

## dbt build özeti

| | adet |
|---|---:|
| pass | 119 |
| success | 20 |
| warn | 1 |

Testler: 120 toplam — pass: 119, warn: 1

## Uyarı / hata veren testler

| test | durum | satır |
|---|---|---:|
| `assert_source_segment_overlaps_monitored` | warn | 200 |

## Yükleme denetimi (raw.load_audit, son yükleme)

| tablo | manifest | yüklenen | kaynak | ölçek |
|---|---:|---:|---|---:|
| customers | 1,728,931 | 1,728,931 | https://github.com/yelizsari/retail-churn-model.git@196fc1e | 1.0 |
| segment_history | 5,076,631 | 5,076,631 | https://github.com/yelizsari/retail-churn-model.git@196fc1e | 1.0 |
| segment_thresholds | 24 | 24 | https://github.com/yelizsari/retail-churn-model.git@196fc1e | 1.0 |
| stores | 56 | 56 | https://github.com/yelizsari/retail-churn-model.git@196fc1e | 1.0 |
| transactions | 8,020,441 | 8,020,441 | https://github.com/yelizsari/retail-churn-model.git@196fc1e | 1.0 |

## Kalite metrikleri

| metrik | değer |
|---|---:|
| raw.transactions satır | 8,020,441 |
| core.fct_transactions satır | 8,020,441 |
| Müşteri sayısı | 1,728,931 |
| Doğum tarihi eksik (null) % | 15.2 |
| Doğum tarihi 1900-01-01 (placeholder) % | 2.98 |
| Cinsiyet bilinmiyor % | 5.25 |
| Kaynakta çakışan segment aralığı (düzeltildi) | 169 |
| Segmenti çözülemeyen bireysel sipariş | 0 |
| İade oranı (sipariş) % | 9.75 |
| Ciro farkı raw - fact (TL) | 0.00 |
| Veri aralığı | 2019-01-01 → 2026-10-31 |
