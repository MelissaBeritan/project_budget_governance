from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    budget_alert_threshold = fields.Float(
        related='company_id.budget_alert_threshold',
        readonly=False,
    )
    budget_block_threshold = fields.Float(
        related='company_id.budget_block_threshold',
        readonly=False,
    )
    budget_block_overrun = fields.Boolean(
        related='company_id.budget_block_overrun',
        readonly=False,
    )
