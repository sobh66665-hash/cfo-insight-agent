# Initial financial methodology
Status: internal-review MVP, not approved accounting policy.

## Supported analyses
1. Monthly gross profit and gross margin: gross_profit = revenue - cost_of_sales; gross_margin_pct = gross_profit / revenue * 100. Margin is undefined when revenue is zero.
2. Month-to-month revenue and operating-expense changes: (current observed month - previous observed month) / previous observed month * 100. Comparison is against the previous month present in uploaded data; missing calendar months generate a warning.
3. Preliminary expense-change signal: flag an observed month when operating expenses increase by at least 20% compared with the previous observed month. This is a review threshold, not an industry benchmark or conclusion.
4. Preliminary overdue-receivables signal: an invoice row is overdue when a due date is earlier than the explicit analysis date and no paid date is supplied. A total is shown only when amounts are mapped; completeness must be checked by a reviewer.

## Data and precision rules
- Input amounts are parsed as decimal strings into Decimal, then rounded to 2 decimal places using ROUND_HALF_UP for display outputs.
- Percentages are rounded to 2 decimal places using ROUND_HALF_UP.
- Currency must be an explicit three-letter code or a previously recorded client currency. The system does not infer a currency from a country.
- Mixed currencies block combined analysis. No foreign-exchange conversion is performed.
- Invalid values, missing required values, malformed dates, duplicate headers, and invalid mappings are surfaced as errors; values are not silently repaired.
- An unmapped operating-expense column produces an explicit warning; its displayed zero values are not evidence that expenses were zero.
- Monthly outputs list contributing source-row numbers; signals also identify relevant CSV rows. Every output is tied to the uploaded CSV and source-row counts. This MVP does not persist a detailed lineage record after the request ends.

## Human review
All results are labelled an internal draft. The reviewer must verify the file, field mapping, completeness, accounting definitions, periods, currency, and source rows. No automatic report export or client sharing is implemented.
