# Sales & Profit Analysis — Sample Superstore

**Question:** Which product categories and customer segments actually make money — and where do discounts quietly eat the profit?

**Author:** Jaziba Luqman  
**Method:** Python/pandas analysis, Excel reporting workbook, BigQuery-compatible SQL, and dashboard visual  
**Period:** 3 Jan 2015–30 Dec 2018 (order dates)  
**Kaggle notebook:** [Sales & Profit: Where Discounts Eat the Profit](https://www.kaggle.com/code/jazibaluqman/sales-profit-where-discounts-eat-the-profit)

![Dashboard](dashboard/dashboard.png)

## Headline findings

- **\$2,297,200.86 sales** and **\$286,397.02 profit** — a **12.47%** overall margin — across **5,009 distinct orders** and **9,994 order lines**.
- **Technology and Office Supplies produce 93.56% of profit.** Technology earns \$145,454.95 at 17.40% margin; Office Supplies earns \$122,490.80 at 17.04%.
- **Furniture is the margin problem.** It generates \$741,999.80 in sales (32.30% of sales) but only \$18,451.27 profit (6.44% of profit), a **2.49% margin**. One-third of Furniture lines (33.66%) lose money.
- **Discounts above 20% lose money in aggregate.** Lines discounted 0–20% earn **\$421,773.08** at **21.80% margin**. Lines above 20% — in this dataset, all discounted at least 30% — lose **\$135,376.06** at **-37.32% margin**.
- **Three sub-categories lose money:** Tables **-\$17,725.48**, Bookcases **-\$3,472.56**, and Supplies **-\$1,189.10**.
- **Copiers are the profit engine:** \$55,617.82 profit at 37.20% margin from only 68 order lines. Phones (\$44,515.73) and Accessories (\$41,936.64) follow.
- **Home Office has the best segment margin** at 14.03%, ahead of Corporate (13.03%) and Consumer (11.55%). Consumer still contributes the most profit dollars (\$134,119.21).
- **Central region sells a lot but earns little:** \$501,239.89 sales, \$39,706.36 profit, 7.92% margin, 24.04% average discount, and 31.90% loss-making lines. West is strongest: \$108,418.45 profit at 14.94% margin.
- **Growth improved profit, but margin peaked before the final year.** Sales rose from \$484,247.50 in 2015 to \$733,215.26 in 2018; profit rose from \$49,543.97 to \$93,439.27. Margin improved from 10.23% to 12.74%, with the best year by margin in 2017 (13.43%).

## Category and segment

| Category | Sales | Profit | Margin | Avg discount | Loss lines |
|---|---:|---:|---:|---:|---:|
| Technology | \$836,154.03 | \$145,454.95 | 17.40% | 13.23% | 14.67% |
| Office Supplies | \$719,047.03 | \$122,490.80 | 17.04% | 15.73% | 14.70% |
| Furniture | \$741,999.80 | \$18,451.27 | 2.49% | 17.39% | 33.66% |

| Segment | Sales | Profit | Margin | Avg discount |
|---|---:|---:|---:|---:|
| Consumer | \$1,161,401.35 | \$134,119.21 | 11.55% | 15.81% |
| Corporate | \$706,146.37 | \$91,979.13 | 13.03% | 15.82% |
| Home Office | \$429,653.15 | \$60,298.68 | 14.03% | 14.71% |

The segment story is margin quality, not size alone: Consumer is half the business by sales, but Home Office converts each sales dollar more efficiently.

## Discounts: where profit collapses

| Discount band | Lines | Sales | Profit | Margin | Loss lines |
|---|---:|---:|---:|---:|---:|
| 0% | 4,798 | \$1,087,908.47 | \$320,987.60 | 29.50% | 0.00% |
| 1–10% | 94 | \$54,369.35 | \$9,029.18 | 16.61% | 4.26% |
| 11–20% | 3,709 | \$792,152.89 | \$91,756.30 | 11.58% | 13.99% |
| 21–30% | 227 | \$103,226.66 | -\$10,369.28 | -10.05% | 91.63% |
| 31%+ | 1,166 | \$259,543.49 | -\$125,006.78 | -48.16% | 97.77% |

There are no discount values between 21% and 29%; the 21–30% band consists entirely of exactly 30% discounts. The practical threshold in this dataset is therefore clear: **above 20% is where aggregate profit turns negative**, and 31%+ is deeply loss-making.

![Margin by discount band](charts/02_margin_by_discount_band.png)

This is an association, not proof that every discount caused its loss. Heavy discounts may have been applied to weak products or difficult orders, and the dataset has no unit-cost, freight or list-price fields. The correct business response is a controlled approval/pricing review, not a claim that removing discounts would recover the full \$135,376.06.

## Sub-categories

![Profit by sub-category](charts/01_profit_by_subcategory.png)

- **Profit leaders:** Copiers (\$55,617.82), Phones (\$44,515.73), Accessories (\$41,936.64), Paper (\$34,053.57), Binders (\$30,221.76).
- **High margin, smaller base:** Labels (44.42%), Paper (43.39%), Envelopes (42.27%), Copiers (37.20%).
- **Loss-makers:** Tables (-\$17,725.48; -8.56% margin; 63.64% loss lines), Bookcases (-\$3,472.56; -3.02%; 47.81%), Supplies (-\$1,189.10; -2.55%; 17.37%).
- **Watchlist:** Machines sells \$189,238.63 but earns only \$3,384.76 (1.79% margin) with 30.61% average discount. Chairs sells \$328,449.10 and earns \$26,590.17 (8.10%), with 38.09% loss lines.

## Region

| Region | Sales | Profit | Margin | Avg discount | Loss lines |
|---|---:|---:|---:|---:|---:|
| West | \$725,457.82 | \$108,418.45 | 14.94% | 10.93% | 9.93% |
| East | \$678,781.24 | \$91,522.78 | 13.48% | 14.54% | 19.42% |
| South | \$391,721.91 | \$46,749.43 | 11.93% | 14.73% | 15.99% |
| Central | \$501,239.89 | \$39,706.36 | 7.92% | 24.04% | 31.90% |

Central is the regional outlier. It outsells South by \$109,517.98 but earns \$7,043.07 less profit. Its discounting pattern is the first place to investigate. State-level detail is in `data/state_summary.csv`; Texas (-\$25,729.36), Ohio (-\$16,971.38), Pennsylvania (-\$15,559.96) and Illinois (-\$12,607.89) are the largest state losses, while California and New York together contribute \$150,419.94 profit.

## Monthly and yearly trend

![Monthly sales and profit trend](charts/03_monthly_sales_profit_trend.png)

| Year | Sales | Profit | Margin | Sales YoY | Profit YoY |
|---|---:|---:|---:|---:|---:|
| 2015 | \$484,247.50 | \$49,543.97 | 10.23% | — | — |
| 2016 | \$470,532.51 | \$61,618.60 | 13.10% | -2.83% | +24.37% |
| 2017 | \$609,205.60 | \$81,795.17 | 13.43% | +29.47% | +32.74% |
| 2018 | \$733,215.26 | \$93,439.27 | 12.74% | +20.36% | +14.24% |

Monthly profit is volatile. December 2017 was the best profit month (**\$17,885.31** on \$96,999.04 sales). January 2016 was the worst (**-\$3,281.01** on \$18,174.08 sales). November 2018 had the highest sales (**\$118,447.83**) but only an 8.18% margin, showing again that sales peaks do not guarantee profit quality.

## Recommendations

1. **Put an approval gate above 20% discount.** Require a margin check before approving 30%+ discounts, especially for Tables, Bookcases, Machines and Central-region orders.
2. **Review Furniture economics before chasing Furniture volume.** Tables and Bookcases need pricing, product-mix, freight/cost and discount-rule review. More Furniture sales at current margins would add little profit.
3. **Protect the profit engines.** Copiers, Accessories, Paper, Envelopes and Labels combine strong margins with meaningful profit. Learn which pricing/discount controls keep them healthy.
4. **Investigate Central region discounting.** Compare its approval rules, product mix and state losses with West before setting regional sales targets.
5. **Report margin and loss-line share alongside sales every month.** A sales-only dashboard would celebrate November 2018 and miss its weak 8.18% margin.

## Data, cleaning and validation

### Source and substitution

A related Kaggle file, `rohitsahoo/sales-forecasting`, is a forecasting extract and does **not** contain Profit, Discount or Quantity, so it cannot answer this question. This analysis instead uses the full **Sample Superstore** copy from the public GitHub mirror:

- Download: https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv
- Repository: https://github.com/leonism/sample-superstore
- Related full-dataset reference: https://www.kaggle.com/datasets/vivek468/superstore-dataset-final
- Raw SHA-256: `af443ca30d732c886f7a1d603f9492f98e9a88c268d47cbc146fe758b1f5d65d`

The mirror has no clear licence file, and related copies describe Sample Superstore as fictional/educational sample data with unclear terms. **Raw data is not redistributed in this package.** The notebook/script downloads it from the source above; derived summaries, code and charts are included.

### Cleaning decisions

- Raw mirror: **10,800 rows × 21 columns**, because Orders, People and Returns material are concatenated in one CSV.
- Removed **806 non-order rows** with blank Sales/Order Date/Category.
- Clean analysis table: **9,994 order lines**, **5,009 distinct orders**, **793 customers**, **1,862 products**.
- Order dates: **2015-01-03 to 2018-12-30**. Ship dates extend to 2019-01-05.
- Missing values after cleaning in this GitHub mirror copy: **11 Postal Codes only** (the attached Kaggle copy has 0). Retained because Postal Code is unused; deleting valid sales lines would distort totals.
- Exact duplicate rows: **0**. Business duplicates excluding Row ID: **1 pair**. Both rows were retained because Row IDs differ and there is no source evidence that one is an error rather than two identical order lines. Dropping one would give \$2,296,919.49 sales and \$286,409.08 profit; no conclusion changes.
- Label check: no stray-whitespace variants in Segment, Region, Category or Sub-Category after trimming.
- Range checks: no Sales ≤ 0, no Quantity ≤ 0, no Discount outside 0–1, no Ship Date before Order Date.
- Loss-making lines: **1,871 (18.72%)**.
- Reconciliation: category, segment, region, sub-category, discount-band, monthly and yearly groupings all sum back to **\$2,297,200.86 sales** and **\$286,397.02 profit**.

Full machine-readable checks: [`data/validation.json`](data/validation.json) and [`data/source_metadata.json`](data/source_metadata.json).

## Limitations

- Sample Superstore is a **fictional practice dataset**. Findings demonstrate method and describe this dataset; they are not evidence about a real retailer or the retail market.
- Discount/profit relationships are **associational**. Product mix, customer mix, region, pricing and cost allocation may confound them.
- No unit cost, freight, returns value, marketing spend, inventory or list-price fields are available, so root-cause costing is not possible.
- Profit is supplied by the dataset, not independently audited.
- Average discount is line-weighted. Margin is always total profit ÷ total sales, not an average of line margins.

## Files

| File | Purpose |
|---|---|
| `sales_profit_analysis.ipynb` | Executed notebook with validation, tables, charts and findings. Downloads raw data if missing. |
| `analysis.py` | Reproducible Python pipeline generating summaries, charts, dashboard and validation files. |
| `build_workbook.py` | Builds the Excel workbook from derived summaries. |
| `sales_profit_workbook.xlsx` | Excel report: README, dictionary, KPI/reconciliation checks, summary sheets, native charts, formula templates and data-import shell. |
| `sales_profit_queries.sql` | BigQuery-compatible SQL corresponding to the analysis. |
| `dashboard/dashboard.png` | One-page dashboard visual. |
| `dashboard/dashboard.html` | Static HTML companion dashboard. |
| `data/*.csv` | Derived summary tables: category, segment, discount band, sub-category, monthly, region, yearly and state. |
| `charts/*.png` | Standalone charts used in the report/notebook. |
| `requirements.txt` | Python packages needed to reproduce the analysis and workbook. |
| `DATA_SOURCE_AND_LICENCE.md` | Dataset source, redistribution limits, and code-licence status. |

## Reproduce

```bash
python analysis.py
python build_workbook.py
```

`analysis.py` downloads the raw CSV to `data/raw/superstore.csv` if it is not already present. That folder is listed in `.gitignore`; do not commit or redistribute the raw CSV while the source licence remains unclear. Derived summaries, code, notebook outputs and charts are included in this repository.

## Skills demonstrated

Data validation and cleaning decisions; distinct-order counting; aggregation by category/segment/region/sub-category; calculated profit margin; discount-band analysis; monthly trend analysis; reconciliation across independent groupings; Excel formulas/charts; SQL aggregation with CTEs; dashboard design; AI workflow direction, verification and reporting.
