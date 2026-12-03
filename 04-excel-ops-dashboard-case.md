# From a messy sales export to a one-page operations summary

*Portfolio sample: an Excel / Google Sheets operations walkthrough. Northfork Supplies is a fictional shop. The workbook is a sample dataset, not a client file. Every total below was recalculated from the formulas in the file, not typed in by hand.*

A lot of small shops already have the numbers they need. They just live in two messy exports that do not agree with each other. One is a till or sales file with mixed-case SKUs and stray spaces. The other is a stock count, sometimes with a unit cost that does not match the product list.

This sample takes a 20-line November 2026 sales export and an 8-item inventory count, cleans them against a short product list, and lands on a one-page KPI sheet. The cleaning is done with formulas, so if you change a quantity or a cost, the summary moves with it.

The Excel file is `northfork-ops-sample.xlsx` in this portfolio folder. The raw inputs are typed (blue text, yellow cells). Everything on Sales_Clean and KPI_Summary is a formula (black text, grey cells).

## What was wrong with the raw files

- SKUs arrived as `sku-101`, `SKU-105`, and `  sku-104 ` (leading and trailing spaces).
- One sales line used `sku-199`, which is not on the product list.
- The inventory export listed SKU-107 at $2.90. The product list says $3.20. If you had used the inventory cost for margin, shipping labels would have looked cheaper than they are.

Inventory here is a point-in-time count. It is not a running ledger, and it is not reduced by the month’s sales.

## The main formulas

Sales_Clean first normalizes the SKU:

```excel
=UPPER(TRIM(B5))
```

Product name, category, and unit cost then come from the Products sheet with INDEX/MATCH (the same idea as XLOOKUP in current Excel). INDEX/MATCH is used in the file because it recalculates cleanly in more spreadsheet apps:

```excel
=IFERROR(INDEX(Products!$B$5:$B$12,MATCH(E5,Products!$A$5:$A$12,0)),"(not in product list)")
```

In Excel 365 you could write the same lookup as:

```excel
=IFERROR(XLOOKUP(E5,Products!$A$5:$A$12,Products!$B$5:$B$12),"(not in product list)")
```

Revenue is quantity times unit price. Cost of goods uses the official product cost, and only when that cost is a number, so the unknown SKU does not invent a cost:

```excel
=C5*D5
=IF(ISNUMBER(H5),C5*H5,"")
```

The KPI sheet then rolls the matched rows up with SUMIF / SUMIFS. Category revenue, for example:

```excel
=SUMIFS(Sales_Clean!$I:$I,Sales_Clean!$G:$G,$B17,Sales_Clean!$L:$L,"OK")
```

Stock status looks up each product’s on-hand and reorder point from the inventory sheet after that SKU has been cleaned with `UPPER(TRIM())`. If on-hand is below the reorder point, the row is marked "Below reorder."

A couple of cross-checks sit under the category table: category revenue should equal month revenue, and category units should equal month units. In this file both return "Yes."

## What the formulas produced

These values were read from the workbook after it was recalculated. They are not hardcoded on the KPI sheet.

| Metric | Value |
|---|---|
| Revenue (matched SKUs) | $546.80 |
| COGS (matched SKUs) | $216.90 |
| Gross profit | $329.90 |
| Gross margin | 60.3% |
| Units sold (matched) | 116 |
| Unknown SKU lines | 1 |
| Unknown SKU revenue (held out) | $29.97 |

Sales by category (matched SKUs only):

| Category | Revenue | COGS | Gross profit | Units | Margin |
|---|---:|---:|---:|---:|---:|
| Stationery | $150.50 | $52.20 | $98.30 | 61 | 65.3% |
| Electronics | $186.00 | $69.50 | $116.50 | 29 | 62.6% |
| Office | $97.50 | $44.40 | $53.10 | 6 | 54.5% |
| Shipping | $112.80 | $50.80 | $62.00 | 20 | 55.0% |
| Total | $546.80 | $216.90 | $329.90 | 116 | 60.3% |

The unknown line (3 units of SKU-199, $29.97) is kept on the sales list and excluded from these totals, so it can be fixed or dropped later.

A small hand check for the first sales row: 10 notebooks at $3.50 is $35.00 revenue; cost is $1.20 each, so $12.00 COGS and $23.00 gross profit. That is also what Sales_Clean shows for that row.

## Stock below the reorder point

Three items are short, from the inventory snapshot:

| SKU | Product | On hand | Reorder point | Short by |
|---|---|---:|---:|---:|
| SKU-102 | Gel Pen Blue | 12 | 15 | 3 |
| SKU-103 | Packing Tape 50m | 8 | 10 | 2 |
| SKU-106 | Mouse Pad | 3 | 8 | 5 |

The cost typo is also visible on the KPI sheet: SKU-107 is $2.90 on the inventory export and $3.20 on the product list, a $0.30 gap. Month COGS uses $3.20.

## What I would do with a live file

The structure stays the same: keep the raw export untouched, put lookups on a clean sheet, and let the summary be formulas only. The product list and the reorder points would come from the actual business, not from this sample. I would also ask whether inventory should stay a snapshot or become a running stock figure. Those are different jobs, and this file only does the first one.
