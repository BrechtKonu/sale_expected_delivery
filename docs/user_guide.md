# User Guide — Sale Expected Delivery

## The problem

Odoo's `expected_date` on a sale order is **optimistic**: it assumes stock is on hand and only adds the customer lead time. For any company that sources or manufactures on demand, that date underestimates reality by days or weeks. Sales ends up quoting dates that warehouse and purchasing can't meet.

This module exposes the **pessimistic counterpart** — the *latest* feasible delivery date given current procurement rules — and shows the buffer between the two.

## What gets added

### On the sale order header

| Field | Meaning |
| --- | --- |
| **Expected (min)** | Odoo's standard `expected_date`, formatted relatively (e.g. `in 2w 3d`) |
| **Expected (max)** | Latest feasible date across all lines, adding procurement lead |
| **Buffer (days)** | Spread between min and max — how much slack the quote has |

An info button (`ⓘ`) next to Expected (min) opens the **Expected Dates Detail** popup.

### On each sale order line

| Field | Meaning |
| --- | --- |
| **Vendor (lead time)** | Optional override of the default supplier for lead-time calculation. Leave empty to use the product's highest-priority seller. |
| **Expected (earliest)** | Line-level min date |
| **Expected (latest)** | Line-level max date — base + procurement lead |
| **Delay breakdown** | Colored horizontal bar showing which phases contribute to the delay |

The vendor selector is filtered to the product's configured sellers only.

### Expected Dates Detail popup

Opened from the `ⓘ` icon on the order form. Shows:

- Header summary: order earliest, order latest, buffer days, shipping policy
- Per-line list: product, qty, route, vendor override, customer lead, **delay composition bar**, earliest, latest
- The list is editable — change `Route` or `Vendor` inline and the line dates recompute live

The delay composition bar segments are:

- **Customer lead** (teal): `customer_lead` on the line
- **Vendor** (amber): `purchase_delay` from `stock.rule._get_lead_days()` — vendor's `delay` + `days_to_purchase`
- **Manufacturing** (purple): `manufacture_delay` — `produce_delay` + `days_to_prepare_mo`
- **Rules / prep** (gray): remaining rule-level delays (e.g. push/pull rule delays, multi-step warehouse moves)

Segments are proportional to days and show the day count inline.

## How the max date is computed

For each line with a consumable product (skipping service/section/note/delivery lines):

1. Start with `base = line._expected_date()` — Odoo's own stock-aware expected date (already includes customer lead and any security lead).
2. Walk the procurement rule chain from the customer location up to a `buy` or `manufacture` rule, for up to 10 hops (guards against cycles).
3. Call `rules._get_lead_days(product, supplierinfo=<override>)` with `bypass_delay_description=True` and `bypass_global_horizon_days=True`.
4. Sum `purchase_delay + manufacture_delay + other` (other = total − purchase − manufacture) and add it to the base, producing `expected_date_max`.

The order-level max is the maximum of all line maxes. Cancelled orders get no max.

## Setup checklist

For the dates to render meaningfully:

1. **Products** must have `type = consu` (storable/consumable). Services don't get expected dates — by design.
2. **Customer/delivery partner** must have a property stock location set (the customer location on their address). Without it, no procurement chain can be walked.
3. **Routes / rules** must be configured for your sourcing strategy (MTO, buy, manufacture, multi-step delivery). The module reads these — it doesn't create them.
4. **Vendors** on the product must have a lead time (`delay`) filled in. Without a vendor lead time, `purchase_delay` is 0 and the max collapses toward the min.
5. **Days to purchase** (in Inventory settings or `stock.rule`) adds to `purchase_delay` and is reflected in the bar's vendor segment.

## Per-line vendor override

The **Vendor (lead time)** selector on a line is scoped to `product.supplierinfo` records that exist for that product. Selecting one:

- Recomputes `expected_date_max` using that supplier's `delay`
- Updates the delay breakdown bar
- Does **not** change the actual vendor used by a downstream PO — this is a *simulation* field for the quote

Use it to answer "what if we sourced from vendor B instead of vendor A?" without editing the product.

## Troubleshooting

**The Expected (max) field doesn't appear.**
The value is empty — the field is `invisible` when there's nothing to show. Check: at least one line has a consumable product; the order isn't cancelled; the delivery partner has a customer location.

**Max date equals min date.**
No procurement delay was computed. Typically means: no vendor lead time on the product, no buy/manufacture rule reachable, or the product is in stock and a stock move covers it (Odoo then reports `expected_date` as the stock-available date).

**Delay breakdown bar is empty.**
Same cause as above — `_delay_breakdown()` returned all zeros.

**Vendor selector is empty.**
The product has no `seller_ids` configured. Add vendors to the product's Purchase tab.

**Max date doesn't update after changing Route or Vendor in the popup.**
The fields are `store=False` computes; they re-evaluate on write. If the popup list doesn't refresh, save (`Save & close`) and reopen.

## Fields reference

### `sale.order`

- `expected_date_max: Datetime` — computed, non-stored
- `expected_date_buffer_days: Integer` — computed, non-stored
- `expected_date_min_display: Char` — human-friendly relative string
- `expected_date_max_display: Char` — same, for max
- `action_open_expected_dates_detail()` — opens the detail view

### `sale.order.line`

- `lead_time_supplier_id: Many2one(product.supplierinfo)` — persisted
- `allowed_supplier_ids: Many2many(product.supplierinfo)` — computed domain helper
- `expected_date_min / expected_date_max: Datetime` — computed, non-stored
- `expected_date_min_display / expected_date_max_display: Char` — long relative format
- `expected_date_min_short / expected_date_max_short: Char` — short locale format
- `delay_breakdown_html: Html` — the colored bar markup
- `_delay_breakdown() -> dict` — returns per-source delay days
- `_procurement_lead_days() -> float` — sum of non-customer-lead delays
