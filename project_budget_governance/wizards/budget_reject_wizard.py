from odoo import _, api, fields, models
from odoo.exceptions import UserError

REJECTABLE_MODELS = ('project.budget', 'project.budget.change.order')


class ProjectBudgetRejectWizard(models.TransientModel):
    _name = 'project.budget.reject.wizard'
    _description = 'Reject Budget Proposal'

    res_model = fields.Char(string='Model', required=True)
    res_id = fields.Integer(string='Record ID', required=True)
    record_name = fields.Char(string='Record', compute='_compute_record_name')
    reason = fields.Text(
        string='Rejection Reason',
        required=True,
        help='Explain why the proposal is rejected. The reason is stored on the '
        'record and posted in the chatter.',
    )

    @api.depends('res_model', 'res_id')
    def _compute_record_name(self):
        for wizard in self:
            wizard.record_name = ''
            if wizard.res_model in REJECTABLE_MODELS and wizard.res_id:
                record = self.env[wizard.res_model].browse(wizard.res_id).exists()
                if record:
                    wizard.record_name = record.display_name

    def action_confirm(self):
        self.ensure_one()
        if self.res_model not in REJECTABLE_MODELS:
            raise UserError(_('This proposal cannot be rejected from here.'))
        record = self.env[self.res_model].browse(self.res_id).exists()
        if not record:
            raise UserError(_('The proposal no longer exists.'))
        record.action_reject_with_reason(self.reason)
        return {'type': 'ir.actions.act_window_close'}
