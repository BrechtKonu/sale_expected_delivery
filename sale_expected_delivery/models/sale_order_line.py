from datetime import timedelta

from babel.dates import format_date
from markupsafe import Markup

from odoo import api, fields, models
from odoo.tools import get_lang


def _format_expected_date(env, dt, compact=False):
    if not dt:
        return False
    lang_code = get_lang(env).code
    try:
        delta = (dt.date() - fields.Datetime.now().date()).days
        if compact:
            date_str = format_date(dt, locale=lang_code, format='short')
            if delta == 0:
                rel = "today"
            elif delta > 0:
                rel = f"+{delta}d"
            else:
                rel = f"{delta}d"
            return f"{date_str} ({rel})"
        return _format_weeks_days(delta)
    except Exception:
        return fields.Datetime.to_string(dt)


def _format_weeks_days(delta):
    if delta == 0:
        return "today"
    past = delta < 0
    d = abs(delta)
    if d == 1:
        return "yesterday" if past else "tomorrow"
    weeks, rem = divmod(d, 7)
    if weeks == 0:
        core = f"{rem} days"
    elif rem == 0:
        core = f"{weeks} week{'s' if weeks > 1 else ''}"
    else:
        core = f"{weeks}w {rem}d"
    return f"{core} ago" if past else f"in {core}"


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    lead_time_supplier_id = fields.Many2one(
        comodel_name='product.supplierinfo',
        string="Vendor (lead time)",
        domain="[('id', 'in', allowed_supplier_ids)]",
        help="If set, this vendor's lead time is used when computing the "
             "maximum expected delivery date. Leave empty to use the "
             "product's default vendor (highest priority seller).",
    )
    allowed_supplier_ids = fields.Many2many(
        comodel_name='product.supplierinfo',
        compute='_compute_allowed_supplier_ids',
    )
    expected_date_min = fields.Datetime(
        string="Earliest",
        compute='_compute_expected_dates',
        store=False,
    )
    expected_date_max = fields.Datetime(
        string="Latest",
        compute='_compute_expected_dates',
        store=False,
    )
    expected_date_min_display = fields.Char(
        string="Earliest",
        compute='_compute_expected_date_display',
    )
    expected_date_max_display = fields.Char(
        string="Latest",
        compute='_compute_expected_date_display',
    )
    expected_date_min_short = fields.Char(
        string="Earliest",
        compute='_compute_expected_date_display',
    )
    expected_date_max_short = fields.Char(
        string="Latest",
        compute='_compute_expected_date_display',
    )
    delay_breakdown_html = fields.Html(
        string="Delay breakdown",
        compute='_compute_delay_breakdown_html',
        sanitize=False,
    )

    @api.depends('product_id')
    def _compute_allowed_supplier_ids(self):
        for line in self:
            line.allowed_supplier_ids = line.product_id.seller_ids

    @api.onchange('product_id')
    def _reset_lead_time_supplier(self):
        for line in self:
            if line.lead_time_supplier_id not in line.product_id.seller_ids:
                line.lead_time_supplier_id = False

    @api.depends(
        'customer_lead', 'product_id', 'lead_time_supplier_id',
        'route_ids', 'warehouse_id',
        'order_id.date_order', 'order_id.state',
    )
    def _compute_expected_dates(self):
        for line in self:
            if (
                not line.product_id
                or line.product_id.type != 'consu'
                or line.display_type
                or line._is_delivery()
            ):
                line.expected_date_min = False
                line.expected_date_max = False
                continue
            base = line._expected_date()
            line.expected_date_min = base
            extra = sum(
                v for k, v in line._delay_breakdown().items()
                if k != 'customer_lead'
            )
            line.expected_date_max = base + timedelta(days=extra)

    @api.depends('expected_date_min', 'expected_date_max')
    def _compute_expected_date_display(self):
        for line in self:
            line.expected_date_min_display = _format_expected_date(
                self.env, line.expected_date_min,
            )
            line.expected_date_max_display = _format_expected_date(
                self.env, line.expected_date_max,
            )
            line.expected_date_min_short = _format_expected_date(
                self.env, line.expected_date_min, compact=True,
            )
            line.expected_date_max_short = _format_expected_date(
                self.env, line.expected_date_max, compact=True,
            )

    @api.depends(
        'customer_lead', 'product_id', 'lead_time_supplier_id',
        'route_ids', 'warehouse_id',
        'order_id.date_order', 'order_id.state',
    )
    def _compute_delay_breakdown_html(self):
        categories = [
            ('customer_lead', "Customer lead", '#17a2b8'),
            ('vendor', "Vendor", '#ffc107'),
            ('manufacture', "Manufacturing", '#8b5cf6'),
            ('other', "Rules / prep", '#6c757d'),
        ]
        for line in self:
            breakdown = line._delay_breakdown()
            total = sum(v for v in breakdown.values() if v > 0)
            if total <= 0:
                line.delay_breakdown_html = False
                continue
            segments = []
            for key, label, color in categories:
                days = breakdown.get(key, 0) or 0
                if days <= 0:
                    continue
                pct = (days / total) * 100
                segments.append(
                    f'<div style="width:{pct:.1f}%;min-width:22px;height:16px;'
                    f'background:{color};color:#fff;font-size:10px;'
                    f'text-align:center;line-height:16px;'
                    f'white-space:nowrap;overflow:hidden;" '
                    f'title="{label}: {days:g}d">{days:g}d</div>'
                )
            line.delay_breakdown_html = Markup(
                '<div style="width:100%;display:flex;border-radius:3px;'
                'overflow:hidden;">' + ''.join(segments) + '</div>'
            )

    def _delay_breakdown(self):
        """Return a dict with per-source delay days for this line:
        customer_lead, vendor, manufacture, other (rules + prep).
        """
        self.ensure_one()
        result = {
            'customer_lead': 0.0,
            'vendor': 0.0,
            'manufacture': 0.0,
            'other': 0.0,
        }
        product = self.product_id
        if (
            not product
            or product.type != 'consu'
            or self.display_type
            or self._is_delivery()
        ):
            return result

        result['customer_lead'] = self.customer_lead or 0.0

        customer_loc = self.order_id.partner_shipping_id.property_stock_customer
        if not customer_loc:
            return result

        Rule = self.env['stock.rule'].with_context(active_test=True)
        rules = self.env['stock.rule']
        location = customer_loc
        rule_values = {}
        if self.warehouse_id:
            rule_values['warehouse_id'] = self.warehouse_id
        if self.route_ids:
            rule_values['route_ids'] = self.route_ids
        if self.company_id:
            rule_values['company_id'] = self.company_id
        for _ in range(10):
            rule = Rule._get_rule(product, location, rule_values)
            if not rule or rule in rules:
                break
            rules |= rule
            if rule.action in ('buy', 'manufacture'):
                break
            location = rule.location_src_id

        if not rules:
            return result

        values = {}
        if self.lead_time_supplier_id:
            values['supplierinfo'] = self.lead_time_supplier_id
        delays, _ = rules.with_context(
            bypass_delay_description=True,
            bypass_global_horizon_days=True,
        )._get_lead_days(product, **values)

        result['vendor'] = delays.get('purchase_delay', 0) or 0
        result['manufacture'] = delays.get('manufacture_delay', 0) or 0
        total = delays.get('total_delay', 0) or 0
        # remaining = rule delays + days_to_purchase + days_to_prepare_mo, etc.
        result['other'] = max(
            0,
            total - result['vendor'] - result['manufacture'],
        )
        return result

    def _procurement_lead_days(self):
        breakdown = self._delay_breakdown()
        # customer_lead is already included in base _expected_date()
        return sum(v for k, v in breakdown.items() if k != 'customer_lead')
