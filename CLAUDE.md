# CLAUDE.md

Instructions for Claude when working on this repository.

## What this is

A standalone Odoo 19.0 module, `sale_expected_delivery`, published under Dinsdag bv (LGPL-3). It computes min/max expected delivery dates on sale orders and exposes a per-line delay breakdown. The repo is intended for the Odoo App Store and public reuse.

## Layout

```
sale_expected_delivery/   # repo root
├── LICENSE               # LGPL-3
├── README.md             # user-facing overview
├── CLAUDE.md             # this file
├── docs/
│   └── user_guide.md
└── sale_expected_delivery/   # Odoo module directory
    ├── __init__.py
    ├── __manifest__.py
    ├── models/
    ├── views/
    └── static/description/   # Odoo App Store assets (icon + index.html)
```

The module directory name and the manifest `name` must stay in sync — `sale_expected_delivery`.

## Conventions

- **No customer branding.** No `neonest_`, customer name, or project-specific terms in fields, methods, XML ids, or strings. This module was extracted from a client project and intentionally scrubbed.
- **Field naming:** descriptive, no module prefix. Clashes are handled by functional specificity (e.g. `lead_time_supplier_id` on `sale.order.line`, not `supplier_id`).
- **License header:** LGPL-3. Python files don't need a per-file header (the `LICENSE` and manifest `license` key cover it). Do not add `# -*- coding: utf-8 -*-` — Python 3 defaults to UTF-8.
- **Odoo version:** Manifest `version` is `<odoo_major>.<module_major>.<module_minor>.<module_patch>` (e.g. `19.0.1.0.0`). Bump the last three digits for changes in this module.
- **Commit style:** Short, imperative subject. Conventional-commits style (`feat:`, `fix:`, `docs:`) is welcome; not required.
- **Python:** Follow Odoo guidelines — 4-space indent, `from odoo import ...`, ORM idioms (`@api.depends`, `compute`, `ensure_one`, etc.). No bare `except:`; `except Exception:` is acceptable for display-path fallbacks.

## Testing

This module has no automated test suite yet. When adding tests:

- Use `odoo.tests.common.TransactionCase` / `TestPurchaseOrderLine`.
- Place under `tests/` with `test_*.py` and register in `tests/__init__.py`.
- Mark the manifest entry only if tests ship as demo data; otherwise don't — tests auto-discover.

Manual test checklist (run before release):

1. Install on a clean Odoo 19 DB with demo data
2. Create a quotation with a consumable product → Expected (min/max) render
3. Open the detail popup → breakdown bar renders with correct segments
4. Set `lead_time_supplier_id` → max date updates on line and order
5. Cancel order → max/buffer clear
6. Add a service / section line → no expected dates shown on that line

## When modifying fields or methods

- Never rename a field without also grep'ing the view XML and any `api.depends`.
- Keep `_compute_*` deterministic: guard against missing `product_id`, `display_type`, `_is_delivery()`, and non-consumable types early.
- `_delay_breakdown()` depends on `stock.rule._get_rule`. If the surrounding Odoo API changes, update the rule-walking loop (currently capped at 10 hops).

## Release / App Store

- Update `__manifest__.py` `version`
- Update `README.md` and `docs/user_guide.md` if behavior changed
- Update `sale_expected_delivery/static/description/index.html` for the App Store listing
- `sale_expected_delivery/static/description/icon.png` is the App Store icon (128x128 recommended)
- Tag the release: `git tag v<version> && git push --tags`

## Author contact

Dinsdag bv — Brecht Soenen — brecht@dinsdag.xyz — <http://www.dinsdag.xyz>
