"""Model development: encoding, 3 ML models (Random Forest, XGBoost, LightGBM),
hyper-parameter tuning with spatial block cross-validation, SHAP explanation,
and a versioned model registry."""
from __future__ import annotations

import itertools
import json
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, KFold

from .config import CFG, Paths
from .meta import IMAR_CATS, SPATIAL_FEATURES, TAPU_CATS

MC = CFG["model"]
RS = MC["random_state"]


# ----------------------------------------------------------------------------- encoding
def compute_fills(df: pd.DataFrame) -> dict:
    fills = {"spatial": df[SPATIAL_FEATURES].median().to_dict()}
    for c in ("emsal", "gabari"):
        g = df.groupby("imar_cat")[c].median().dropna().to_dict()
        glob = df[c].median()
        fills[c] = {"by_imar": g, "global": float(glob) if np.isfinite(glob) else 0.0}
    return fills


def reference_parcel(df: pd.DataFrame) -> dict:
    """Typical parcel used for grid mapping (editable in the app scenarios)."""
    imar = df["imar_cat"].mode().iloc[0]
    sub = df[df.imar_cat == imar]
    tapu = df["tapu_cat"].mode().iloc[0]
    def med(s, d):
        v = s.median()
        return float(v) if np.isfinite(v) else d
    return {"imar_cat": imar, "tapu_cat": tapu, "area_m2": med(sub.area_m2, 500.0),
            "emsal": med(sub.emsal, med(df.emsal, 1.0)), "gabari": med(sub.gabari, med(df.gabari, 9.5))}


def encode(df: pd.DataFrame, fills: dict) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    for c in SPATIAL_FEATURES:
        X[c] = pd.to_numeric(df[c], errors="coerce").fillna(fills["spatial"].get(c, 0.0))
    for c in ("emsal", "gabari"):
        v = pd.to_numeric(df[c], errors="coerce")
        X[f"{c}_missing"] = v.isna().astype(int)
        f = df["imar_cat"].map(fills[c]["by_imar"]).fillna(fills[c]["global"])
        X[c] = v.fillna(f)
    X["log_area_m2"] = np.log(pd.to_numeric(df["area_m2"], errors="coerce").clip(lower=1))
    for c in IMAR_CATS:
        X[f"imar_{c}"] = (df["imar_cat"] == c).astype(int)
    for c in TAPU_CATS:
        X[f"tapu_{c}"] = (df["tapu_cat"] == c).astype(int)
    return X.astype("float32")


# ----------------------------------------------------------------------------- models
def make_model(name: str, params: dict):
    if name == "RandomForest":
        return RandomForestRegressor(random_state=RS, n_jobs=-1, **params)
    if name == "XGBoost":
        from xgboost import XGBRegressor
        return XGBRegressor(random_state=RS, n_jobs=-1, tree_method="hist", **params)
    if name == "LightGBM":
        from lightgbm import LGBMRegressor
        return LGBMRegressor(random_state=RS, n_jobs=-1, verbose=-1, **params)
    raise ValueError(name)


def param_grid(name: str):
    grid = MC["tuning"][name]
    keys = list(grid)
    for vals in itertools.product(*[grid[k] for k in keys]):
        yield dict(zip(keys, vals))


def metrics(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    return {"R2": float(r2_score(y_true, y_pred)),
            "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "MAE": float(mean_absolute_error(y_true, y_pred)),
            "MAPE_%": float(np.mean(np.abs(y_pred - y_true) / y_true) * 100)}


def spatial_blocks(x, y, block_m=None) -> np.ndarray:
    b = block_m or MC["cv_block_m"]
    return (np.floor(np.asarray(x) / b).astype(np.int64) * 1_000_003 + np.floor(np.asarray(y) / b).astype(np.int64))


def _to_target(u):
    return np.log(u) if MC["log_target"] else np.asarray(u, float)


def _from_target(t):
    return np.exp(t) if MC["log_target"] else np.asarray(t, float)


def cross_validate(name, params, X, unit, groups=None, random=False):
    """Out-of-fold predictions (TL/m²) with spatial block CV (or random KFold)."""
    yt = _to_target(unit)
    if random:
        splitter = KFold(MC["cv_folds"], shuffle=True, random_state=RS).split(X)
    else:
        k = min(MC["cv_folds"], len(np.unique(groups)))
        splitter = GroupKFold(n_splits=k).split(X, yt, groups)
    oof = np.zeros(len(X))
    fold_r2 = []
    for tr, te in splitter:
        m = make_model(name, params).fit(X.iloc[tr], yt[tr])
        oof[te] = _from_target(m.predict(X.iloc[te]))
        fold_r2.append(r2_score(np.asarray(unit)[te], oof[te]))
    res = metrics(unit, oof)
    res["R2_fold_std"] = float(np.std(fold_r2))
    return res, oof


# ----------------------------------------------------------------------------- registry
def load_registry(paths: Paths) -> dict:
    if paths.registry.exists():
        return json.loads(paths.registry.read_text(encoding="utf-8"))
    return {"active": None, "versions": []}


def save_registry(paths: Paths, reg: dict):
    paths.registry.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")


def load_bundle(paths: Paths, version: str | None = None) -> dict | None:
    reg = load_registry(paths)
    version = version or reg["active"]
    if not version:
        return None
    return joblib.load(paths.models / f"model_{version}.joblib")


def predict_unit(bundle: dict, df: pd.DataFrame) -> np.ndarray:
    X = encode(df, bundle["fills"])[bundle["feature_names"]]
    return _from_target(bundle["model"].predict(X))


def value_class(ratio, band=None):
    band = MC["fair_band"] if band is None else band
    r = np.asarray(ratio, float)
    return np.where(r < 1 - band, "Underpriced", np.where(r > 1 + band, "Overpriced", "Fair"))


# ----------------------------------------------------------------------------- SHAP
def shap_values(model, X: pd.DataFrame):
    try:
        import shap
        sv = shap.TreeExplainer(model).shap_values(X, check_additivity=False)
        return np.asarray(sv)
    except Exception as e:                                   # fallback: native contributions
        print(f"  SHAP TreeExplainer failed ({e}); using native tree contributions")
        name = type(model).__name__
        if name.startswith("XGB"):
            import xgboost as xgb
            return model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[:, :-1]
        if name.startswith("LGBM"):
            return model.predict(X, pred_contrib=True)[:, :-1]
        raise


def save_shap(paths: Paths, model, X: pd.DataFrame, version: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sv = shap_values(model, X)
    imp = pd.DataFrame({"feature": X.columns, "mean_abs_shap": np.abs(sv).mean(0)}) \
        .sort_values("mean_abs_shap", ascending=False)
    imp.to_csv(paths.outputs / f"shap_importance_{version}.csv", index=False)
    top = imp.head(20)[::-1]
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.barh(top.feature, top.mean_abs_shap, color="#3b6ea8")
    ax.set_xlabel("mean |SHAP| (log TL/m² units)" if MC["log_target"] else "mean |SHAP| (TL/m²)")
    ax.set_title(f"SHAP feature importance — model {version}")
    fig.tight_layout(); fig.savefig(paths.outputs / f"shap_bar_{version}.png", dpi=150); plt.close(fig)
    try:
        import shap
        plt.figure()
        shap.summary_plot(sv, X, show=False, max_display=20)
        plt.title(f"SHAP summary — model {version}")
        plt.tight_layout(); plt.savefig(paths.outputs / f"shap_beeswarm_{version}.png", dpi=150); plt.close("all")
    except Exception as e:
        print("  beeswarm plot skipped:", e)
    return imp


# ----------------------------------------------------------------------------- training
def train(paths: Paths, df: pd.DataFrame, tune: bool = True, only: tuple | None = None,
          note: str = "", log=print) -> dict:
    """Tune + compare models with spatial block CV, refit the best and register a new version.

    only=(model_name, params) skips tuning (quick retrain with known best settings)."""
    df = df.reset_index(drop=True)
    fills = compute_fills(df)
    X = encode(df, fills)
    unit = df["unit_tl_m2"].to_numpy(float)
    groups = spatial_blocks(df["x"], df["y"])
    log(f"Training on {len(df)} listings, {X.shape[1]} encoded columns, "
        f"{len(np.unique(groups))} spatial blocks of {MC['cv_block_m']} m")

    rows = []
    best = {}
    names = [only[0]] if only else ["RandomForest", "XGBoost", "LightGBM"]
    for name in names:
        grid = [only[1]] if only else list(param_grid(name)) if tune else [next(param_grid(name))]
        for i, p in enumerate(grid, 1):
            res, oof = cross_validate(name, p, X, unit, groups)
            rows.append({"model": name, "params": json.dumps(p), **res})
            log(f"  {name} [{i}/{len(grid)}] R²={res['R2']:.3f} RMSE={res['RMSE']:,.0f} {p}")
            if name not in best or res["RMSE"] < best[name]["metrics"]["RMSE"]:
                best[name] = {"params": p, "metrics": res, "oof": oof}
    tuning = pd.DataFrame(rows)
    comp = pd.DataFrame([{"model": n, **b["metrics"], "best_params": json.dumps(b["params"])}
                         for n, b in best.items()]).sort_values("RMSE").reset_index(drop=True)
    win = comp.iloc[0]["model"]
    wp = best[win]["params"]
    rnd, _ = cross_validate(win, wp, X, unit, random=True)
    log(f"Best: {win}  spatial-CV R²={best[win]['metrics']['R2']:.3f}  (random-CV R²={rnd['R2']:.3f})")

    model = make_model(win, wp).fit(X, _to_target(unit))
    reg = load_registry(paths)
    version = f"v{len(reg['versions']) + 1}"
    created = datetime.now().strftime("%Y-%m-%d %H:%M")

    tuning.to_csv(paths.outputs / f"tuning_results_{version}.csv", index=False)
    comp.to_csv(paths.outputs / f"model_comparison_{version}.csv", index=False)
    md = comp.drop(columns="best_params").round(3).to_markdown(index=False) if _has_tabulate() else comp.to_string()
    (paths.outputs / f"model_comparison_{version}.md").write_text(
        f"# Model comparison {version} ({created})\n\nSpatial block CV ({MC['cv_block_m']} m blocks, "
        f"{MC['cv_folds']} folds), metrics in TL/m².\n\n{md}\n\nBest: **{win}** {wp}\n\n"
        f"Random 5-fold CV of the best model (optimistic, for comparison): R²={rnd['R2']:.3f}, "
        f"RMSE={rnd['RMSE']:,.0f}\n", encoding="utf-8")
    imp = save_shap(paths, model, X, version)

    bundle = {
        "version": version, "created": created, "model_name": win, "params": wp, "model": model,
        "feature_names": list(X.columns), "fills": fills, "reference": reference_parcel(df),
        "metrics": best[win]["metrics"], "metrics_random_cv": rnd, "comparison": comp.to_dict("records"),
        "n_train": len(df), "train_ids": df["point_id"].tolist(),
        "oof": pd.DataFrame({"point_id": df["point_id"], "pred_oof_tl_m2": best[win]["oof"]}),
        "shap_top": imp.head(10).to_dict("records"), "note": note, "log_target": MC["log_target"],
    }
    joblib.dump(bundle, paths.models / f"model_{version}.joblib", compress=3)
    reg["versions"].append({"version": version, "created": created, "model": win, "params": wp,
                            "n_train": len(df), "R2": bundle["metrics"]["R2"],
                            "RMSE": bundle["metrics"]["RMSE"], "MAE": bundle["metrics"]["MAE"], "note": note})
    reg["active"] = version
    save_registry(paths, reg)
    log(f"Registered model {version}")
    return bundle


def _has_tabulate():
    try:
        import tabulate  # noqa: F401
        return True
    except ImportError:
        return False
