from odoo import api, fields, models

from .sale_order_line import _format_expected_date


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    expected_date_max = fields.Datetime(
        string="Expected max",
        compute='_compute_expected_date_max',
        store=False,
        help="Latest feasible delivery date across all lines. Each line's "
             "max adds procurement lead (vendor delay, rule delays, "
             "manufacturing, days-to-purchase) on top of its standard "
             "expected date. The order-level max is the latest line max.",
    )
    expected_date_buffer_days = fields.Integer(
        string="Buffer (days)",
        compute='_compute_expected_date_max',
        store=False,
    )
    expected_date_min_display = fields.Char(
        string="Expected (min)",
        compute='_compute_expected_date_display',
    )
    expected_date_max_display = fields.Char(
        string="Expected (max)",
        compute='_compute_expected_date_display',
    )

    @api.depends(
        'order_line.expected_date_max',
        'expected_date',
        'state',
    )
    def _compute_expected_date_max(self):
        for order in self:
            if order.state == 'cancel':
                order.expected_date_max = False
                order.expected_date_buffer_days = 0
                continue
            line_maxes = [
                dt for dt in order.order_line.mapped('expected_date_max')
                if dt
            ]
            order.expected_date_max = max(line_maxes) if line_maxes else False
            if order.expected_date_max and order.expected_date:
                order.expected_date_buffer_days = (
                    order.expected_date_max - order.expected_date
                ).days
            else:
                order.expected_date_buffer_days = 0

    @api.depends('expected_date', 'expected_date_max')
    def _compute_expected_date_display(self):
        for order in self:
            order.expected_date_min_display = _format_expected_date(
                self.env, order.expected_date,
            )
            order.expected_date_max_display = _format_expected_date(
                self.env, order.expected_date_max,
            )

    def action_open_expected_dates_detail(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': "Expected Dates Detail",
            'res_model': 'sale.order',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref(
                'sale_expected_delivery.view_sale_order_expected_dates_detail'
            ).id,
            'target': 'new',
        }
