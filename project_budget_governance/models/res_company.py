from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = 'res.company'

    budget_alert_threshold = fields.Float(
        string='Budget alert threshold (%)',
        default=80.0,
        help='Consumption percentage at which a warning activity is created.',
    )
    budget_block_threshold = fields.Float(
        string='Budget block threshold (%)',
        default=100.0,
        help='Consumption percentage at which operations are blocked.',
    )
    budget_block_overrun = fields.Boolean(
        string='Block over-budget operations',
        default=True,
        help='If enabled, purchase orders, vendor bills and line edits are blocked '
        'when the budget reaches the configured block threshold.',
    )

    @api.constrains('budget_alert_threshold', 'budget_block_threshold')
    def _check_budget_thresholds(self):
        for company in self:
            if not 0 <= company.budget_alert_threshold <= 100:
                raise ValidationError(_('The budget alert threshold must be between 0 and 100%.'))
            if not 0 <= company.budget_block_threshold <= 100:
                raise ValidationError(_('The budget block threshold must be between 0 and 100%.'))
            if company.budget_alert_threshold > company.budget_block_threshold:
                raise ValidationError(_('The budget alert threshold cannot be greater than the block threshold.'))
