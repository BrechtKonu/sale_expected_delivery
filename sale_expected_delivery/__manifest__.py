{
    'name': 'Sale Expected Delivery',
    'version': '19.0.1.0.0',
    'category': 'Sales',
    'summary': 'Min/max expected delivery date range on sales orders with '
               'a per-line delay breakdown (customer lead, vendor, '
               'manufacturing, rules/prep).',
    'description': """
Sale Expected Delivery
======================

Adds a realistic min/max expected delivery date range to sales orders,
with a per-line breakdown of where each day of delay comes from.

Odoo's standard `expected_date` on a sale order is optimistic: it assumes
stock is on hand and only adds customer lead time. For anything you need
to buy or manufacture, that date underestimates reality.

This module exposes the pessimistic counterpart — the latest feasible
date given current procurement rules — and shows the buffer between the
two. A per-line popup surfaces a colored bar explaining which phases
(customer lead / vendor / manufacturing / rules & prep) contribute to
the delay, and lets you override the supplier per line to simulate
alternative sourcing.
""",
    'author': 'Dinsdag bv, Brecht Soenen',
    'website': 'http://www.dinsdag.xyz',
    'license': 'LGPL-3',
    'depends': ['sale_management', 'sale_stock'],
    'data': [
        'views/sale_order_views.xml',
    ],
    'installable': True,
    'application': False,
}
