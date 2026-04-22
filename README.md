# Sale Expected Delivery

Generic Odoo module that surfaces a realistic **expected delivery date range** (min / max) on sales orders, with a per-line breakdown of where each day of delay comes from: customer lead, vendor lead, manufacturing, and routing/prep.

Odoo's stock-aware `expected_date` on a sale order reflects the *optimistic* path — it assumes stock is available and ignores procurement lead time for consumables you need to buy or make. This module adds the *pessimistic* counterpart and shows the spread between them, so sales can quote delivery with confidence.

| Field | Where | Meaning |
| --- | --- | --- |
| Expected (min) | Order + Line | Odoo's standard expected date (stock-first) |
| Expected (max) | Order + Line | Latest feasible date, adding procurement lead |
| Buffer (days) | Order | Spread between min and max |
| Vendor (lead time) | Line | Override default supplier for lead-time calc |
| Delay breakdown | Line (detail popup) | Colored bar: customer lead / vendor / mfg / rules & prep |

## Features

- Min/max expected delivery date next to the delivery date on the sale order form
- "Expected Dates Detail" popup with a per-line breakdown bar
- Per-line **vendor override** for lead time — see how sourcing from a faster supplier moves the max date
- Honors existing routes, warehouse, MTO/buy/manufacture rules, `days_to_purchase`, `days_to_prepare_mo`
- No customer-specific branding; drop it into any Odoo project

## Requirements

- Odoo 19.0
- Depends on: `sale_management`, `sale_stock`

## Installation

Clone into your Odoo addons path and install the module:

```bash
cd /path/to/your/addons
git clone https://github.com/BrechtKonu/sale_expected_delivery.git
# Then in Odoo: Apps -> Update App List -> search "Sale Expected Delivery" -> Install
```

Or via `odoo-bin`:

```bash
odoo-bin -d <db> -u sale_expected_delivery --stop-after-init
```

## Usage

1. On a sale quotation with consumable products, the **Expected (min)** and **Expected (max)** fields appear next to the delivery date.
2. Click the `ⓘ` icon next to Expected (min) to open the **Expected Dates Detail** popup — a per-line view with the colored delay-breakdown bar.
3. On an order line, set **Vendor (lead time)** to a specific supplier to see the max date recompute using that vendor's lead time instead of the product's default.

See [`docs/user_guide.md`](docs/user_guide.md) for a deeper walkthrough, including routing configuration and troubleshooting.

## Author

**Dinsdag bv** — Brecht Soenen
- Email: brecht@dinsdag.xyz
- Website: <http://www.dinsdag.xyz>

## License

LGPL-3. See [`LICENSE`](LICENSE).
