"""Dataset validation, comparative ML training, and model selection for Smart Crop Advisory."""

import importlib
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
    VotingClassifier,
)
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC

PROJECT_ROOT = Path(__file__).resolve().parent
DATASET_PATH = PROJECT_ROOT / "data" / "Crop_recommendation.csv"
MODEL_PATH = PROJECT_ROOT / "crop_model.pkl"
REPORT_CSV_PATH = PROJECT_ROOT / "crop_model_comparison.csv"
REPORT_JSON_PATH = PROJECT_ROOT / "crop_model_comparison.json"
PROFILES_JSON_PATH = PROJECT_ROOT / "crop_feature_profiles.json"

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def save_crop_profiles(
    dataset_path: Path = DATASET_PATH,
    output_path: Path = PROFILES_JSON_PATH,
) -> dict:
    """Compute per-crop min/Q25/median/Q75/max ranges from Crop_recommendation.csv."""
    df = pd.read_csv(dataset_path)
    profiles = {}
    for crop_name, group in df.groupby("label"):
        crop_stats = {}
        for col in FEATURE_COLUMNS:
            crop_stats[col] = {
                "min": round(float(group[col].min()), 2),
                "q25": round(float(group[col].quantile(0.25)), 2),
                "median": round(float(group[col].median()), 2),
                "q75": round(float(group[col].quantile(0.75)), 2),
                "max": round(float(group[col].max()), 2),
            }
        profiles[str(crop_name)] = crop_stats
    output_path.write_text(json.dumps(profiles, indent=2), encoding="utf-8")
    return profiles


def validate_dataset(df: pd.DataFrame) -> dict:
    """Validate dataset schema, missing values, duplicates, ranges, and class balance."""
    expected_cols = FEATURE_COLUMNS + ["label"]
    missing_cols = [col for col in expected_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {missing_cols}")

    null_counts = {col: int(df[col].isnull().sum()) for col in expected_cols}
    duplicate_rows = int(df.duplicated().sum())
    class_counts = df["label"].value_counts().sort_index()

    invalid_checks = {
        "negative_N": int((df["N"] < 0).sum()),
        "negative_P": int((df["P"] < 0).sum()),
        "negative_K": int((df["K"] < 0).sum()),
        "invalid_humidity": int(((df["humidity"] < 0) | (df["humidity"] > 100)).sum()),
        "invalid_ph": int(((df["ph"] < 0) | (df["ph"] > 14)).sum()),
        "negative_rainfall": int((df["rainfall"] < 0).sum()),
    }

    feature_stats = {}
    for col in FEATURE_COLUMNS:
        feature_stats[col] = {
            "dtype": str(df[col].dtype),
            "min": round(float(df[col].min()), 4),
            "q25": round(float(df[col].quantile(0.25)), 4),
            "median": round(float(df[col].median()), 4),
            "q75": round(float(df[col].quantile(0.75)), 4),
            "max": round(float(df[col].max()), 4),
            "mean": round(float(df[col].mean()), 4),
        }

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "features": FEATURE_COLUMNS,
        "soil_type_present_in_dataset": False,
        "null_counts": null_counts,
        "total_nulls": int(sum(null_counts.values())),
        "duplicate_rows": duplicate_rows,
        "num_classes": int(df["label"].nunique()),
        "samples_per_class_min": int(class_counts.min()),
        "samples_per_class_max": int(class_counts.max()),
        "classes": class_counts.index.tolist(),
        "invalid_checks": invalid_checks,
        "feature_stats": feature_stats,
    }


def _build_candidate_models():
    """Build candidate models from installed libraries without failing on optional packages."""
    candidates = {
        "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42),
        "HistGradientBoosting": HistGradientBoostingClassifier(random_state=42),
        "Extra Trees": ExtraTreesClassifier(n_estimators=200, random_state=42),
        "Gaussian Naive Bayes": GaussianNB(),
        "SVM (RBF)": Pipeline(
            [("scaler", StandardScaler()), ("clf", SVC(probability=True, random_state=42))]
        ),
        "KNN": Pipeline(
            [("scaler", StandardScaler()), ("clf", KNeighborsClassifier())]
        ),
    }
    unavailable = {}

    optional_specs = [
        ("XGBoost", "xgboost", "XGBClassifier", {"random_state": 42, "eval_metric": "mlogloss"}),
        ("LightGBM", "lightgbm", "LGBMClassifier", {"random_state": 42, "verbose": -1}),
        ("CatBoost", "catboost", "CatBoostClassifier", {"random_state": 42, "verbose": 0}),
    ]

    for display_name, mod_name, cls_name, kwargs in optional_specs:
        try:
            mod = importlib.import_module(mod_name)
            cls = getattr(mod, cls_name)
            candidates[display_name] = cls(**kwargs)
        except ImportError:
            unavailable[display_name] = f"{mod_name} is not installed in the current environment"

    return candidates, unavailable


def _evaluate_model(name, estimator, X_train, y_train, X_test, y_test, cv):
    """Run 5-fold stratified CV on training set and evaluate on held-out test set."""
    scoring = {
        "accuracy": "accuracy",
        "precision_macro": "precision_macro",
        "recall_macro": "recall_macro",
        "f1_macro": "f1_macro",
    }
    cv_results = cross_validate(
        estimator,
        X_train,
        y_train,
        cv=cv,
        scoring=scoring,
        n_jobs=1,
    )

    estimator.fit(X_train, y_train)
    y_pred = estimator.predict(X_test)

    metrics = {
        "model": name,
        "status": "evaluated",
        "cv_f1_macro_mean": round(float(np.mean(cv_results["test_f1_macro"])), 6),
        "cv_f1_macro_std": round(float(np.std(cv_results["test_f1_macro"])), 6),
        "cv_accuracy_mean": round(float(np.mean(cv_results["test_accuracy"])), 6),
        "cv_precision_macro_mean": round(float(np.mean(cv_results["test_precision_macro"])), 6),
        "cv_recall_macro_mean": round(float(np.mean(cv_results["test_recall_macro"])), 6),
        "test_accuracy": round(float(accuracy_score(y_test, y_pred)), 6),
        "test_precision_macro": round(
            float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 6
        ),
        "test_recall_macro": round(
            float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 6
        ),
        "test_f1_macro": round(
            float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 6
        ),
    }
    return metrics, estimator, y_pred


def train_and_compare() -> dict:
    """Validate dataset, compare models fairly, and save the best model & evaluation reports."""
    df = pd.read_csv(DATASET_PATH)
    validation_summary = validate_dataset(df)

    X = df[FEATURE_COLUMNS]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    candidates, unavailable = _build_candidate_models()
    results = []
    fitted_models = {}
    predictions_by_model = {}

    for name, est in candidates.items():
        # XGBoost requires integer-encoded targets if installed
        if name == "XGBoost":
            le = LabelEncoder()
            y_train_enc = le.fit_transform(y_train)
            y_test_enc = le.transform(y_test)
            metrics, fitted, y_pred_enc = _evaluate_model(
                name, est, X_train, y_train_enc, X_test, y_test_enc, cv
            )
            y_pred = le.inverse_transform(y_pred_enc)
        else:
            metrics, fitted, y_pred = _evaluate_model(
                name, est, X_train, y_train, X_test, y_test, cv
            )
        results.append(metrics)
        fitted_models[name] = fitted
        predictions_by_model[name] = y_pred

    # Rank individual models by CV macro F1, then CV accuracy
    ranked_individual = sorted(
        results,
        key=lambda r: (r["cv_f1_macro_mean"], r["cv_accuracy_mean"]),
        reverse=True,
    )
    best_individual = ranked_individual[0]

    # Fairly test a soft-voting ensemble of top-2 sklearn-compatible individual models
    sklearn_ranked = [r for r in ranked_individual if r["model"] != "XGBoost"]
    if len(sklearn_ranked) >= 2:
        top1_name = sklearn_ranked[0]["model"]
        top2_name = sklearn_ranked[1]["model"]
        ensemble = VotingClassifier(
            estimators=[
                ("m1", candidates[top1_name]),
                ("m2", candidates[top2_name]),
            ],
            voting="soft",
        )
        ens_metrics, ens_fitted, ens_pred = _evaluate_model(
            f"Soft Voting ({top1_name} + {top2_name})",
            ensemble,
            X_train,
            y_train,
            X_test,
            y_test,
            cv,
        )
        results.append(ens_metrics)
        fitted_models[ens_metrics["model"]] = ens_fitted
        predictions_by_model[ens_metrics["model"]] = ens_pred

    # Select best model: primary = CV macro F1, supporting = CV accuracy.
    # Prefer simpler individual model unless ensemble strictly outperforms best individual CV macro F1.
    best_row = best_individual
    for row in results:
        if row["model"].startswith("Soft Voting"):
            if (row["cv_f1_macro_mean"], row["cv_accuracy_mean"]) > (
                best_individual["cv_f1_macro_mean"],
                best_individual["cv_accuracy_mean"],
            ):
                best_row = row

    best_name = best_row["model"]
    best_estimator = fitted_models[best_name]
    best_y_pred = predictions_by_model[best_name]
    class_labels = sorted(y.unique().tolist())
    cm = confusion_matrix(y_test, best_y_pred, labels=class_labels).tolist()
    cls_report = classification_report(y_test, best_y_pred, output_dict=True)

    # Record skipped requested libraries transparently in comparison table
    for skipped_name, reason in unavailable.items():
        results.append(
            {
                "model": skipped_name,
                "status": f"skipped ({reason})",
                "cv_f1_macro_mean": None,
                "cv_f1_macro_std": None,
                "cv_accuracy_mean": None,
                "cv_precision_macro_mean": None,
                "cv_recall_macro_mean": None,
                "test_accuracy": None,
                "test_precision_macro": None,
                "test_recall_macro": None,
                "test_f1_macro": None,
            }
        )

    comparison_df = pd.DataFrame(results)
    comparison_df.to_csv(REPORT_CSV_PATH, index=False)

    # Save best trained estimator directly to crop_model.pkl
    joblib.dump(best_estimator, MODEL_PATH)
    save_crop_profiles(DATASET_PATH, PROFILES_JSON_PATH)

    report_payload = {
        "dataset_validation": validation_summary,
        "split_strategy": {
            "test_size": 0.2,
            "stratified": True,
            "cv_folds": 5,
            "random_state": 42,
        },
        "selection_criteria": {
            "primary_metric": "cv_f1_macro_mean",
            "supporting_metric": "cv_accuracy_mean",
            "ensemble_rule": "Selected only if strictly better than best individual model on CV metrics",
        },
        "selected_model": best_name,
        "selected_model_metrics": best_row,
        "unavailable_libraries": unavailable,
        "model_comparison": results,
        "best_model_confusion_matrix": {
            "labels": class_labels,
            "matrix": cm,
        },
        "best_model_classification_report": cls_report,
    }
    REPORT_JSON_PATH.write_text(
        json.dumps(report_payload, indent=2), encoding="utf-8"
    )

    print("=== Dataset Validation ===")
    print(
        f"Rows={validation_summary['rows']}, Features={len(FEATURE_COLUMNS)}, "
        f"Classes={validation_summary['num_classes']}, Nulls={validation_summary['total_nulls']}, "
        f"Duplicates={validation_summary['duplicate_rows']}"
    )
    print("\n=== Comparative Evaluation (5-Fold Stratified CV + 20% Test) ===")
    print(comparison_df.to_string(index=False))
    print(f"\nSelected Best Model: {best_name}")
    print(f"Saved model to: {MODEL_PATH}")
    print(f"Saved comparison CSV to: {REPORT_CSV_PATH}")
    print(f"Saved comparison JSON to: {REPORT_JSON_PATH}")
    return report_payload


if __name__ == "__main__":
    train_and_compare()
