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
    budget_default_approver_ids = fields.Many2many(
        'res.users',
        'res_company_budget_approver_rel',
        'company_id',
        'user_id',
        string='Default budget approvers',
        help='Users assigned by default to approve or reject new budget proposals. '
        'They must belong to the Budget Manager group.',
    )

    @api.constrains('budget_default_approver_ids')
    def _check_budget_default_approvers(self):
        manager_group = self.env.ref('project_budget_governance.group_budget_manager')
        admin_group = self.env.ref('base.group_system')
        for company in self:
            for user in company.budget_default_approver_ids:
                if manager_group not in user.groups_id and admin_group not in user.groups_id:
                    raise ValidationError(
                        _('Default approvers must belong to the Budget Manager group: %(user)s.', user=user.name)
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
