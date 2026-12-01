# Report template (fill in, then export to Word/PDF)

---
**Cover page**

# A GIS and ML-Based Land Parcel Valuation System for Decision Support
CME434 Geographic Information Systems — Department of Computer Engineering, Karabük University

| Name | Student number |
|---|---|
| … | … |

**Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab**

GitHub: … · Zenodo DOI: … · Hosted system: … · Date: …

---

## 1. Introduction
Problem, goal, users (land buyers, appraisers, municipalities, planners), short literature review of the factors
that drive land value (your source for choosing the features).

## 2. Study area and data sources
* İlçe, area (km²), population, why you chose it.
* **Figure:** Sentinel-2 RGB image of the study area from `gee/01_sentinel2_rgb.js`, **with the image date**.
* Listing collection: website(s), **collection dates**, manual procedure, rules (no seller names/phones, URL kept),
  number of listings collected / kept after cleaning.
* Table of data sources: copy from `data/processed/data_dictionary.md` (source, date, resolution).

## 3. Preprocessing
Parsing of Turkish numbers/dates, imar/tapu harmonisation, unit price `unit_tl_m2 = Fiyat / m²`, coordinate
check, duplicate and outlier removal (log-IQR, k = 2), counts before/after. Figure: unit-price histogram and listing map.

## 4. Feature engineering (≥15 features)
5 ad details, 10 remote-sensing features (100 m buffer means), 7 OSM distance features. Explain each feature, its
expected effect, and how the local feature stack makes the app independent from GEE.

## 5. Spatial regression dataset and spatial autocorrelation
Files produced (`value_points.gpkg/.shp`, `regression_dataset.csv`, `data_dictionary.md`). Global Moran's I
(`outputs/morans_i.json`) and the **LISA map** (`outputs/lisa_map.png`), with your interpretation.

## 6. Model development and evaluation
* Models: Random Forest, XGBoost, LightGBM; log-transformed target.
* Hyper-parameter tuning: grid in `config.yaml`, all runs in `tuning_results_v1.csv`.
* **Spatial block CV** (1 km blocks, 5 folds): why random CV is too optimistic (compare with the random-CV value).
* **Comparison table** (`model_comparison_v1.md`): R², RMSE (TL/m²), MAE, MAPE.
* **SHAP** of the best model (beeswarm + bar) and interpretation.

## 7. Land value mapping
30 m prediction grid (`value_map_v1.png`), reference parcel, price index map (median = 100,
`index_map_v1.png`), mahalle table if available. Discuss the spatial patterns.

## 8. Decision support system
Architecture (Streamlit + Folium, local feature stack, model registry), with one screenshot per function:
click valuation, filter, fair-price check, search, scenarios (emsal change, new metro station/park), price index,
upload with validation errors, retraining (before/after accuracy, version + date), downloads, the header with
names/supervisor and the disclaimer.

## 9. Findings, limitations and conclusion
Asking prices vs transaction prices, location accuracy of the pins, small sample, time drift, and the fact that
results are guidance only and not an official appraisal.

## References

## Appendix A (PRIVATE — not on GitHub/Zenodo)
Table from `data/private/id_map_private_appendix.csv`: point_id, İlan No, URL, İlan Tarihi.

## Appendix B
Member contributions (matches the GitHub commit history).
