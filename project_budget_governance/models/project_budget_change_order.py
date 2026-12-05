from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ProjectBudgetChangeOrder(models.Model):
    _name = 'project.budget.change.order'
    _description = 'Project Budget Change Order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_request desc'

    budget_id = fields.Many2one(
        'project.budget',
        string='Project Budget',
        required=True,
        ondelete='restrict',
        domain="[('state','=','approved')]",
    )
    name = fields.Char(
        string='Name',
        readonly=True,
        default=lambda self: self.env['ir.sequence'].next_by_code('project.budget.change.order'),
    )
    description = fields.Text(string='Description')
    amount = fields.Monetary(currency_field='currency_id', string='Amount')

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('canceled', 'Canceled'),
            ('rejected', 'Rejected'),
        ],
        default='draft',
        tracking=True,
        string='State',
    )

    requested_by = fields.Many2one('res.users', default=lambda self: self.env.user, string='Requested By')
    approved_by = fields.Many2one('res.users', readonly=True, string='Approved By')
    rejected_by = fields.Many2one('res.users', readonly=True, string='Rejected By')
    submitted_by = fields.Many2one('res.users', readonly=True, string='Submitted By')
    date_request = fields.Date(default=fields.Date.context_today, string='Date Request')
    date_approval = fields.Date(readonly=True, string='Date Approval')
    date_submitted = fields.Date(readonly=True, string='Date Submitted')
    date_rejected = fields.Date(readonly=True, string='Date Rejected')
    rejection_reason = fields.Text(string='Rejection Reason', readonly=True, copy=False, tracking=True)
    company_id = fields.Many2one(
        'res.company', related='budget_id.company_id', store=True, readonly=True, string='Company'
    )
    currency_id = fields.Many2one('res.currency', related='budget_id.currency_id', readonly=True, string='Currency')
    hide_cancel_button = fields.Boolean(compute='_compute_hide_cancel_button')
    can_reset_draft = fields.Boolean(compute='_compute_can_reset_draft')
    can_approve = fields.Boolean(compute='_compute_can_approve')

    @api.constrains('budget_id')
    def _check_budget_state(self):
        for order in self:
            if order.budget_id and order.budget_id.state != 'approved':
                raise ValidationError(_('Change orders can only be created for approved budgets.'))

    @api.depends('state')
    def _compute_hide_cancel_button(self):
        for order in self:
            # Cancel is available while the order is not approved (and not already
            # canceled). Approved orders must be reverted with a reduction order.
            order.hide_cancel_button = order.state in ('approved', 'canceled')

    @api.depends('state', 'submitted_by', 'requested_by', 'create_uid')
    def _compute_can_reset_draft(self):
        is_manager = self.env.user.has_group('project_budget_governance.group_budget_manager')
        for order in self:
            submitter = order.submitted_by or order.requested_by or order.create_uid
            order.can_reset_draft = order.state in ('submitted', 'rejected') and (
                is_manager or submitter == self.env.user
            )

    @api.depends('state', 'budget_id.approver_ids', 'submitted_by', 'requested_by', 'create_uid')
    def _compute_can_approve(self):
        for order in self:
            order.can_approve = order.state == 'submitted' and order._is_budget_approver()

    def action_submit(self):
        for order in self:
            if order.state != 'draft':
                raise UserError(_('Only draft change orders can be submitted.'))
            order.state = 'submitted'
            order.date_submitted = fields.Date.context_today(self)
            order.submitted_by = self.env.user
            order.message_post(body=_('Change order submitted for approval.'))
            order._notify_approvers()

    def _is_budget_approver(self):
        self.ensure_one()
        if self.env.user.has_group('base.group_system'):
            return True
        submitter = self.submitted_by or self.requested_by or self.create_uid
        if self.env.user == submitter:
            return False
        return self.env.user in self.budget_id.approver_ids and self.env.user.has_group(
            'project_budget_governance.group_budget_manager'
        )

    def _notify_approvers(self):
        self.ensure_one()
        activity_type = self.env.ref('mail.mail_activity_data_todo')
        model_id = self.env['ir.model']._get_id('project.budget.change.order')
        for user in self.budget_id.approver_ids:
            if user == self.env.user:
                continue
            existing = self.env['mail.activity'].search_count(
                [
                    ('res_model', '=', 'project.budget.change.order'),
                    ('res_id', '=', self.id),
                    ('user_id', '=', user.id),
                    ('summary', '=', 'Change order awaiting your approval'),
                ]
            )
            if existing:
                continue
            self.env['mail.activity'].create(
                {
                    'res_model_id': model_id,
                    'res_id': self.id,
                    'activity_type_id': activity_type.id,
                    'user_id': user.id,
                    'summary': 'Change order awaiting your approval',
                    'note': _(
                        'Change order %(order)s is waiting for your approval.',
                        order=self.display_name,
                    ),
                    'date_deadline': fields.Date.today(),
                }
            )

    def _close_approval_activities(self):
        activities = self.env['mail.activity'].search(
            [
                ('res_model', '=', 'project.budget.change.order'),
                ('res_id', 'in', self.ids),
                ('summary', '=', 'Change order awaiting your approval'),
            ]
        )
        activities.unlink()

    def action_approve(self):
        for order in self:
            if order.state != 'submitted':
                raise UserError(_('Only submitted orders can be approved.'))
            if not order._is_budget_approver():
                raise UserError(_('Only the approvers assigned to the budget can approve change orders.'))
            order.state = 'approved'
            order.approved_by = self.env.user
            order.date_approval = fields.Date.context_today(self)
            order.message_post(body=_('Change order approved.'))
            order._close_approval_activities()

    def action_reject(self):
        self.ensure_one()
        if self.state != 'submitted':
            raise UserError(_('Only submitted orders can be rejected.'))
        if not self._is_budget_approver():
            raise UserError(_('Only the approvers assigned to the budget can reject change orders.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reject Change Order'),
            'res_model': 'project.budget.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_res_model': self._name,
                'default_res_id': self.id,
            },
        }

    def action_reject_with_reason(self, reason):
        for order in self:
            if order.state != 'submitted':
                raise UserError(_('Only submitted orders can be rejected.'))
            if not order._is_budget_approver():
                raise UserError(_('Only the approvers assigned to the budget can reject change orders.'))
            reason = (reason or '').strip()
            if not reason:
                raise UserError(_('Please enter the reason for the rejection.'))
            order.state = 'rejected'
            order.rejected_by = self.env.user
            order.date_rejected = fields.Date.context_today(self)
            order.rejection_reason = reason
            order.message_post(
                body=_('Change order rejected. Reason: %(reason)s', reason=reason),
                message_type='comment',
                subtype_xmlid='mail.mt_comment',
            )
            order._close_approval_activities()

    def action_cancel(self):
        for order in self:
            if order.state == 'canceled':
                raise UserError(_('This order is already canceled.'))
            if order.state == 'approved':
                raise UserError(
                    _(
                        'An approved change order cannot be cancelled. '
                        'Create a reduction change order to revert the impact.'
                    )
                )
            order.state = 'canceled'
            order.message_post(body=_('Change order canceled.'))
            order._close_approval_activities()

    def action_reset_draft(self):
        for order in self:
            if order.state not in ('submitted', 'rejected'):
                raise UserError(_('Only submitted or rejected orders can be reset to draft.'))
            submitter = order.submitted_by or order.requested_by or order.create_uid
            if submitter != self.env.user and not self.env.user.has_group(
                'project_budget_governance.group_budget_manager'
            ):
                raise UserError(_('Only the user who submitted the change order or a manager can reset it to draft.'))
            order.state = 'draft'
            order.date_submitted = False
            order.date_rejected = False
            order.rejection_reason = False
            order.submitted_by = False
            order.rejected_by = False
            order.approved_by = False
            order.date_approval = False
            order.message_post(body=_('Change order reset to draft.'))
            order._close_approval_activities()

    def write(self, vals):
        protected = {'amount', 'budget_id', 'description', 'requested_by', 'date_request'}
        for order in self:
            if order.state in ('submitted', 'rejected') and protected.intersection(vals):
                raise UserError(_('This change order is read-only. Reset it to draft to edit it.'))
            if order.state in ('approved', 'canceled') and protected.intersection(vals):
                raise UserError(
                    _(
                        'An approved or canceled change order cannot be modified. '
                        'Create a reduction change order instead.'
                    )
                )
        return super().write(vals)
