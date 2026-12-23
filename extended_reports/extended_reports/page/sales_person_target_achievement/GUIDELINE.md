# Sales Person Target Achievement — User Guideline

## Purpose
The **Sales Person Target Achievement** page helps you compare **Target** vs **Actual** performance for each Sales Person using chart cards.

It shows one section per Sales Person (based on filters), and inside each Sales Person section it displays chart cards for:
- Lead (shown when **Measure By = Quantity**)
- Opportunity (shown when **Measure By = Quantity**)
- Quotation (shown when **Measure By = Amount**)
- Sales Order (shown when **Measure By = Amount**)
- Sales Invoice (shown when **Measure By = Amount**)

## Filters

### Period Type
Controls how chart bars are grouped:
- **Yearly** = 1 bar (`Year`)
- **Semester** = 2 bars (`S1`, `S2`)
- **Quarterly** = 4 bars (`Q1`–`Q4`)
- **Monthly** = 12 bars (`Jan`–`Dec`)

### Fiscal Year (Required)
Used to filter target and actual data for the selected fiscal year.
- Default is the current year.
- Target rows are matched by `Target Detail.fiscal_year`.
- Actual records are matched by Fiscal Year start/end dates.

### Sales Person (Optional)
- Select a Sales Person to view only that Sales Person.
- Leave empty to view all enabled Sales Persons (with matching data).

### Measure By
Controls which target value is used and which cards are shown:
- **Quantity**: shows `Lead` and `Opportunity` cards (target uses `target_qty`)
- **Amount**: shows `Quotation`, `Sales Order`, and `Sales Invoice` cards (target uses `target__amount`)

### Hierarchy Sum
Controls hierarchy rollup for Sales Person chart cards:
- **Include Own + Children**: parent includes own data + descendants
- **Children Only**: descendants only
- **Own Only**: only the selected/own Sales Person data

> Note: If there is no descendant data, the page keeps own data as fallback.

## Chart Cards (Target vs Actual)
Each item card shows a paired bar chart:
- **Target** (dark blue): target value from Sales Person `target_team` (Target Doc), split by Monthly Distribution (`target_distribution`)
- **Actual** (red): actual performance value

### Actual Calculation Rules
- **Lead**: count of records (non-cancelled, `creation` within Fiscal Year range)
- **Opportunity**: count of records (non-cancelled, `creation` within Fiscal Year range)
- **Quotation**: sum of `grand_total` (submitted, `transaction_date` within Fiscal Year range)
- **Sales Order**: sum of `grand_total` (submitted, `transaction_date` within Fiscal Year range)
- **Sales Invoice**: sum of `grand_total` (submitted, `posting_date` within Fiscal Year range)

Actual records are matched by the document `sales_person` field.

## Tooltip
When you hover a bar, the tooltip shows the value.
- For **Actual**, the tooltip also shows achievement percentage: `(Actual / Target * 100)`
- If there is no actual (or target is 0), percentage shows `(N/A)`

## Sales Person Group Badge
If a Sales Person is a group (`is_group = 1`), a **Group** badge is shown next to the Sales Person name.

## Tips
- Click **Refresh** to reload data.
- Use browser console (`[SPTA]` logs) for debug details.
- If charts/data do not refresh after updates, hard refresh or clear cache.