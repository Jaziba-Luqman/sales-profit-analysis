#!/usr/bin/env python3
"""Build the Excel reporting workbook from derived summary CSVs.

The workbook deliberately does not embed the full raw dataset (licence of the
public mirror is unclear). Summary values are included, margins/shares/checks
are live Excel formulas, and Formula_Templates shows SUMIFS/COUNTIFS/lookup
patterns to use after downloading and pasting the raw CSV into Data_Import.
"""
from pathlib import Path
import json
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT = BASE / "sales_profit_workbook.xlsx"
NAVY = "14213D"; TEAL = "0E7C7B"; LIGHT = "EEF2F6"; GOLD = "FFF8E1"; RED = "B42318"
header_fill = PatternFill("solid", fgColor=NAVY)
header_font = Font(color="FFFFFF", bold=True)
title_font = Font(color=NAVY, bold=True, size=16)
subtitle_font = Font(color="667085", size=10)
money_fmt = '"$"#,##0.00;[Red]-"$"#,##0.00'
pct_fmt = '0.00%'
int_fmt = '#,##0'


def style_header(ws, row=1, cols=None):
    cols = cols or ws.max_column
    for c in range(1, cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = header_fill; cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 34
    ws.freeze_panes = ws.cell(row=row + 1, column=1).coordinate
    ws.auto_filter.ref = f"A{row}:{get_column_letter(cols)}{ws.max_row}"


def widths(ws, spec):
    for col, width in spec.items():
        ws.column_dimensions[col].width = width


def add_table(ws, df, money_cols=(), pct_cols=(), int_cols=()):
    ws.append(list(df.columns))
    for _, r in df.iterrows():
        ws.append([None if pd.isna(v) else v for v in r.tolist()])
    style_header(ws, 1, len(df.columns))
    col_idx = {c: i + 1 for i, c in enumerate(df.columns)}
    for row in range(2, ws.max_row + 1):
        for c in money_cols:
            ws.cell(row=row, column=col_idx[c]).number_format = money_fmt
        for c in pct_cols:
            ws.cell(row=row, column=col_idx[c]).number_format = pct_fmt
        for c in int_cols:
            ws.cell(row=row, column=col_idx[c]).number_format = int_fmt
    return col_idx


def formula_margins(ws, df, sales_col="sales", profit_col="profit"):
    cols = {c: i + 1 for i, c in enumerate(df.columns)}
    if "profit_margin" in cols:
        s = get_column_letter(cols[sales_col]); p = get_column_letter(cols[profit_col])
        m = get_column_letter(cols["profit_margin"])
        for row in range(2, ws.max_row + 1):
            ws[f"{m}{row}"] = f'=IF({s}{row}=0,"",{p}{row}/{s}{row})'
            ws[f"{m}{row}"].number_format = pct_fmt


def main():
    metrics = json.loads((DATA / "metrics.json").read_text())
    validation = json.loads((DATA / "validation.json").read_text())
    category = pd.read_csv(DATA / "category_summary.csv")
    segment = pd.read_csv(DATA / "segment_summary.csv")
    discount = pd.read_csv(DATA / "discount_band_summary.csv")
    subcategory = pd.read_csv(DATA / "subcategory_summary.csv")
    monthly = pd.read_csv(DATA / "monthly_trend.csv")
    region = pd.read_csv(DATA / "region_summary.csv")
    yearly = pd.read_csv(DATA / "yearly_summary.csv")

    wb = Workbook()
    ws = wb.active; ws.title = "README"
    widths(ws, {"A": 28, "B": 105})
    ws["A1"] = "Sales & Profit Analysis — Excel Workbook"; ws["A1"].font = title_font
    ws["A2"] = "Sample Superstore, 2015–2018 · Analysis by Jaziba Luqman"
    ws["A2"].font = subtitle_font
    rows = [
        ("Question", "Which categories and segments make money, and where do discounts eat the profit?"),
        ("Headline", "Technology and Office Supplies produce almost all profit. Furniture margin is only 2.49%. Discounts above 20% lose $135,376.06 in aggregate."),
        ("Totals", f"Sales {metrics['total_sales']:,.2f}; profit {metrics['total_profit']:,.2f}; margin {metrics['overall_margin']:.2%}; {metrics['distinct_orders']:,} distinct orders across {metrics['order_lines']:,} order lines."),
        ("Source", "Public Sample Superstore mirror: https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv"),
        ("Dataset substitution", "A related Kaggle sales-forecasting extract lacks Profit/Discount/Quantity, so the full Sample Superstore copy was used."),
        ("Licence / raw data", "Mirror licence is unclear, so raw rows are not embedded. Download the CSV yourself and paste it into Data_Import to run the formula templates."),
        ("How to use", "Start with KPI_Checks, then Category → Discount_Bands → Subcategory → Monthly. Margins and reconciliation differences are live formulas."),
        ("AI assistance", "Built with AI assistance under Jaziba's direction."),
        ("Dashboard", "This is an Excel workbook. A static dashboard PNG/HTML companion is included in the repository; no Power BI file is included."),
    ]
    r = 4
    for k, v in rows:
        ws[f"A{r}"] = k; ws[f"A{r}"].font = Font(bold=True, color=NAVY)
        ws[f"B{r}"] = v; ws[f"B{r}"].alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 42; r += 1

    ws = wb.create_sheet("Data_Dictionary")
    dictionary = pd.DataFrame([
        ["order_lines", "Rows in the cleaned order-line table. One order can have several lines."],
        ["distinct_orders", "COUNT DISTINCT Order ID. Never substitute row count for order count."],
        ["sales", "Sum of line Sales in dollars."],
        ["profit", "Sum of line Profit in dollars; negative means loss."],
        ["profit_margin", "Profit ÷ Sales. Calculated on totals, not by averaging line margins."],
        ["avg_discount", "Simple average of line Discount values in the group."],
        ["loss_lines", "Count of order lines with Profit < 0."],
        ["loss_line_share", "Loss lines ÷ order lines."],
        ["sales_share / profit_share", "Group total ÷ overall total. Profit share can exceed 100% for a band when other bands lose money."],
        ["discount_band", "0%, 1–10%, 11–20%, 21–30%, 31%+. In this dataset there are no discounts between 21% and 29%; the 21–30% band is exactly 30%."],
    ], columns=["field", "definition"])
    add_table(ws, dictionary); widths(ws, {"A": 28, "B": 110})
    for row in range(2, ws.max_row + 1):
        ws.cell(row=row, column=2).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row].height = 36

    # Summary sheets first so KPI checks can reference them.
    sheets = {}
    for title, frame in [("Category", category), ("Segment", segment), ("Discount_Bands", discount),
                         ("Subcategory", subcategory), ("Monthly", monthly), ("Region", region), ("Yearly", yearly)]:
        ws = wb.create_sheet(title); sheets[title] = ws
        add_table(ws, frame, money_cols=[c for c in ["sales", "profit"] if c in frame.columns],
                  pct_cols=[c for c in ["avg_discount", "profit_margin", "sales_share", "profit_share", "loss_line_share", "sales_yoy", "profit_yoy"] if c in frame.columns],
                  int_cols=[c for c in ["order_lines", "distinct_orders", "quantity", "loss_lines"] if c in frame.columns])
        formula_margins(ws, frame)
        widths(ws, {get_column_letter(i): 17 for i in range(1, len(frame.columns) + 1)})
        ws.column_dimensions["A"].width = 24
        if title == "Subcategory":
            ws.column_dimensions["B"].width = 24
            profit_col = get_column_letter(list(frame.columns).index("profit") + 1)
            ws.conditional_formatting.add(f"{profit_col}2:{profit_col}{ws.max_row}",
                CellIsRule(operator="lessThan", formula=["0"], font=Font(color=RED, bold=True)))

    # Native Excel charts.
    ws = sheets["Category"]
    chart = BarChart(); chart.type = "col"; chart.title = "Profit by category"; chart.y_axis.title = "Profit ($)"
    chart.add_data(Reference(ws, min_col=6, min_row=1, max_row=4), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=4))
    chart.height = 7.5; chart.width = 14; chart.legend = None
    ws.add_chart(chart, "A7")

    ws = sheets["Discount_Bands"]
    chart = BarChart(); chart.type = "col"; chart.title = "Profit margin by discount band"; chart.y_axis.number_format = '0%'
    margin_col = list(discount.columns).index("profit_margin") + 1
    chart.add_data(Reference(ws, min_col=margin_col, min_row=1, max_row=6), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=6))
    chart.height = 7.5; chart.width = 14; chart.legend = None
    ws.add_chart(chart, "A9")

    ws = sheets["Monthly"]
    chart = LineChart(); chart.title = "Monthly sales and profit"; chart.y_axis.title = "$"
    chart.add_data(Reference(ws, min_col=4, min_row=1, max_row=49), titles_from_data=True)
    chart.add_data(Reference(ws, min_col=5, min_row=1, max_row=49), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=49))
    chart.height = 8; chart.width = 18
    ws.add_chart(chart, "A52")

    # KPI checks with live formulas.
    ws = wb.create_sheet("KPI_Checks", 2)
    widths(ws, {"A": 42, "B": 22, "C": 22, "D": 22, "E": 58})
    ws["A1"] = "KPI and reconciliation checks"; ws["A1"].font = title_font
    ws.append([]); ws.append(["Measure", "Value", "Check value", "Difference", "Note"])
    style_header(ws, 3, 5)
    checks = [
        ("Total sales", metrics["total_sales"], "=SUM(Category!E2:E4)", "Category sales must reconcile to KPI sales."),
        ("Total profit", metrics["total_profit"], "=SUM(Category!F2:F4)", "Category profit must reconcile to KPI profit."),
        ("Segment sales check", metrics["total_sales"], "=SUM(Segment!E2:E4)", "Independent grouping, same total."),
        ("Discount-band profit check", metrics["total_profit"], "=SUM(Discount_Bands!F2:F6)", "Independent grouping, same total."),
        ("Monthly sales check", metrics["total_sales"], "=SUM(Monthly!D2:D49)", "48 calendar months."),
        ("Monthly profit check", metrics["total_profit"], "=SUM(Monthly!E2:E49)", "48 calendar months."),
        ("Region profit check", metrics["total_profit"], "=SUM(Region!F2:F5)", "Independent grouping, same total."),
    ]
    row = 4
    for label, value, formula, note in checks:
        ws[f"A{row}"] = label; ws[f"B{row}"] = value; ws[f"C{row}"] = formula
        ws[f"D{row}"] = f"=C{row}-B{row}"; ws[f"E{row}"] = note
        for col in "BCD": ws[f"{col}{row}"].number_format = money_fmt
        row += 1
    ws[f"A{row+1}"] = "Overall margin (formula)"; ws[f"B{row+1}"] = "=B5/B4"; ws[f"B{row+1}"].number_format = pct_fmt
    ws[f"A{row+2}"] = "Technology profit lookup (INDEX/MATCH)"
    ws[f"B{row+2}"] = '=INDEX(Category!F2:F4,MATCH("Technology",Category!A2:A4,0))'; ws[f"B{row+2}"].number_format = money_fmt
    ws[f"A{row+3}"] = "Loss-making sub-categories (COUNTIF)"
    ws[f"B{row+3}"] = '=COUNTIF(Subcategory!G2:G18,"<0")'; ws[f"B{row+3}"].number_format = int_fmt
    ws[f"A{row+4}"] = "Clean order lines"; ws[f"B{row+4}"] = validation["clean_order_lines"]
    ws[f"A{row+5}"] = "Distinct orders"; ws[f"B{row+5}"] = validation["distinct_orders"]
    ws[f"A{row+6}"] = "Missing Postal Code values retained"; ws[f"B{row+6}"] = validation["missing_after_cleaning"].get("Postal Code", 0)
    for r in range(row + 1, row + 7):
        ws[f"A{r}"].font = Font(bold=True, color=NAVY)

    # Formula templates for use after importing raw data.
    ws = wb.create_sheet("Formula_Templates")
    widths(ws, {"A": 38, "B": 92, "C": 64})
    ws.append(["Task", "Excel formula pattern (paste raw CSV into Data_Import first)", "Notes"])
    style_header(ws, 1, 3)
    templates = [
        ("Sales by category", '=SUMIFS(Data_Import!$R:$R,Data_Import!$O:$O,"Technology")', "Column R = Sales, O = Category."),
        ("Profit by category", '=SUMIFS(Data_Import!$U:$U,Data_Import!$O:$O,"Technology")', "Column U = Profit."),
        ("Lines discounted above 20%", '=COUNTIFS(Data_Import!$T:$T,">0.2")', "Column T = Discount. Expected: 1,393."),
        ("Profit above 20% discount", '=SUMIFS(Data_Import!$U:$U,Data_Import!$T:$T,">0.2")', "Expected: -$135,376.06."),
        ("Loss lines in Furniture", '=COUNTIFS(Data_Import!$O:$O,"Furniture",Data_Import!$U:$U,"<0")', "Expected: 714."),
        ("Lookup category profit", '=INDEX(Category!F2:F4,MATCH("Furniture",Category!A2:A4,0))', "INDEX/MATCH works in older Excel; XLOOKUP is the newer equivalent."),
        ("Margin from totals", '=IF(B2=0,"",C2/B2)', "Always divide total profit by total sales; do not average line margins."),
        ("Distinct orders", "Use Power Query Group By / Distinct Count, or a helper column with COUNTIF first-occurrence logic.", "Do not report 9,994 lines as 9,994 orders; distinct orders = 5,009."),
    ]
    for t in templates:
        ws.append(list(t))
    for row in range(2, ws.max_row + 1):
        for col in range(1, 4):
            ws.cell(row=row, column=col).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row].height = 42

    # Data import shell: headers only, no raw redistribution.
    ws = wb.create_sheet("Data_Import")
    headers = ["Row ID","Order ID","Order Date","Ship Date","Ship Mode","Customer ID","Customer Name","Segment","Country","City","State","Postal Code","Region","Product ID","Category","Sub-Category","Product Name","Sales","Quantity","Discount","Profit"]
    ws.append(headers); style_header(ws, 1, len(headers))
    widths(ws, {get_column_letter(i): 16 for i in range(1, len(headers) + 1)})
    ws["A3"] = "Paste the downloaded CSV below the header row. Remove the 806 appended People/Returns rows (blank Sales/Category) before using SUMIFS templates, or filter to genuine order lines."
    ws.merge_cells("A3:U3"); ws["A3"].alignment = Alignment(wrap_text=True)
    ws.row_dimensions[3].height = 42

    wb.properties.creator = "Jaziba Luqman"
    wb.properties.title = "Sales & Profit Analysis — Sample Superstore"
    wb.properties.description = "Excel reporting workbook by Jaziba Luqman. Derived summaries only; raw data not embedded due to unclear mirror licence."
    wb.active = wb["README"]
    wb.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
