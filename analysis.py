#!/usr/bin/env python3
"""
Sales & Profit Analysis — Sample Superstore
Project directed by Jaziba Luqman.

Downloads the public Sample Superstore mirror only if a local raw file is not
supplied. The raw CSV is not redistributed in this project because the mirror
has no clear licence file; derived summaries, code and charts are saved instead.

Usage:
    python analysis.py
    python analysis.py --input /path/to/superstore.csv
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
CHART_DIR = BASE / "charts"
DASH_DIR = BASE / "dashboard"
SOURCE_URL = "https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv"
SOURCE_REPO = "https://github.com/leonism/sample-superstore"
FORECASTING_EXTRACT_URL = "https://www.kaggle.com/datasets/rohitsahoo/sales-forecasting"
FULL_DATASET_REFERENCE = "https://www.kaggle.com/datasets/vivek468/superstore-dataset-final"

NAVY = "#14213D"
TEAL = "#0E7C7B"
GOLD = "#C9A227"
RED = "#B42318"
GREY = "#667085"
LIGHT = "#EEF2F6"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#D0D5DD",
    "axes.grid": True,
    "grid.color": "#EAECF0",
    "font.family": "DejaVu Sans",
    "axes.titlesize": 13,
    "axes.labelsize": 10,
})


def money(x: float) -> str:
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.2f}"


def pct(x: float) -> str:
    return f"{x:.2%}"


def download_if_needed(path: Path) -> Path:
    if path.exists() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading public Sample Superstore mirror to {path} ...")
    urllib.request.urlretrieve(SOURCE_URL, path)
    return path


def load_and_clean(raw_path: Path):
    raw_bytes = raw_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    raw = pd.read_csv(raw_path, low_memory=False)
    raw_shape = raw.shape

    # The mirror concatenates Orders + People + Returns. Non-order rows have
    # no Sales/Order Date/Category and include people/return labels in the
    # first two columns. Keep only genuine order lines.
    valid_mask = raw["Sales"].notna() & raw["Order Date"].notna() & raw["Category"].notna()
    df = raw.loc[valid_mask].copy()
    non_order_rows = int((~valid_mask).sum())

    # Formatting pass: trim labels, parse dates, coerce numerics.
    text_cols = [
        "Order ID", "Ship Mode", "Customer ID", "Customer Name", "Segment",
        "Country", "City", "State", "Region", "Product ID", "Category",
        "Sub-Category", "Product Name",
    ]
    whitespace_before = {}
    for col in text_cols:
        whitespace_before[col] = int((df[col].astype(str) != df[col].astype(str).str.strip()).sum())
        df[col] = df[col].astype(str).str.strip()
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], errors="coerce")
    for col in ["Row ID", "Postal Code", "Sales", "Quantity", "Discount", "Profit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    business_cols = [c for c in df.columns if c != "Row ID"]
    exact_dupes = int(df.duplicated().sum())
    business_dupes = int(df.duplicated(subset=business_cols).sum())
    # Retained deliberately: Row IDs differ and there is no source evidence
    # that one is an error rather than two identical order lines. Sensitivity
    # totals are reported in validation.json.
    deduped = df.drop_duplicates(subset=business_cols)

    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Order Year"] = df["Order Date"].dt.year
    df["Profit Margin"] = df["Profit"] / df["Sales"]
    df["Is Loss Line"] = df["Profit"] < 0

    def band(d: float) -> str:
        if d == 0:
            return "0%"
        if d <= 0.10:
            return "1–10%"
        if d <= 0.20:
            return "11–20%"
        if d <= 0.30:
            return "21–30%"
        return "31%+"

    df["Discount Band"] = df["Discount"].map(band)
    band_order = ["0%", "1–10%", "11–20%", "21–30%", "31%+"]
    df["Discount Band"] = pd.Categorical(df["Discount Band"], categories=band_order, ordered=True)

    validation = {
        "source_url": SOURCE_URL,
        "source_repo": SOURCE_REPO,
        "forecasting_extract_url": FORECASTING_EXTRACT_URL,
        "full_dataset_reference": FULL_DATASET_REFERENCE,
        "raw_sha256": sha256,
        "raw_rows": int(raw_shape[0]),
        "raw_columns": int(raw_shape[1]),
        "non_order_rows_removed": non_order_rows,
        "clean_order_lines": int(len(df)),
        "clean_columns_original": int(raw_shape[1]),
        "distinct_orders": int(df["Order ID"].nunique()),
        "distinct_customers": int(df["Customer ID"].nunique()),
        "distinct_products": int(df["Product ID"].nunique()),
        "order_date_min": str(df["Order Date"].min().date()),
        "order_date_max": str(df["Order Date"].max().date()),
        "ship_date_min": str(df["Ship Date"].min().date()),
        "ship_date_max": str(df["Ship Date"].max().date()),
        "missing_after_cleaning": {c: int(df[c].isna().sum()) for c in raw.columns if df[c].isna().sum()},
        "exact_duplicate_rows": exact_dupes,
        "business_duplicate_rows_excluding_row_id": business_dupes,
        "duplicate_decision": "Retained both rows: Row IDs differ; no source evidence proves either is an error. Sensitivity totals show the effect of dropping one.",
        "totals_if_business_duplicate_dropped": {
            "sales": round(float(deduped["Sales"].sum()), 2),
            "profit": round(float(deduped["Profit"].sum()), 2),
        },
        "whitespace_label_cells_before_trim": {k: v for k, v in whitespace_before.items() if v},
        "label_values": {
            c: sorted(df[c].dropna().unique().tolist())
            for c in ["Segment", "Region", "Category", "Sub-Category", "Ship Mode"]
        },
        "ranges": {
            "sales_min": float(df["Sales"].min()), "sales_max": float(df["Sales"].max()),
            "profit_min": float(df["Profit"].min()), "profit_max": float(df["Profit"].max()),
            "quantity_min": int(df["Quantity"].min()), "quantity_max": int(df["Quantity"].max()),
            "discount_min": float(df["Discount"].min()), "discount_max": float(df["Discount"].max()),
            "discount_values": sorted(df["Discount"].unique().tolist()),
        },
        "invalid_checks": {
            "sales_le_zero": int((df["Sales"] <= 0).sum()),
            "quantity_le_zero": int((df["Quantity"] <= 0).sum()),
            "discount_outside_0_1": int(((df["Discount"] < 0) | (df["Discount"] > 1)).sum()),
            "ship_before_order": int((df["Ship Date"] < df["Order Date"]).sum()),
            "loss_making_lines": int(df["Is Loss Line"].sum()),
        },
    }
    return raw, df, validation


def summarise(df: pd.DataFrame, group: str, sort_by: str = "profit") -> pd.DataFrame:
    out = (
        df.groupby(group, observed=True)
        .agg(
            order_lines=("Order ID", "size"),
            distinct_orders=("Order ID", "nunique"),
            quantity=("Quantity", "sum"),
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            avg_discount=("Discount", "mean"),
            loss_lines=("Is Loss Line", "sum"),
        )
        .reset_index()
        .rename(columns={group: group.lower().replace(" ", "_").replace("-", "_")})
    )
    out["profit_margin"] = out["profit"] / out["sales"]
    out["sales_share"] = out["sales"] / df["Sales"].sum()
    out["profit_share"] = out["profit"] / df["Profit"].sum()
    out["loss_line_share"] = out["loss_lines"] / out["order_lines"]
    return out.sort_values(sort_by, ascending=False).reset_index(drop=True)


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    out = (
        df.groupby("Order Month")
        .agg(order_lines=("Order ID", "size"), distinct_orders=("Order ID", "nunique"),
             sales=("Sales", "sum"), profit=("Profit", "sum"),
             avg_discount=("Discount", "mean"), loss_lines=("Is Loss Line", "sum"))
        .reset_index()
        .rename(columns={"Order Month": "order_month"})
    )
    # Ensure every calendar month in range is present, even if zero.
    full = pd.DataFrame({"order_month": pd.date_range(out["order_month"].min(), out["order_month"].max(), freq="MS")})
    out = full.merge(out, on="order_month", how="left").fillna(
        {"order_lines": 0, "distinct_orders": 0, "sales": 0, "profit": 0, "loss_lines": 0})
    out["profit_margin"] = np.where(out["sales"] > 0, out["profit"] / out["sales"], np.nan)
    out["sales_3m_avg"] = out["sales"].rolling(3).mean()
    out["profit_3m_avg"] = out["profit"].rolling(3).mean()
    out["order_month"] = out["order_month"].dt.strftime("%Y-%m")
    return out


def save_csv(df: pd.DataFrame, name: str) -> Path:
    path = DATA_DIR / name
    df.to_csv(path, index=False, float_format="%.6f")
    return path


def chart_subcategory(sub: pd.DataFrame) -> Path:
    plot = sub.sort_values("profit")
    colours = [RED if v < 0 else TEAL for v in plot["profit"]]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    ax.barh(plot["sub_category"], plot["profit"], color=colours)
    ax.axvline(0, color=NAVY, linewidth=1)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x/1000:,.0f}k"))
    ax.set_xlabel("Total profit")
    ax.set_title("Profit by sub-category: Copiers and Phones carry the business; Tables lose money", loc="left", weight="bold")
    for y, v in enumerate(plot["profit"]):
        ax.text(v + (1800 if v >= 0 else -1800), y, money(v), va="center",
                ha="left" if v >= 0 else "right", fontsize=8)
    ax.set_xlim(plot["profit"].min() * 1.65, plot["profit"].max() * 1.22)
    fig.tight_layout()
    path = CHART_DIR / "01_profit_by_subcategory.png"
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_discount(disc: pd.DataFrame) -> Path:
    order = ["0%", "1–10%", "11–20%", "21–30%", "31%+"]
    plot = disc.set_index("discount_band").loc[order].reset_index()
    colours = [RED if v < 0 else TEAL for v in plot["profit_margin"]]
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    bars = ax.bar(plot["discount_band"], plot["profit_margin"] * 100, color=colours, width=0.62)
    ax.axhline(0, color=NAVY, linewidth=1)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.set_xlabel("Discount band")
    ax.set_ylabel("Profit margin (profit ÷ sales)")
    ax.set_title("Margin turns sharply negative once discounts pass 20%", loc="left", weight="bold")
    for bar, margin, profit in zip(bars, plot["profit_margin"], plot["profit"]):
        y = margin * 100
        ax.text(bar.get_x() + bar.get_width() / 2, y + (1.2 if y >= 0 else -1.2),
                f"{margin:.1%}\n{money(profit)}", ha="center",
                va="bottom" if y >= 0 else "top", fontsize=9)
    ax.set_ylim(min(-42, plot["profit_margin"].min() * 100 - 8), 38)
    fig.tight_layout()
    path = CHART_DIR / "02_margin_by_discount_band.png"
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_monthly(monthly: pd.DataFrame) -> Path:
    dates = pd.to_datetime(monthly["order_month"] + "-01")
    fig, ax = plt.subplots(figsize=(11, 5.8))
    ax.plot(dates, monthly["sales"], color=NAVY, linewidth=1.2, alpha=0.45, label="Monthly sales")
    ax.plot(dates, monthly["sales_3m_avg"], color=NAVY, linewidth=2.6, label="Sales — 3-month average")
    ax.plot(dates, monthly["profit"], color=TEAL, linewidth=1.2, alpha=0.45, label="Monthly profit")
    ax.plot(dates, monthly["profit_3m_avg"], color=TEAL, linewidth=2.6, label="Profit — 3-month average")
    ax.axhline(0, color=GREY, linewidth=0.9)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x/1000:,.0f}k"))
    ax.set_ylabel("Dollars per month")
    ax.set_title("Sales and profit trend, Jan 2015–Dec 2018 (monthly, with 3-month averages)", loc="left", weight="bold")
    ax.legend(frameon=False, ncol=2, loc="upper left")
    fig.autofmt_xdate(rotation=0)
    fig.tight_layout()
    path = CHART_DIR / "03_monthly_sales_profit_trend.png"
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return path


def dashboard_png(df, category, segment, disc, sub, monthly, region, metrics) -> Path:
    fig = plt.figure(figsize=(16, 9))
    gs = fig.add_gridspec(3, 4, height_ratios=[0.72, 1.25, 1.25], hspace=0.55, wspace=0.38)
    fig.patch.set_facecolor("white")
    fig.suptitle("Sales & Profit Analysis — Sample Superstore (2015–2018)", fontsize=19, weight="bold", color=NAVY, x=0.035, ha="left")
    fig.text(0.035, 0.935, "Analysis by Jaziba Luqman  •  Practice dataset — findings describe this dataset, not a live retailer",
             fontsize=10.5, color=GREY)

    kpis = [
        ("Sales", money(metrics["total_sales"])),
        ("Profit", money(metrics["total_profit"])),
        ("Margin", pct(metrics["overall_margin"])),
        ("Orders / lines", f"{metrics['distinct_orders']:,} / {metrics['order_lines']:,}"),
    ]
    for i, (label, value) in enumerate(kpis):
        ax = fig.add_subplot(gs[0, i])
        ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor=LIGHT, edgecolor="#D0D5DD"))
        ax.text(0.06, 0.68, label.upper(), fontsize=10, color=GREY, weight="bold", transform=ax.transAxes)
        ax.text(0.06, 0.28, value, fontsize=19, color=NAVY, weight="bold", transform=ax.transAxes)

    # Category profit/margin
    ax = fig.add_subplot(gs[1, :2])
    plot = category.sort_values("profit")
    ax.barh(plot["category"], plot["profit"], color=[RED if v < 50000 else TEAL for v in plot["profit"]])
    ax.set_title("Profit by category", loc="left", weight="bold")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x/1000:.0f}k"))
    for y, (v, m) in enumerate(zip(plot["profit"], plot["profit_margin"])):
        ax.text(v + 2500, y, f"{money(v)}  ({m:.1%})", va="center", fontsize=9)
    ax.set_xlim(0, plot["profit"].max() * 1.42)

    # Discount margin
    ax = fig.add_subplot(gs[1, 2:])
    order = ["0%", "1–10%", "11–20%", "21–30%", "31%+"]
    plot = disc.set_index("discount_band").loc[order].reset_index()
    ax.bar(plot["discount_band"], plot["profit_margin"] * 100,
           color=[RED if v < 0 else TEAL for v in plot["profit_margin"]])
    ax.axhline(0, color=NAVY, linewidth=1)
    ax.set_title("Profit margin by discount band", loc="left", weight="bold")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    for x, v in enumerate(plot["profit_margin"] * 100):
        ax.text(x, v + (1 if v >= 0 else -1), f"{v:.1f}%", ha="center", va="bottom" if v >= 0 else "top", fontsize=9)

    # Monthly trend
    ax = fig.add_subplot(gs[2, :2])
    dates = pd.to_datetime(monthly["order_month"] + "-01")
    ax.plot(dates, monthly["sales_3m_avg"], color=NAVY, linewidth=2.4, label="Sales 3m avg")
    ax.plot(dates, monthly["profit_3m_avg"], color=TEAL, linewidth=2.4, label="Profit 3m avg")
    ax.set_title("Monthly trend (3-month average)", loc="left", weight="bold")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x/1000:.0f}k"))
    ax.legend(frameon=False, fontsize=8)

    # Loss subcategories + insight box
    ax = fig.add_subplot(gs[2, 2:])
    ax.axis("off")
    loss = sub[sub["profit"] < 0].sort_values("profit")
    lines = ["Loss-making sub-categories", ""]
    for _, r in loss.iterrows():
        lines.append(f"{r['sub_category']}: {money(r['profit'])}  ({r['profit_margin']:.1%} margin)")
    lines += ["", "Headline: discounts above 20% are where", "profit collapses in this dataset."]
    ax.text(0.02, 0.96, "\n".join(lines), va="top", ha="left", fontsize=12, color=NAVY,
            bbox=dict(boxstyle="round,pad=0.55", facecolor="#FFF8E1", edgecolor=GOLD))

    path = DASH_DIR / "dashboard.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


def dashboard_html(metrics, category, disc, sub) -> Path:
    def rows(frame, cols):
        return "".join("<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols) + "</tr>"
                       for _, r in frame.iterrows())
    cat = category.copy()
    cat["sales"] = cat["sales"].map(money); cat["profit"] = cat["profit"].map(money)
    cat["profit_margin"] = cat["profit_margin"].map(pct)
    loss = sub[sub["profit"] < 0].copy()
    loss["sales"] = loss["sales"].map(money); loss["profit"] = loss["profit"].map(money)
    loss["profit_margin"] = loss["profit_margin"].map(pct)
    d = disc.copy(); d["sales"] = d["sales"].map(money); d["profit"] = d["profit"].map(money)
    d["profit_margin"] = d["profit_margin"].map(pct)
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sales &amp; Profit Dashboard — Sample Superstore</title>
<style>
body{{font-family:Arial,sans-serif;margin:0;background:#f6f8fa;color:#14213d}}
main{{max-width:1120px;margin:auto;padding:28px}} h1{{margin-bottom:4px}} .sub{{color:#667085}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:24px 0}}
.card{{background:white;border:1px solid #d0d5dd;border-radius:14px;padding:18px}}
.kpi{{font-size:28px;font-weight:700}} .label{{color:#667085;text-transform:uppercase;font-size:12px;letter-spacing:.08em}}
table{{width:100%;border-collapse:collapse;background:white}} th,td{{padding:10px;border-bottom:1px solid #eaecf0;text-align:left}}
img{{width:100%;border-radius:14px;border:1px solid #d0d5dd;background:white}}
</style></head><body><main>
<h1>Sales &amp; Profit Analysis</h1>
<p class="sub">Sample Superstore, 2015–2018 · Analysis by Jaziba Luqman · Practice dataset</p>
<section class="kpis">
<div class="card"><div class="label">Sales</div><div class="kpi">{money(metrics['total_sales'])}</div></div>
<div class="card"><div class="label">Profit</div><div class="kpi">{money(metrics['total_profit'])}</div></div>
<div class="card"><div class="label">Margin</div><div class="kpi">{pct(metrics['overall_margin'])}</div></div>
<div class="card"><div class="label">Orders / lines</div><div class="kpi">{metrics['distinct_orders']:,} / {metrics['order_lines']:,}</div></div>
</section>
<div class="card"><h2>Headline</h2><p>Technology and Office Supplies produce almost all profit. Furniture sells heavily but earns only a thin margin, and discount bands above 20% are loss-making in aggregate.</p></div>
<h2>Category</h2><table><tr><th>Category</th><th>Sales</th><th>Profit</th><th>Margin</th></tr>{rows(cat,['category','sales','profit','profit_margin'])}</table>
<h2>Discount bands</h2><table><tr><th>Band</th><th>Sales</th><th>Profit</th><th>Margin</th></tr>{rows(d,['discount_band','sales','profit','profit_margin'])}</table>
<h2>Loss-making sub-categories</h2><table><tr><th>Sub-category</th><th>Sales</th><th>Profit</th><th>Margin</th></tr>{rows(loss,['sub_category','sales','profit','profit_margin'])}</table>
<h2>Dashboard image</h2><img src="dashboard.png" alt="Sales and profit dashboard">
<p class="sub">Static HTML companion to dashboard.png. It is not a Power BI file.</p>
</main></body></html>"""
    path = DASH_DIR / "dashboard.html"
    path.write_text(doc, encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=BASE / "data" / "raw" / "superstore.csv",
                        help="Raw Sample Superstore CSV. Downloaded from the public mirror if missing.")
    args = parser.parse_args()
    for d in [DATA_DIR, CHART_DIR, DASH_DIR]:
        d.mkdir(parents=True, exist_ok=True)
    raw_path = download_if_needed(args.input)
    raw, df, validation = load_and_clean(raw_path)

    category = summarise(df, "Category")
    segment = summarise(df, "Segment")
    region = summarise(df, "Region")
    sub = summarise(df, "Sub-Category")
    # Keep category beside each sub-category for interpretation.
    sub = sub.merge(df[["Sub-Category", "Category"]].drop_duplicates()
                    .rename(columns={"Sub-Category": "sub_category", "Category": "category"}),
                    on="sub_category", how="left")
    sub = sub[["category", "sub_category"] + [c for c in sub.columns if c not in ["category", "sub_category"]]]
    disc = summarise(df, "Discount Band", sort_by="discount_band")
    order = ["0%", "1–10%", "11–20%", "21–30%", "31%+"]
    disc["discount_band"] = pd.Categorical(disc["discount_band"], categories=order, ordered=True)
    disc = disc.sort_values("discount_band").reset_index(drop=True)
    disc["discount_band"] = disc["discount_band"].astype(str)
    monthly = monthly_summary(df)
    yearly = summarise(df, "Order Year", sort_by="order_year").sort_values("order_year")
    yearly["sales_yoy"] = yearly["sales"].pct_change()
    yearly["profit_yoy"] = yearly["profit"].pct_change()
    state = summarise(df, "State")

    # Reconciliation: every grouping must return the same totals.
    totals = {"sales": float(df["Sales"].sum()), "profit": float(df["Profit"].sum())}
    reconciliation = {}
    for name, frame in [("category", category), ("segment", segment), ("region", region),
                        ("sub_category", sub), ("discount_band", disc), ("monthly", monthly), ("yearly", yearly)]:
        reconciliation[name] = {
            "sales_diff": round(float(frame["sales"].sum() - totals["sales"]), 6),
            "profit_diff": round(float(frame["profit"].sum() - totals["profit"]), 6),
        }
    assert all(abs(v["sales_diff"]) < 0.01 and abs(v["profit_diff"]) < 0.01 for v in reconciliation.values())
    validation["reconciliation_differences"] = reconciliation

    high_discount = df[df["Discount"] >= 0.30]
    above20 = df[df["Discount"] > 0.20]
    at_most20 = df[df["Discount"] <= 0.20]
    metrics = {
        "total_sales": round(totals["sales"], 2),
        "total_profit": round(totals["profit"], 2),
        "overall_margin": totals["profit"] / totals["sales"],
        "order_lines": int(len(df)),
        "distinct_orders": int(df["Order ID"].nunique()),
        "distinct_customers": int(df["Customer ID"].nunique()),
        "loss_lines": int(df["Is Loss Line"].sum()),
        "loss_line_share": float(df["Is Loss Line"].mean()),
        "avg_discount_line_weighted": float(df["Discount"].mean()),
        "discount_ge_30": {
            "lines": int(len(high_discount)), "sales": round(float(high_discount["Sales"].sum()), 2),
            "profit": round(float(high_discount["Profit"].sum()), 2),
            "margin": float(high_discount["Profit"].sum() / high_discount["Sales"].sum()),
            "sales_share": float(high_discount["Sales"].sum() / totals["sales"]),
        },
        "discount_gt_20": {
            "lines": int(len(above20)), "sales": round(float(above20["Sales"].sum()), 2),
            "profit": round(float(above20["Profit"].sum()), 2),
            "margin": float(above20["Profit"].sum() / above20["Sales"].sum()),
        },
        "discount_le_20": {
            "lines": int(len(at_most20)), "sales": round(float(at_most20["Sales"].sum()), 2),
            "profit": round(float(at_most20["Profit"].sum()), 2),
            "margin": float(at_most20["Profit"].sum() / at_most20["Sales"].sum()),
        },
        "discount_profit_correlation_line_level": float(df["Discount"].corr(df["Profit"])),
        "discount_margin_correlation_line_level": float(df["Discount"].corr(df["Profit Margin"])),
        "best_profit_month": monthly.loc[monthly["profit"].idxmax()].to_dict(),
        "worst_profit_month": monthly.loc[monthly["profit"].idxmin()].to_dict(),
        "best_sales_month": monthly.loc[monthly["sales"].idxmax()].to_dict(),
    }

    outputs = []
    for frame, name in [
        (category, "category_summary.csv"), (segment, "segment_summary.csv"),
        (disc, "discount_band_summary.csv"), (sub, "subcategory_summary.csv"),
        (monthly, "monthly_trend.csv"), (region, "region_summary.csv"),
        (yearly, "yearly_summary.csv"), (state, "state_summary.csv"),
    ]:
        outputs.append(save_csv(frame, name))

    (DATA_DIR / "validation.json").write_text(json.dumps(validation, indent=2), encoding="utf-8")
    (DATA_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    (DATA_DIR / "source_metadata.json").write_text(json.dumps({
        "dataset": "Sample Superstore (fictional retail practice dataset)",
        "downloaded_from": SOURCE_URL,
        "mirror_repository": SOURCE_REPO,
        "forecasting_extract": FORECASTING_EXTRACT_URL,
        "forecasting_extract_note": "The rohitsahoo/sales-forecasting train.csv is a sales-forecasting extract without Profit/Discount/Quantity, so it cannot answer this project question. The full Sample Superstore copy above was used instead.",
        "full_dataset_reference": FULL_DATASET_REFERENCE,
        "licence_note": "No licence file was present in the GitHub mirror. Related Kaggle copies describe the data as Tableau sample/educational material with unclear or 'other' licence terms. Raw data is therefore not redistributed in this package; only derived summaries, code, charts and a documented download step are included.",
        "raw_sha256": validation["raw_sha256"],
        "raw_rows_including_appended_people_returns": validation["raw_rows"],
        "clean_order_lines": validation["clean_order_lines"],
        "order_date_range": [validation["order_date_min"], validation["order_date_max"]],
    }, indent=2), encoding="utf-8")

    chart_paths = [chart_subcategory(sub), chart_discount(disc), chart_monthly(monthly)]
    dash_png = dashboard_png(df, category, segment, disc, sub, monthly, region, metrics)
    dash_html = dashboard_html(metrics, category, disc, sub)

    print(json.dumps(metrics, indent=2, default=str))
    print("\nValidation:")
    print(json.dumps(validation, indent=2))
    print("\nSaved:")
    for p in outputs + chart_paths + [dash_png, dash_html]:
        print(" -", p.relative_to(BASE))


if __name__ == "__main__":
    main()
