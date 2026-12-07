"""
Phase 5: Leakage-Free, Patient-Grouped Predictive Modelling Pipeline.
"""

import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.exploratory_analysis import (
    NAVY, TEAL, RED_ACCENT, SLATE, LIGHT_GREY, set_consulting_style
)


NUMERIC_FEATURES = [
    "los_days",
    "num_lab_procedures",
    "num_procedures",
    "num_medications",
    "number_outpatient",
    "number_emergency",
    "number_inpatient",
    "number_diagnoses",
    "active_diabetes_med_count",
]

CATEGORICAL_FEATURES = [
    "race",
    "gender",
    "age_cohort",
    "admission_type_group",
    "discharge_disposition_group",
    "admission_source_group",
    "primary_diag_cat",
    "hba1c_status",
    "glu_serum_status",
    "insulin_status",
    "med_change_label",
    "diabetesMed",
]


def evaluate_model(name: str, y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray) -> dict:
    """Compute comprehensive binary classification and calibration metrics."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    return {
        "model": name,
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(specificity, 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def run_predictive_modelling(project_root: Path | None = None) -> dict:
    """Train and evaluate baseline, Logistic Regression, and Random Forest models."""
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    cleaned_path = project_root / "data" / "processed" / "cleaned_diabetic_data.csv"
    outputs_dir = project_root / "outputs"
    visuals_dir = project_root / "visuals"
    outputs_dir.mkdir(parents=True, exist_ok=True)
    visuals_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(cleaned_path, keep_default_na=False, na_values=[""], low_memory=False)
    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    X = df[feature_cols].copy()
    y = df["readmitted_30d"].to_numpy()
    groups = df["patient_nbr"].to_numpy()

    # Patient-grouped 80:20 split
    gss = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    train_idx, test_idx = next(gss.split(X, y, groups=groups))

    train_patients = set(groups[train_idx])
    test_patients = set(groups[test_idx])
    overlap = len(train_patients & test_patients)
    assert overlap == 0, f"Patient leakage detected: {overlap} overlapping patients!"

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scaler", StandardScaler()),
                ]),
                NUMERIC_FEATURES,
            ),
            (
                "cat",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                ]),
                CATEGORICAL_FEATURES,
            ),
        ]
    )

    models = {
        "Dummy Classifier (Baseline)": DummyClassifier(strategy="most_frequent"),
        "Logistic Regression (Balanced)": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=42
        ),
        "Random Forest (Balanced)": RandomForestClassifier(
            n_estimators=150,
            max_depth=12,
            min_samples_leaf=20,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
    }

    metrics_list = []
    predictions = {}
    fitted_pipelines = {}

    for name, clf in models.items():
        pipe = Pipeline([("prep", preprocessor), ("clf", clf)])
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        y_prob = pipe.predict_proba(X_test)[:, 1]
        metrics_list.append(evaluate_model(name, y_test, y_pred, y_prob))
        predictions[name] = {"y_pred": y_pred, "y_prob": y_prob}
        fitted_pipelines[name] = pipe

    comp_df = pd.DataFrame(metrics_list)
    comp_df.to_csv(outputs_dir / "model_comparison.csv", index=False)

    # Subgroup evaluation for Logistic Regression & Random Forest
    test_df = df.iloc[test_idx].copy()
    test_df["prob_lr"] = predictions["Logistic Regression (Balanced)"]["y_prob"]
    test_df["prob_rf"] = predictions["Random Forest (Balanced)"]["y_prob"]

    subgroup_rows = []
    for group_col in ["age_cohort", "gender", "race"]:
        for val, sub in test_df.groupby(group_col):
            if len(sub) < 200 or sub["readmitted_30d"].nunique() < 2:
                continue
            subgroup_rows.append({
                "subgroup_dimension": group_col,
                "subgroup_value": val,
                "test_encounters": int(len(sub)),
                "readmission_rate_pct": round(100.0 * sub["readmitted_30d"].mean(), 2),
                "lr_roc_auc": round(float(roc_auc_score(sub["readmitted_30d"], sub["prob_lr"])), 4),
                "rf_roc_auc": round(float(roc_auc_score(sub["readmitted_30d"], sub["prob_rf"])), 4),
            })
    pd.DataFrame(subgroup_rows).to_csv(outputs_dir / "subgroup_metrics.csv", index=False)

    # Feature importance / coefficients
    lr_pipe = fitted_pipelines["Logistic Regression (Balanced)"]
    rf_pipe = fitted_pipelines["Random Forest (Balanced)"]
    feature_names = lr_pipe.named_steps["prep"].get_feature_names_out()
    lr_coefs = lr_pipe.named_steps["clf"].coef_[0]
    rf_imps = rf_pipe.named_steps["clf"].feature_importances_

    fi_df = pd.DataFrame({
        "feature": [f.replace("num__", "").replace("cat__", "") for f in feature_names],
        "lr_std_coef": np.round(lr_coefs, 4),
        "lr_abs_coef": np.round(np.abs(lr_coefs), 4),
        "rf_importance": np.round(rf_imps, 4),
    }).sort_values("rf_importance", ascending=False)
    fi_df.to_csv(outputs_dir / "feature_importance.csv", index=False)

    # Visualizations
    set_consulting_style()
    palette = {
        "Dummy Classifier (Baseline)": SLATE,
        "Logistic Regression (Balanced)": NAVY,
        "Random Forest (Balanced)": TEAL,
    }

    # 1. ROC Curve
    fig, ax = plt.subplots(figsize=(7.2, 5.5))
    for name, pred_dict in predictions.items():
        fpr, tpr, _ = roc_curve(y_test, pred_dict["y_prob"])
        auc_val = roc_auc_score(y_test, pred_dict["y_prob"])
        ax.plot(fpr, tpr, label=f"{name} (AUC = {auc_val:.3f})", color=palette[name], linewidth=2.2)
    ax.plot([0, 1], [0, 1], linestyle="--", color=LIGHT_GREY, linewidth=1.2)
    ax.set_title(f"ROC Curve — 30-Day Readmission Prediction (Test n = {len(y_test):,})")
    ax.set_xlabel("False Positive Rate (1 - Specificity)")
    ax.set_ylabel("True Positive Rate (Recall)")
    ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(visuals_dir / "roc_curve.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 2. Precision-Recall Curve
    fig, ax = plt.subplots(figsize=(7.2, 5.5))
    baseline_prevalence = float(y_test.mean())
    for name, pred_dict in predictions.items():
        prec, rec, _ = precision_recall_curve(y_test, pred_dict["y_prob"])
        ap_val = average_precision_score(y_test, pred_dict["y_prob"])
        ax.plot(rec, prec, label=f"{name} (PR-AUC = {ap_val:.3f})", color=palette[name], linewidth=2.2)
    ax.axhline(baseline_prevalence, linestyle="--", color=RED_ACCENT, linewidth=1.3, label=f"Test Prevalence ({baseline_prevalence:.3f})")
    ax.set_title(f"Precision-Recall Curve — 30-Day Readmission (Test n = {len(y_test):,})")
    ax.set_xlabel("Recall (Sensitivity)")
    ax.set_ylabel("Precision (PPV)")
    ax.legend(loc="upper right")
    plt.tight_layout()
    fig.savefig(visuals_dir / "precision_recall_curve.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 3. Confusion Matrices (LR vs RF)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for ax, name in zip(axes, ["Logistic Regression (Balanced)", "Random Forest (Balanced)"]):
        cm = confusion_matrix(y_test, predictions[name]["y_pred"])
        im = ax.imshow(cm, cmap="Blues")
        ax.set_title(name)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred: 0", "Pred: 1"])
        ax.set_yticklabels(["Actual: 0", "Actual: 1"])
        thresh = cm.max() / 2.0
        for i in range(2):
            for j in range(2):
                ax.text(
                    j, i, f"{cm[i, j]:,}",
                    ha="center", va="center", fontsize=11, fontweight="bold",
                    color="white" if cm[i, j] > thresh else NAVY,
                )
    fig.suptitle(f"Confusion Matrices on Patient-Grouped Test Set (n = {len(y_test):,})", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(visuals_dir / "confusion_matrix.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 4. Calibration & Top 12 Random Forest Feature Importances
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    for name in ["Logistic Regression (Balanced)", "Random Forest (Balanced)"]:
        prob_true, prob_pred = calibration_curve(y_test, predictions[name]["y_prob"], n_bins=10, strategy="quantile")
        axes[0].plot(prob_pred, prob_true, marker="o", label=name, color=palette[name], linewidth=2)
    axes[0].plot([0, 1], [0, 1], linestyle="--", color=SLATE, label="Perfect Calibration")
    axes[0].set_title("Probability Calibration (Balanced Class Weights)")
    axes[0].set_xlabel("Mean Predicted Probability")
    axes[0].set_ylabel("Observed Fraction of 30-Day Readmissions")
    axes[0].legend(loc="upper left", fontsize=8.5)

    top_fi = fi_df.head(12).sort_values("rf_importance", ascending=True)
    axes[1].barh(top_fi["feature"], top_fi["rf_importance"], color=TEAL)
    axes[1].set_title("Top 12 Predictors (Random Forest Importance)")
    axes[1].set_xlabel("Gini Importance")
    plt.tight_layout()
    fig.savefig(visuals_dir / "calibration_and_importance.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "split_strategy": "GroupShuffleSplit(test_size=0.20, random_state=42) by patient_nbr",
        "train_encounters": int(len(X_train)),
        "test_encounters": int(len(X_test)),
        "train_patients": int(len(train_patients)),
        "test_patients": int(len(test_patients)),
        "patient_overlap": int(overlap),
        "train_positive_rate_pct": round(100.0 * float(y_train.mean()), 2),
        "test_positive_rate_pct": round(100.0 * float(y_test.mean()), 2),
        "models": metrics_list,
    }
    (outputs_dir / "model_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Predictive modelling complete: metrics, subgroup checks, and 4 charts saved.")
    return summary


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    run_predictive_modelling()
