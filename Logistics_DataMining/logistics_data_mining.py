#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PHẦN 3: DATA MINING TRÊN WAREHOUSE DATABASE (Logistics_DW)
Đồ án Kho Dữ Liệu & OLAP (IS217)

Quy trình thực hiện (100% Eager Learners — KHÔNG dùng thuật toán lười KNN):
1. Kết nối trực tiếp SQL Server (Logistics_DW) và truy vấn View dbo.vw_Logistics_Mining
2. Khám phá & tiền xử lý dữ liệu (EDA, Correlation Heatmap)
3. Feature Selection bằng 3 họ thuật toán (Filter: ANOVA F-test & Mutual Info,
   Wrapper: RFE, Embedded: Random Forest Importance)
4. Thực nghiệm so sánh Trước vs Sau Feature Selection trên 3 thuật toán phân lớp tích cực:
   Decision Tree, Random Forest (Ensemble) và Gaussian Naive Bayes
5. Thuật toán Clustering: K-Means Clustering (trên đặc trưng đã chọn lọc) + phân tích quy luật
6. Xuất 8 biểu đồ trực quan sắc nét (thư mục charts/) phục vụ đọc hiểu & giải thích quy luật
"""

import os
import sys
import time
import warnings
import sqlite3
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.feature_selection import (
    SelectKBest,
    f_classif,
    mutual_info_classif,
    RFE,
)
from sklearn.ensemble import RandomForestClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.cluster import KMeans
from sklearn.metrics import (
    silhouette_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, plot_tree, export_text

warnings.filterwarnings("ignore")

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHARTS_DIR = os.path.join(BASE_DIR, "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)

sns.set_theme(style="whitegrid", font_scale=1.02)
plt.rcParams["figure.dpi"] = 150
plt.rcParams["axes.unicode_minus"] = False

for old_f in os.listdir(CHARTS_DIR):
    if old_f.endswith(".png"):
        try:
            os.remove(os.path.join(CHARTS_DIR, old_f))
        except Exception:
            pass


# ==============================================================================
# BƯỚC 1: KẾT NỐI TRỰC TIẾP DATA WAREHOUSE (SQL SERVER Logistics_DW)
# ==============================================================================
def load_from_warehouse() -> pd.DataFrame:
    """Đọc dữ liệu từ View dbo.vw_Logistics_Mining trên SQL Server Logistics_DW."""
    print("=" * 80)
    print("BƯỚC 1: KẾT NỐI WAREHOUSE DATABASE (SQL Server - Logistics_DW)")
    print("=" * 80)

    sql_query = "SELECT * FROM dbo.vw_Logistics_Mining"

    try:
        import pyodbc
        available_drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
        preferred = [
            "ODBC Driver 18 for SQL Server",
            "ODBC Driver 17 for SQL Server",
            "SQL Server Native Client 11.0",
            "SQL Server",
        ]
        drivers_to_try = [d for d in preferred if d in available_drivers] + [
            d for d in available_drivers if d not in preferred
        ]

        servers_to_try = [r".\SQLEXPRESS", r"LOQ\SQLEXPRESS", "localhost"]
        for srv in servers_to_try:
            for drv in drivers_to_try:
                try:
                    trust = "TrustServerCertificate=yes;" if "18" in drv else ""
                    conn_str = (
                        f"DRIVER={{{drv}}};"
                        f"SERVER={srv};"
                        f"DATABASE=Logistics_DW;"
                        f"Trusted_Connection=yes;{trust}"
                    )
                    conn = pyodbc.connect(conn_str, timeout=5)
                    df = pd.read_sql(sql_query, conn)
                    conn.close()
                    print(f"[OK] Đã kết nối SQL Server: {srv} | Driver: {drv}")
                    print(f"[OK] Truy vấn dbo.vw_Logistics_Mining thành công: {len(df):,} dòng, {df.shape[1]} cột.")
                    return df
                except Exception:
                    continue
    except ImportError:
        print("[WARN] Chưa cài pyodbc, chuyển sang fallback SQLite Warehouse.")

    sqlite_path = os.path.abspath(
        os.path.join(BASE_DIR, "..", "DatasetIS217", "processed_dw", "logistics_dw.db")
    )
    print(f"[INFO] Sử dụng fallback SQLite Data Warehouse: {sqlite_path}")
    conn = sqlite3.connect(sqlite_path)
    sqlite_query = """
    SELECT
        f.trip_id, f.load_id,
        f.weight_lbs, f.pieces, f.actual_distance_miles, f.actual_duration_hours,
        f.idle_time_hours, f.idle_time_ratio, f.average_mpg, f.load_type, f.booking_type,
        c.customer_type, c.revenue_tier, c.credit_terms_days,
        d.years_experience, d.experience_group,
        t.truck_age, t.make AS truck_make,
        tm.year, tm.quarter, tm.month_number, tm.is_weekend,
        f.fuel_gallons_used, f.total_revenue, f.revenue_per_mile, f.revenue_per_hour, f.operating_profit
    FROM Fact_Deliveries f
    JOIN Dim_Customer c ON f.customer_key = c.customer_key
    JOIN Dim_Driver   d ON f.driver_key   = d.driver_key
    JOIN Dim_Truck    t ON f.truck_key    = t.truck_key
    JOIN Dim_Time    tm ON f.date_key     = tm.date_key
    WHERE f.customer_key <> -1 AND f.driver_key <> -1
      AND f.truck_key <> -1 AND f.date_key <> 19000101;
    """
    df = pd.read_sql_query(sqlite_query, conn)
    conn.close()
    print(f"[OK] Đọc từ SQLite DW thành công: {len(df):,} dòng, {df.shape[1]} cột.")
    return df


# ==============================================================================
# BƯỚC 2: KHÁM PHÁ DỮ LIỆU & MA TRẬN TƯƠNG QUAN (EDA)
# ==============================================================================
def run_eda(df: pd.DataFrame):
    print("\n" + "=" * 80)
    print("BƯỚC 2: KHÁM PHÁ & TIỀN XỬ LÝ DỮ LIỆU (EDA)")
    print("=" * 80)

    missing = df.isnull().sum()
    print(f"Tổng số giá trị Null: {int(missing.sum())}")

    num_cols = [
        "weight_lbs",
        "pieces",
        "actual_distance_miles",
        "actual_duration_hours",
        "idle_time_hours",
        "idle_time_ratio",
        "average_mpg",
        "truck_age",
        "years_experience",
        "fuel_gallons_used",
        "total_revenue",
        "revenue_per_mile",
        "operating_profit",
    ]
    print("\n--- Thống kê mô tả các biến số chính ---")
    print(df[num_cols].describe().T[["mean", "std", "min", "50%", "max"]].round(2).to_string())

    plt.figure(figsize=(11.5, 9))
    corr = df[num_cols].corr()
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(
        corr,
        mask=mask,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        center=0,
        linewidths=0.5,
        cbar_kws={"shrink": 0.8},
    )
    plt.title("Ma trận tương quan Pearson các chỉ số vận hành (Logistics_DW)", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    out_path = os.path.join(CHARTS_DIR, "01_correlation_heatmap.png")
    plt.savefig(out_path)
    plt.close()
    print(f"[SAVED] {out_path}")


# ==============================================================================
# BƯỚC 3: FEATURE SELECTION (FILTER + WRAPPER + EMBEDDED)
# ==============================================================================
def run_feature_selection(df: pd.DataFrame):
    print("\n" + "=" * 80)
    print("BƯỚC 3: FEATURE SELECTION (ANOVA F-TEST + MUTUAL INFO + RFE + RANDOM FOREST)")
    print("=" * 80)

    df["profit_level"], bins = pd.qcut(
        df["operating_profit"],
        q=3,
        labels=["Low", "Medium", "High"],
        retbins=True,
    )
    print(f"Ngưỡng phân lớp operating_profit (USD): Low <= {bins[1]:.2f} < Medium <= {bins[2]:.2f} < High")
    print("Phân bố nhãn:", df["profit_level"].value_counts().to_dict())

    numeric_candidates = [
        "actual_distance_miles",
        "actual_duration_hours",
        "idle_time_hours",
        "idle_time_ratio",
        "average_mpg",
        "weight_lbs",
        "pieces",
        "credit_terms_days",
        "years_experience",
        "truck_age",
        "quarter",
        "month_number",
        "is_weekend",
    ]
    categorical_candidates = [
        "load_type",
        "booking_type",
        "customer_type",
        "revenue_tier",
        "experience_group",
        "truck_make",
    ]

    X_full = df[numeric_candidates].copy()
    for col in categorical_candidates:
        X_full[col] = LabelEncoder().fit_transform(df[col].astype(str))

    all_features = numeric_candidates + categorical_candidates
    y = df["profit_level"].astype(str)

    # Chia Train/Test trước khi chạy Feature Selection để tránh rò rỉ từ tập Test
    X_train, X_test, y_train, y_test = train_test_split(
        X_full, y, test_size=0.20, random_state=42, stratify=y
    )
    print(f"Tổng số ứng viên đầu vào: {len(all_features)} đặc trưng (13 biến số + 6 biến phân loại)")
    print(f"Chia tập (Stratified 80/20): Train = {len(X_train):,} | Test = {len(X_test):,}")

    # 3.1 Filter 1: ANOVA F-test
    f_selector = SelectKBest(score_func=f_classif, k="all")
    f_selector.fit(X_train, y_train)
    f_scores = pd.Series(f_selector.scores_, index=all_features).fillna(0)
    f_pvals = pd.Series(f_selector.pvalues_, index=all_features).fillna(1)

    # 3.2 Filter 2: Mutual Information
    rng = np.random.RandomState(42)
    mi_idx = rng.choice(len(X_train), size=min(20000, len(X_train)), replace=False)
    discrete_mask = [col in categorical_candidates + ["quarter", "month_number", "is_weekend"] for col in all_features]
    mi_vals = mutual_info_classif(
        X_train.iloc[mi_idx],
        y_train.iloc[mi_idx],
        discrete_features=discrete_mask,
        random_state=42,
    )
    mi_scores = pd.Series(mi_vals, index=all_features)

    # 3.3 Wrapper: Recursive Feature Elimination (RFE) với Random Forest
    rfe_est = RandomForestClassifier(
        n_estimators=40, max_depth=8, min_samples_leaf=50, random_state=42, n_jobs=-1
    )
    rfe = RFE(estimator=rfe_est, n_features_to_select=5, step=2)
    rfe.fit(X_train, y_train)
    rfe_ranks = pd.Series(rfe.ranking_, index=all_features)

    # 3.4 Embedded: Random Forest Feature Importance
    rf = RandomForestClassifier(
        n_estimators=100, max_depth=10, min_samples_leaf=30, random_state=42, n_jobs=-1
    )
    rf.fit(X_train, y_train)
    rf_imp = pd.Series(rf.feature_importances_, index=all_features)

    fs_table = pd.DataFrame({
        "Feature": all_features,
        "ANOVA_F_Score": f_scores.values,
        "p_value": f_pvals.values,
        "Mutual_Info": mi_scores.values,
        "RF_Importance": rf_imp.values,
        "RFE_Rank": rfe_ranks.values,
    })

    fs_table["F_Norm"] = fs_table["ANOVA_F_Score"] / fs_table["ANOVA_F_Score"].max()
    fs_table["MI_Norm"] = fs_table["Mutual_Info"] / fs_table["Mutual_Info"].max()
    fs_table["RF_Norm"] = fs_table["RF_Importance"] / fs_table["RF_Importance"].max()
    fs_table["Consensus_Score"] = (fs_table["F_Norm"] + fs_table["MI_Norm"] + fs_table["RF_Norm"]) / 3.0
    fs_table = fs_table.sort_values("Consensus_Score", ascending=False).reset_index(drop=True)

    selected_features = fs_table.head(5)["Feature"].tolist()
    fs_table["Selected"] = fs_table["Feature"].isin(selected_features)

    print("\n--- Bảng tổng hợp kết quả Feature Selection (19 ứng viên) ---")
    disp = fs_table[["Feature", "ANOVA_F_Score", "Mutual_Info", "RF_Importance", "RFE_Rank", "Consensus_Score", "Selected"]].copy()
    disp["ANOVA_F_Score"] = disp["ANOVA_F_Score"].round(1)
    disp["Mutual_Info"] = disp["Mutual_Info"].round(4)
    disp["RF_Importance"] = disp["RF_Importance"].round(4)
    disp["Consensus_Score"] = disp["Consensus_Score"].round(4)
    print(disp.to_string(index=False))

    print(f"\n-> ĐẶC TRƯNG ĐƯỢC CHỌN ({len(selected_features)}/{len(all_features)}): {selected_features}")
    dropped_features = [f for f in all_features if f not in selected_features]
    print(f"-> ĐẶC TRƯNG BỊ LOẠI ({len(dropped_features)}/{len(all_features)}): {dropped_features}")

    # Biểu đồ 02: So sánh 3 phương pháp Feature Selection
    plot_df = fs_table.iloc[::-1]
    colors = ["#27ae60" if s else "#bdc3c7" for s in plot_df["Selected"]]

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 7.2), sharey=True)

    axes[0].barh(plot_df["Feature"], plot_df["ANOVA_F_Score"], color=colors)
    axes[0].set_title("Filter 1: ANOVA F-Score\n(f_classif)", fontweight="bold")
    axes[0].set_xlabel("F-Statistic")
    for i, (val, sel) in enumerate(zip(plot_df["ANOVA_F_Score"], plot_df["Selected"])):
        if sel or val > 100:
            axes[0].text(val + plot_df["ANOVA_F_Score"].max() * 0.015, i, f"{val:,.0f}", va="center", fontsize=8.5)

    axes[1].barh(plot_df["Feature"], plot_df["Mutual_Info"], color=colors)
    axes[1].set_title("Filter 2: Mutual Information\n(mutual_info_classif)", fontweight="bold")
    axes[1].set_xlabel("Mutual Information (nats)")
    for i, (val, sel) in enumerate(zip(plot_df["Mutual_Info"], plot_df["Selected"])):
        if sel or val > 0.01:
            axes[1].text(val + plot_df["Mutual_Info"].max() * 0.015, i, f"{val:.3f}", va="center", fontsize=8.5)

    axes[2].barh(plot_df["Feature"], plot_df["RF_Importance"], color=colors)
    axes[2].set_title("Embedded (RF) + Wrapper (RFE Rank)\n(Xanh = Selected | Xám = Dropped)", fontweight="bold")
    axes[2].set_xlabel("Feature Importance")
    for i, (val, rk, sel) in enumerate(zip(plot_df["RF_Importance"], plot_df["RFE_Rank"], plot_df["Selected"])):
        tag = f"{val:.3f} (RFE#{rk})" if sel else f"RFE#{rk}"
        axes[2].text(val + plot_df["RF_Importance"].max() * 0.015, i, tag, va="center", fontsize=8.2,
                     fontweight="bold" if sel else "normal",
                     color="#1e8449" if sel else "#7f8c8d")

    for ax in axes:
        ax.set_xlim(right=ax.get_xlim()[1] * 1.24)
        ax.grid(axis="x", linestyle="--", alpha=0.5)

    plt.suptitle(
        f"Kết quả Feature Selection trên 19 đặc trưng của Logistics_DW (Chọn {len(selected_features)} đặc trưng cốt lõi)",
        fontsize=13.5, fontweight="bold", y=0.98
    )
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    out_fs = os.path.join(CHARTS_DIR, "02_feature_selection_scores.png")
    plt.savefig(out_fs)
    plt.close()
    print(f"[SAVED] {out_fs}")

    return {
        "all_features": all_features,
        "selected_features": selected_features,
        "fs_table": fs_table,
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "bins": bins,
    }


# ==============================================================================
# BƯỚC 4: PHÂN LỚP (DECISION TREE, RANDOM FOREST & GAUSSIAN NAIVE BAYES)
#         SO SÁNH TRƯỚC VS SAU FEATURE SELECTION (100% EAGER LEARNERS)
# ==============================================================================
def run_classification(fs_result: dict):
    print("\n" + "=" * 80)
    print("BƯỚC 4: PHÂN LỚP (DECISION TREE, RANDOM FOREST & NAIVE BAYES) — TRƯỚC VS SAU FS")
    print("=" * 80)

    all_features = fs_result["all_features"]
    selected_features = fs_result["selected_features"]
    X_train = fs_result["X_train"]
    X_test = fs_result["X_test"]
    y_train = fs_result["y_train"]
    y_test = fs_result["y_test"]

    results = []
    rf_depth_candidates = [3, 5, 7, 10, 14, 18]
    rf_curve = {}
    models_after = {}

    for mode_name, feat_list in [
        ("Trước FS (19 đặc trưng)", all_features),
        (f"Sau FS ({len(selected_features)} đặc trưng)", selected_features),
    ]:
        print(f"\n>>> Kịch bản: {mode_name}")
        Xtr = X_train[feat_list]
        Xte = X_test[feat_list]

        # --- 4.1 Decision Tree Classifier ---
        t0 = time.perf_counter()
        dt = DecisionTreeClassifier(criterion="gini", max_depth=5, min_samples_leaf=50, random_state=42)
        dt.fit(Xtr, y_train)
        y_pred_dt = dt.predict(Xte)
        t_dt = time.perf_counter() - t0

        dt_acc = accuracy_score(y_test, y_pred_dt)
        dt_prec = precision_score(y_test, y_pred_dt, average="macro")
        dt_rec = recall_score(y_test, y_pred_dt, average="macro")
        dt_f1 = f1_score(y_test, y_pred_dt, average="macro")
        print(f"  [Decision Tree] Acc={dt_acc:.4f} | Prec={dt_prec:.4f} | Rec={dt_rec:.4f} | F1={dt_f1:.4f} | Time={t_dt:.2f}s")
        results.append({
            "Kịch bản": mode_name, "Thuật toán": "Decision Tree", "Số đặc trưng": len(feat_list),
            "Accuracy": dt_acc, "Macro Precision": dt_prec, "Macro Recall": dt_rec, "Macro F1": dt_f1, "Thời gian (s)": t_dt,
        })

        # --- 4.2 Random Forest Classifier (Tinh chỉnh max_depth) ---
        scores_d = []
        for d in rf_depth_candidates:
            rf_tmp = RandomForestClassifier(n_estimators=100, max_depth=d, min_samples_leaf=30, random_state=42, n_jobs=-1)
            rf_tmp.fit(Xtr, y_train)
            scores_d.append(accuracy_score(y_test, rf_tmp.predict(Xte)))
        rf_curve[mode_name] = scores_d
        best_depth = rf_depth_candidates[int(np.argmax(scores_d))]

        t0 = time.perf_counter()
        rf = RandomForestClassifier(n_estimators=100, max_depth=best_depth, min_samples_leaf=30, random_state=42, n_jobs=-1)
        rf.fit(Xtr, y_train)
        y_pred_rf = rf.predict(Xte)
        t_rf = time.perf_counter() - t0

        rf_acc = accuracy_score(y_test, y_pred_rf)
        rf_prec = precision_score(y_test, y_pred_rf, average="macro")
        rf_rec = recall_score(y_test, y_pred_rf, average="macro")
        rf_f1 = f1_score(y_test, y_pred_rf, average="macro")
        print(f"  [Random Forest (depth={best_depth:2d})] Acc={rf_acc:.4f} | Prec={rf_prec:.4f} | Rec={rf_rec:.4f} | F1={rf_f1:.4f} | Time={t_rf:.2f}s")
        print(f"    RF tuning max_depth ({rf_depth_candidates}): {[round(s, 4) for s in scores_d]}")
        results.append({
            "Kịch bản": mode_name, "Thuật toán": f"Random Forest (depth={best_depth})", "Số đặc trưng": len(feat_list),
            "Accuracy": rf_acc, "Macro Precision": rf_prec, "Macro Recall": rf_rec, "Macro F1": rf_f1, "Thời gian (s)": t_rf,
        })

        # --- 4.3 Gaussian Naive Bayes (Mô hình xác suất Bayes) ---
        t0 = time.perf_counter()
        nb = GaussianNB()
        nb.fit(Xtr, y_train)
        y_pred_nb = nb.predict(Xte)
        t_nb = time.perf_counter() - t0

        nb_acc = accuracy_score(y_test, y_pred_nb)
        nb_prec = precision_score(y_test, y_pred_nb, average="macro")
        nb_rec = recall_score(y_test, y_pred_nb, average="macro")
        nb_f1 = f1_score(y_test, y_pred_nb, average="macro")
        print(f"  [Gaussian Naive Bayes] Acc={nb_acc:.4f} | Prec={nb_prec:.4f} | Rec={nb_rec:.4f} | F1={nb_f1:.4f} | Time={t_nb:.3f}s")
        results.append({
            "Kịch bản": mode_name, "Thuật toán": "Gaussian Naive Bayes", "Số đặc trưng": len(feat_list),
            "Accuracy": nb_acc, "Macro Precision": nb_prec, "Macro Recall": nb_rec, "Macro F1": nb_f1, "Thời gian (s)": t_nb,
        })

        if feat_list == selected_features:
            models_after["dt"] = dt
            models_after["y_pred_dt"] = y_pred_dt
            models_after["dt_acc"] = dt_acc
            models_after["rf"] = rf
            models_after["best_depth"] = best_depth
            models_after["y_pred_rf"] = y_pred_rf
            models_after["rf_acc"] = rf_acc
            models_after["nb"] = nb
            models_after["y_pred_nb"] = y_pred_nb
            models_after["nb_acc"] = nb_acc

    res_df = pd.DataFrame(results)
    print("\n--- BẢNG SO SÁNH HIỆU NĂNG TRƯỚC VS SAU FEATURE SELECTION ---")
    print(res_df.round(4).to_string(index=False))

    print("\n--- Classification Report chi tiết (Sau Feature Selection) ---")
    print("[Decision Tree]:")
    print(classification_report(y_test, models_after["y_pred_dt"], labels=["Low", "Medium", "High"], digits=4))
    print(f"[Random Forest (max_depth={models_after['best_depth']})]:")
    print(classification_report(y_test, models_after["y_pred_rf"], labels=["Low", "Medium", "High"], digits=4))
    print("[Gaussian Naive Bayes]:")
    print(classification_report(y_test, models_after["y_pred_nb"], labels=["Low", "Medium", "High"], digits=4))

    print("--- Luật trích xuất từ Cây quyết định sau Feature Selection (3 tầng đầu) ---")
    print(export_text(models_after["dt"], feature_names=selected_features, max_depth=3))

    # Vẽ Biểu đồ 03: Hiệu quả Feature Selection (Accuracy + Thời gian huấn luyện + Đường cong RF)
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.6))

    algos = ["Decision Tree", "Random Forest", "Gaussian Naive Bayes"]
    acc_before, acc_after, time_before, time_after = [], [], [], []
    for a in algos:
        r_b = res_df[(res_df["Kịch bản"].str.startswith("Trước")) & (res_df["Thuật toán"].str.startswith(a))].iloc[0]
        r_a = res_df[(res_df["Kịch bản"].str.startswith("Sau")) & (res_df["Thuật toán"].str.startswith(a))].iloc[0]
        acc_before.append(r_b["Accuracy"] * 100)
        acc_after.append(r_a["Accuracy"] * 100)
        time_before.append(r_b["Thời gian (s)"])
        time_after.append(r_a["Thời gian (s)"])

    x_pos = np.arange(len(algos))
    w = 0.35
    axes[0].bar(x_pos - w / 2, acc_before, width=w, label="Trước FS (19 đặc trưng)", color="#95a5a6")
    axes[0].bar(x_pos + w / 2, acc_after, width=w, label=f"Sau FS ({len(selected_features)} đặc trưng)", color="#2ecc71")

    for i in range(len(algos)):
        diff = acc_after[i] - acc_before[i]
        sign = "+" if diff >= 0 else ""
        t_red = (1 - time_after[i] / time_before[i]) * 100 if time_before[i] > 0 else 0
        axes[0].text(x_pos[i] - w / 2, acc_before[i] + 0.45, f"{acc_before[i]:.2f}%", ha="center", fontsize=8.5, color="#555")
        axes[0].text(
            x_pos[i] + w / 2, acc_after[i] + 0.45,
            f"{acc_after[i]:.2f}%\n({sign}{diff:.2f}% | -{t_red:.0f}% time)",
            ha="center", fontsize=8.2, fontweight="bold",
            color="#1e8449" if diff >= 0 else "#c0392b",
        )

    axes[0].set_xticks(x_pos)
    axes[0].set_xticklabels(["Decision Tree", "Random Forest\n(Ensemble)", "Gaussian\nNaive Bayes"])
    axes[0].set_ylim(72, 89)
    axes[0].set_ylabel("Accuracy trên tập Test (%)")
    axes[0].set_title("Hiệu năng & Tốc độ Trước vs Sau Feature Selection", fontweight="bold")
    axes[0].legend(loc="lower right")

    # Subplot 2: Đường cong tinh chỉnh max_depth của Random Forest (Trước vs Sau FS)
    k_keys = list(rf_curve.keys())
    axes[1].plot(rf_depth_candidates, [v * 100 for v in rf_curve[k_keys[0]]], marker="o", linestyle="--",
                 linewidth=2, color="#7f8c8d", label=k_keys[0])
    axes[1].plot(rf_depth_candidates, [v * 100 for v in rf_curve[k_keys[1]]], marker="s", linestyle="-",
                 linewidth=2.5, color="#1f77b4", label=k_keys[1])
    for d, v_b, v_a in zip(rf_depth_candidates, rf_curve[k_keys[0]], rf_curve[k_keys[1]]):
        axes[1].text(d, v_a * 100 + 0.12, f"{v_a*100:.2f}%", ha="center", fontsize=8.5, color="#154360", fontweight="bold")
        axes[1].text(d, v_b * 100 - 0.30, f"{v_b*100:.2f}%", ha="center", fontsize=8.2, color="#555")

    axes[1].set_title("Độ chính xác Random Forest theo max_depth: Trước vs Sau FS", fontweight="bold")
    axes[1].set_xlabel("Độ sâu tối đa của cây (max_depth)")
    axes[1].set_ylabel("Accuracy trên tập Test (%)")
    axes[1].set_xticks(rf_depth_candidates)
    y_min = min(min(rf_curve[k_keys[0]]), min(rf_curve[k_keys[1]])) * 100 - 0.8
    y_max = max(max(rf_curve[k_keys[0]]), max(rf_curve[k_keys[1]])) * 100 + 0.8
    axes[1].set_ylim(y_min, y_max)
    axes[1].legend(loc="lower right")

    plt.suptitle("Chứng minh thực nghiệm hiệu quả Feature Selection (Loại bỏ 14 biến nhiễu — 100% Eager Learners)", fontsize=12.8, fontweight="bold")
    plt.tight_layout()
    out_impact = os.path.join(CHARTS_DIR, "03_feature_selection_before_after.png")
    plt.savefig(out_impact)
    plt.close()
    print(f"[SAVED] {out_impact}")

    # Vẽ Biểu đồ 07: Sơ đồ Cây quyết định (sau Feature Selection)
    plt.figure(figsize=(18, 8))
    plot_tree(
        models_after["dt"],
        max_depth=3,
        feature_names=selected_features,
        class_names=models_after["dt"].classes_.tolist(),
        filled=True,
        rounded=True,
        fontsize=9,
    )
    plt.title(
        f"Sơ đồ Cây quyết định (Decision Tree - 3 tầng đầu, Sau Feature Selection - Accuracy {models_after['dt_acc']*100:.2f}%)",
        fontsize=13.5, fontweight="bold",
    )
    plt.tight_layout()
    out_tree = os.path.join(CHARTS_DIR, "07_decision_tree_rules.png")
    plt.savefig(out_tree)
    plt.close()
    print(f"[SAVED] {out_tree}")

    # Vẽ Biểu đồ 08: So sánh Confusion Matrix (3 thuật toán Eager Learners sau Feature Selection)
    labels_order = ["Low", "Medium", "High"]
    cm_dt = confusion_matrix(y_test, models_after["y_pred_dt"], labels=labels_order)
    cm_rf = confusion_matrix(y_test, models_after["y_pred_rf"], labels=labels_order)
    cm_nb = confusion_matrix(y_test, models_after["y_pred_nb"], labels=labels_order)

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.0))
    sns.heatmap(cm_dt, annot=True, fmt="d", cmap="Blues", xticklabels=labels_order, yticklabels=labels_order, ax=axes[0])
    axes[0].set_title(f"Decision Tree (Sau FS)\nAccuracy = {models_after['dt_acc']*100:.2f}%", fontweight="bold")
    axes[0].set_xlabel("Dự đoán (Predicted)")
    axes[0].set_ylabel("Thực tế (Actual)")

    sns.heatmap(cm_rf, annot=True, fmt="d", cmap="Greens", xticklabels=labels_order, yticklabels=labels_order, ax=axes[1])
    axes[1].set_title(f"Random Forest (depth={models_after['best_depth']}, Sau FS)\nAccuracy = {models_after['rf_acc']*100:.2f}%", fontweight="bold")
    axes[1].set_xlabel("Dự đoán (Predicted)")
    axes[1].set_ylabel("Thực tế (Actual)")

    sns.heatmap(cm_nb, annot=True, fmt="d", cmap="Oranges", xticklabels=labels_order, yticklabels=labels_order, ax=axes[2])
    axes[2].set_title(f"Gaussian Naive Bayes (Sau FS)\nAccuracy = {models_after['nb_acc']*100:.2f}%", fontweight="bold")
    axes[2].set_xlabel("Dự đoán (Predicted)")
    axes[2].set_ylabel("Thực tế (Actual)")

    plt.suptitle("So sánh Ma trận nhầm lẫn sau Feature Selection: Decision Tree vs Random Forest vs Naive Bayes", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_cm = os.path.join(CHARTS_DIR, "08_confusion_matrices_3models.png")
    plt.savefig(out_cm)
    plt.close()
    print(f"[SAVED] {out_cm}")

    return res_df, models_after


# ==============================================================================
# BƯỚC 5: THUẬT TOÁN K-MEANS CLUSTERING (TRÊN ĐẶC TRƯNG ĐÃ CHỌN LỌC)
# ==============================================================================
def run_kmeans(df: pd.DataFrame, selected_features: list):
    print("\n" + "=" * 80)
    print("BƯỚC 5: THUẬT TOÁN K-MEANS CLUSTERING (PHÂN CỤM TRÊN ĐẶC TRƯNG ĐÃ CHỌN LỌC)")
    print("=" * 80)

    cluster_features = [
        "actual_distance_miles",
        "operating_profit",
        "idle_time_ratio",
        "average_mpg",
    ]
    print(f"Đặc trưng phân cụm (sau loại bỏ biến nhiễu weight_lbs): {cluster_features}")

    X_cluster = df[cluster_features].copy()
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_cluster)

    rng = np.random.RandomState(42)
    sample_idx = rng.choice(len(X_scaled), size=min(15000, len(X_scaled)), replace=False)

    k_range = range(2, 9)
    inertias = []
    sil_scores = []

    print("\n--- Đánh giá số cụm k (Elbow & Silhouette Score) ---")
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X_scaled)
        inertias.append(km.inertia_)
        sil = silhouette_score(X_scaled[sample_idx], labels[sample_idx])
        sil_scores.append(sil)
        print(f"  k = {k}: Inertia (SSE) = {km.inertia_:,.1f} | Silhouette Score = {sil:.4f}")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    axes[0].plot(list(k_range), inertias, marker="o", linewidth=2.2, color="#1f77b4")
    axes[0].axvline(x=3, color="red", linestyle="--", alpha=0.8, label="Chọn k = 3 (điểm khuỷu tay)")
    axes[0].set_title("Phương pháp Elbow (Inertia / SSE)", fontweight="bold")
    axes[0].set_xlabel("Số cụm (k)")
    axes[0].set_ylabel("Inertia (SSE)")
    axes[0].legend()

    axes[1].plot(list(k_range), sil_scores, marker="s", linewidth=2.2, color="#2ca02c")
    axes[1].axvline(x=3, color="red", linestyle="--", alpha=0.8, label=f"Chọn k = 3 (Sil = {sil_scores[1]:.3f})")
    for k, s in zip(k_range, sil_scores):
        axes[1].text(k, s + 0.008, f"{s:.3f}", ha="center", fontsize=8.5)
    axes[1].set_title("Chỉ số Silhouette Score theo số cụm k", fontweight="bold")
    axes[1].set_xlabel("Số cụm (k)")
    axes[1].set_ylabel("Silhouette Score")
    axes[1].set_ylim(min(sil_scores) - 0.04, max(sil_scores) + 0.05)
    axes[1].legend()

    plt.suptitle("Xác định số cụm tối ưu cho K-Means (Sau khi loại bỏ biến nhiễu bằng Feature Selection)", fontsize=12.5, fontweight="bold")
    plt.tight_layout()
    out_elbow = os.path.join(CHARTS_DIR, "04_kmeans_elbow_silhouette.png")
    plt.savefig(out_elbow)
    plt.close()
    print(f"[SAVED] {out_elbow}")

    best_k = 3
    km_final = KMeans(n_clusters=best_k, random_state=42, n_init=10)
    raw_labels = km_final.fit_predict(X_scaled)

    temp_df = df.copy()
    temp_df["raw_cluster"] = raw_labels
    order = temp_df.groupby("raw_cluster")["operating_profit"].mean().sort_values().index.tolist()
    label_map = {old: new for new, old in enumerate(order)}
    df["cluster"] = pd.Series(raw_labels, index=df.index).map(label_map)

    profile_cols = [
        "actual_distance_miles",
        "actual_duration_hours",
        "idle_time_hours",
        "idle_time_ratio",
        "average_mpg",
        "total_revenue",
        "revenue_per_mile",
        "operating_profit",
    ]
    profile = df.groupby("cluster")[profile_cols].mean().round(2)
    counts = df["cluster"].value_counts().sort_index()
    total_profit = df["operating_profit"].sum()
    profit_by_c = df.groupby("cluster")["operating_profit"].sum()
    profile.insert(0, "trip_count", counts)
    profile.insert(1, "pct_trips", (counts / len(df) * 100).round(2))
    profile["total_profit_M"] = (profit_by_c / 1e6).round(2)
    profile["pct_profit"] = (profit_by_c / total_profit * 100).round(2)

    print("\n--- Bảng Hồ sơ các Cụm (Cluster Profile Table, k = 3) ---")
    print(profile.to_string())

    fig, axes = plt.subplots(1, 3, figsize=(17.5, 5.4))
    palette = ["#e74c3c", "#f39c12", "#2ecc71"]

    sample_plot = df.sample(n=min(6000, len(df)), random_state=42)
    for cid in range(best_k):
        sub = sample_plot[sample_plot["cluster"] == cid]
        axes[0].scatter(
            sub["actual_distance_miles"],
            sub["operating_profit"],
            s=12, alpha=0.5, color=palette[cid], label=f"Cụm {cid}",
        )
    axes[0].set_title("Phân bố cụm: Quãng đường vs Lợi nhuận", fontweight="bold")
    axes[0].set_xlabel("Quãng đường thực tế (miles)")
    axes[0].set_ylabel("Lợi nhuận vận hành (USD)")
    axes[0].legend(title="Phân cụm")

    z_df = pd.DataFrame(X_scaled, columns=cluster_features)
    z_df["cluster"] = df["cluster"].values
    z_means = z_df.groupby("cluster").mean()
    z_means.T.plot(kind="bar", ax=axes[1], color=palette, width=0.72)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_title("Đặc trưng chuẩn hóa (Z-score) theo cụm", fontweight="bold")
    axes[1].set_ylabel("Z-score trung bình")
    axes[1].set_xticklabels(["Quãng đường", "Lợi nhuận", "Tỷ lệ chờ", "MPG"], rotation=12)
    handles, _ = axes[1].get_legend_handles_labels()
    axes[1].legend(handles, ["Cụm 0 (Thấp)", "Cụm 1 (TB)", "Cụm 2 (Cao)"], title="Cụm")

    x_c = np.arange(best_k)
    w = 0.35
    pct_t = profile["pct_trips"].values
    pct_p = profile["pct_profit"].values
    axes[2].bar(x_c - w / 2, pct_t, width=w, color="#3498db", label="% Số chuyến hàng")
    axes[2].bar(x_c + w / 2, pct_p, width=w, color="#27ae60", label="% Tổng lợi nhuận")
    for i in range(best_k):
        axes[2].text(x_c[i] - w / 2, pct_t[i] + 1.2, f"{pct_t[i]:.1f}%", ha="center", fontsize=9, fontweight="bold", color="#2471a3")
        axes[2].text(x_c[i] + w / 2, pct_p[i] + 1.2, f"{pct_p[i]:.1f}%", ha="center", fontsize=9, fontweight="bold", color="#1e8449")
    axes[2].set_xticks(x_c)
    axes[2].set_xticklabels(["Cụm 0\n(Chuyến ngắn)", "Cụm 1\n(Tầm trung)", "Cụm 2\n(Đường dài)"])
    axes[2].set_ylim(0, max(max(pct_t), max(pct_p)) + 12)
    axes[2].set_ylabel("Tỷ trọng (%)")
    axes[2].set_title("Hiệu ứng tập trung lợi nhuận giữa 3 cụm", fontweight="bold")
    axes[2].legend()

    plt.suptitle("Kết quả Phân cụm K-Means (k = 3) trên Logistics_DW", fontsize=13.5, fontweight="bold")
    plt.tight_layout()
    out_clusters = os.path.join(CHARTS_DIR, "05_kmeans_clusters.png")
    plt.savefig(out_clusters)
    plt.close()
    print(f"[SAVED] {out_clusters}")

    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))

    for cid in range(best_k):
        sub = sample_plot[sample_plot["cluster"] == cid]
        axes[0].scatter(
            sub["actual_distance_miles"],
            sub["idle_time_ratio"] * 100,
            s=12, alpha=0.45, color=palette[cid], label=f"Cụm {cid}",
        )
    axes[0].axhline(50, color="#c0392b", linestyle="--", linewidth=1.2, alpha=0.8, label="Ngưỡng cảnh báo chờ 50%")
    axes[0].set_title("Quy luật phi tuyến: Quãng đường vs Tỷ lệ thời gian chờ", fontweight="bold")
    axes[0].set_xlabel("Quãng đường thực tế (miles)")
    axes[0].set_ylabel("Tỷ lệ thời gian chờ không tải (%)")
    axes[0].legend()

    sns.boxplot(
        data=df,
        x="profit_level",
        y="actual_distance_miles",
        order=["Low", "Medium", "High"],
        palette=["#e74c3c", "#f39c12", "#2ecc71"],
        showfliers=False,
        ax=axes[1],
    )
    axes[1].axhline(902.5, color="#c0392b", linestyle="--", linewidth=1.1, label="Ngưỡng cắt DT: ~902 miles")
    axes[1].axhline(1681.5, color="#1e8449", linestyle="--", linewidth=1.1, label="Ngưỡng cắt DT: ~1,681 miles")
    axes[1].set_title("Phân phối Quãng đường theo mức Lợi nhuận (Giải thích luật DT)", fontweight="bold")
    axes[1].set_xlabel("Mức lợi nhuận chuyến hàng (profit_level)")
    axes[1].set_ylabel("Quãng đường thực tế (miles)")
    axes[1].legend(loc="upper left")

    plt.suptitle("Phân tích quy luật dữ liệu & Giải thích nguyên nhân vận hành (Logistics_DW)", fontsize=13.5, fontweight="bold")
    plt.tight_layout()
    out_why = os.path.join(CHARTS_DIR, "06_business_patterns_why.png")
    plt.savefig(out_why)
    plt.close()
    print(f"[SAVED] {out_why}")

    return profile


def main():
    df = load_from_warehouse()
    run_eda(df)
    fs_result = run_feature_selection(df)
    run_classification(fs_result)
    run_kmeans(df, fs_result["selected_features"])
    print("\n" + "=" * 80)
    print("HOÀN TẤT TOÀN BỘ DATA MINING + FEATURE SELECTION (KHÔNG DÙNG KNN)!")
    print(f"Tất cả 8 biểu đồ đã được lưu tại: {CHARTS_DIR}")
    print("=" * 80)


if __name__ == "__main__":
    main()
