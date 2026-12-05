from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare


class ProjectBudget(models.Model):
    _name = 'project.budget'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Project Budget'
    _order = 'date_from desc, id desc'

    name = fields.Char(
        string='Reference',
        default=lambda self: self.env['ir.sequence'].next_by_code('project.budget'),
        tracking=True,
        readonly=True,
        copy=False,
    )
    project_id = fields.Many2one('project.project', check_company=True, string='Project')
    participant_ids = fields.Many2many(
        'res.partner',
        string='Participants',
        default=lambda self: self.env.user.partner_id.ids,
    )
    approver_ids = fields.Many2many(
        'res.users',
        'project_budget_approver_rel',
        'budget_id',
        'user_id',
        string='Approvers',
        domain=[('share', '=', False)],
        default=lambda self: self.env.company.budget_default_approver_ids.ids,
        help='Users allowed to approve or reject this budget and its change orders. '
        'They must belong to the Budget Manager group. System administrators can '
        'always approve as a safety valve.',
    )
    line_ids = fields.One2many('project.budget.line', 'budget_id', string='Lines')
    approved_by = fields.Many2one('res.users', string='Approved by', readonly=True)
    submitted_by = fields.Many2one('res.users', string='Submitted By', readonly=True)
    rejected_by = fields.Many2one('res.users', string='Rejected By', readonly=True)
    date_approval = fields.Date(string='Date approval', readonly=True)
    date_submitted = fields.Date(string='Date submitted', readonly=True)
    date_rejected = fields.Date(string='Date Rejected', readonly=True)
    rejection_reason = fields.Text(string='Rejection Reason', readonly=True, copy=False, tracking=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', string='Currency', readonly=True, related='company_id.currency_id')

    state = fields.Selection(
        [
            ('draft', 'Proposal'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('canceled', 'Canceled'),
        ],
        default='draft',
        string='State',
        tracking=True,
    )

    date_from = fields.Date(string='Date from', tracking=True)
    date_to = fields.Date(string='Date to', tracking=True)

    change_order_ids = fields.One2many('project.budget.change.order', 'budget_id', string='Change Orders')

    # Stored totals are required to sort/group the list and to feed the OWL
    # cockpit. Purchase/account hooks refresh them when external data changes.
    total_planned = fields.Monetary(
        compute='_compute_totals',
        store=True,
        inverse='_inverse_total_planned',
        currency_field='currency_id',
        string='Total Planned',
    )
    total_available = fields.Monetary(
        compute='_compute_totals', store=True, currency_field='currency_id', string='Total Available'
    )
    total_committed = fields.Monetary(
        compute='_compute_totals', store=True, currency_field='currency_id', string='Total Committed'
    )
    total_actual = fields.Monetary(
        compute='_compute_totals', store=True, currency_field='currency_id', string='Total Actual'
    )
    approved_change_amount = fields.Monetary(
        compute='_compute_totals',
        store=True,
        currency_field='currency_id',
        string='Approved Change Orders',
    )
    consumed_pct = fields.Float(compute='_compute_totals', store=True, string='Consumed %')

    hide_cancel_button = fields.Boolean(compute='_compute_hide_cancel_button')
    can_reset_draft = fields.Boolean(compute='_compute_can_reset_draft')
    can_approve = fields.Boolean(compute='_compute_can_approve')
    can_edit_approvers = fields.Boolean(compute='_compute_can_edit_approvers')
    can_edit_total = fields.Boolean(compute='_compute_can_edit_total')

    @api.model_create_multi
    def create(self, vals_list):
        if any(vals.get('approver_ids') for vals in vals_list) and not self.env.user.has_group(
            'base.group_system'
        ):
            raise UserError(_('Only a system administrator can assign approvers.'))
        budgets = super().create(vals_list)
        for budget in budgets:
            partners = budget.create_uid.partner_id | budget.project_id.user_id.partner_id
            for partner in partners:
                if partner and partner.active and partner not in budget.participant_ids:
                    budget.sudo().participant_ids = [(4, partner.id)]
        return budgets

    @api.depends(
        'line_ids.planned_amount',
        'line_ids.committed_amount',
        'line_ids.actual_amount',
        'line_ids.analytic_account_id',
        'change_order_ids.state',
        'change_order_ids.amount',
        'company_id',
        'currency_id',
        'date_from',
        'date_to',
    )
    def _compute_totals(self):
        for budget in self:
            approved_changes = budget.change_order_ids.filtered(lambda co: co.state == 'approved')
            budget.approved_change_amount = sum(approved_changes.mapped('amount'))
            budget.total_planned = sum(budget.line_ids.mapped('planned_amount')) + budget.approved_change_amount
            budget.total_committed = sum(budget.line_ids.mapped('committed_amount'))
            budget.total_actual = sum(budget.line_ids.mapped('actual_amount'))
            budget.total_available = budget.total_planned - budget.total_committed - budget.total_actual
            spent = budget.total_committed + budget.total_actual
            if budget.total_planned:
                budget.consumed_pct = spent / budget.total_planned * 100
            elif spent:
                budget.consumed_pct = 100.0
            else:
                budget.consumed_pct = 0.0

    def _inverse_total_planned(self):
        """Allow entering the proposal total directly while the budget has no lines.

        The model is line based, so the total is the sum of the lines. When the
        user types a total on an empty draft budget, a single "General" line is
        created. As soon as the budget has lines, the total becomes read-only and
        is edited through them.
        """
        for budget in self:
            if budget.line_ids or not budget.total_planned or budget.approved_change_amount:
                continue
            self.env['project.budget.line'].create(
                {
                    'budget_id': budget.id,
                    'name': _('General'),
                    'planned_amount': budget.total_planned,
                }
            )

    @api.constrains('approver_ids')
    def _check_approvers(self):
        manager_group = self.env.ref('project_budget_governance.group_budget_manager')
        admin_group = self.env.ref('base.group_system')
        for budget in self:
            for user in budget.approver_ids:
                if manager_group not in user.groups_id and admin_group not in user.groups_id:
                    raise ValidationError(
                        _('Approvers must belong to the Budget Manager group: %(user)s.', user=user.name)
                    )

    def _is_budget_approver(self):
        self.ensure_one()
        if self.env.user.has_group('base.group_system'):
            return True
        submitter = self.submitted_by or self.create_uid
        if self.env.user == submitter:
            return False
        return self.env.user in self.approver_ids and self.env.user.has_group(
            'project_budget_governance.group_budget_manager'
        )

    def _notify_approvers(self):
        """Create an activity for each assigned approver when the proposal is submitted."""
        self.ensure_one()
        activity_type = self.env.ref('mail.mail_activity_data_todo')
        model_id = self.env['ir.model']._get_id('project.budget')
        for user in self.approver_ids:
            if user == self.env.user:
                continue
            existing = self.env['mail.activity'].search_count(
                [
                    ('res_model', '=', 'project.budget'),
                    ('res_id', '=', self.id),
                    ('user_id', '=', user.id),
                    ('summary', '=', 'Budget proposal awaiting your approval'),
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
                    'summary': 'Budget proposal awaiting your approval',
                    'note': _('Budget proposal %(budget)s is waiting for your approval.', budget=self.display_name),
                    'date_deadline': fields.Date.today(),
                }
            )

    def _close_approval_activities(self):
        activities = self.env['mail.activity'].search(
            [
                ('res_model', '=', 'project.budget'),
                ('res_id', 'in', self.ids),
                ('summary', '=', 'Budget proposal awaiting your approval'),
            ]
        )
        activities.unlink()

    def _refresh_totals(self):
        """Recompute stored totals after purchase/accounting changes.

        The line committed/actual amounts are non-stored and read from other
        models, so their caches are invalidated before recomputing the budget.
        """
        if not self:
            return
        lines = self.mapped('line_ids')
        lines.invalidate_recordset(['committed_amount', 'actual_amount', 'available_amount'])
        self.invalidate_recordset(
            [
                'total_planned',
                'total_committed',
                'total_actual',
                'total_available',
                'approved_change_amount',
                'consumed_pct',
            ]
        )
        # ``total_planned`` has an inverse to allow entering the proposal total.
        # Protect the computed fields while recomputing so the assignment below
        # updates the cache instead of calling ``write`` (and its business rules).
        protected_fields = [
            self._fields[name]
            for name in (
                'total_planned',
                'total_committed',
                'total_actual',
                'total_available',
                'approved_change_amount',
                'consumed_pct',
            )
        ]
        with self.env.protecting(protected_fields, self):
            self._compute_totals()

    def _is_over_budget(self):
        """Return True when an approved budget reaches its block threshold.

        Reaching exactly the threshold is not allowed: there must always be
        remaining budget. A budget with no planned amount is only blocked when
        something has actually been spent or committed against it.
        """
        self.ensure_one()
        company = self.company_id
        if self.state != 'approved' or not company.budget_block_overrun:
            return False
        spent = self.total_committed + self.total_actual
        if not spent:
            return False
        if not self.total_planned:
            return True
        return (
            float_compare(
                self.consumed_pct,
                company.budget_block_threshold,
                precision_digits=2,
            )
            >= 0
        )

    def _check_overrun(self):
        """Block any operation that would leave an approved budget at its limit."""
        over = self.filtered(lambda budget: budget._is_over_budget())
        if not over:
            return
        budget = over[0]
        spent = budget.total_committed + budget.total_actual
        raise UserError(
            _(
                'Budget %(budget)s has reached or exceeded its limit and the operation was blocked.\n'
                'Planned: %(planned).2f %(symbol)s\n'
                'Committed + actual: %(spent).2f %(symbol)s\n'
                'Consumed: %(pct).2f%%\n'
                'Increase the budget with an approved change order before continuing.'
            )
            % {
                'budget': budget.display_name,
                'planned': budget.total_planned,
                'spent': spent,
                'symbol': budget.currency_id.symbol or '',
                'pct': budget.consumed_pct,
            }
        )

    @api.constrains('date_to', 'date_from')
    def _check_dates(self):
        for budget in self:
            if budget.date_from and budget.date_to and budget.date_to < budget.date_from:
                raise ValidationError(_('End date must be greater than or equal to start date'))

    def _activity_notification(self):
        # Cron job: run as sudo so it works even when the scheduler user is not
        # a member of the budget groups.
        budget_model = self.env['project.budget'].sudo()
        activity_model = self.env['mail.activity'].sudo()
        # Safety net: refresh totals once a day even if an external change did
        # not go through the purchase/account hooks.
        budget_model.search([])._refresh_totals()
        budgets = budget_model.search([('state', '=', 'approved')])
        activity_type = self.env.ref('mail.mail_activity_data_todo')
        budget_model_id = self.env['ir.model']._get_id('project.budget')
        for budget in budgets:
            if not budget.project_id.user_id:
                continue

            company = budget.company_id
            alert_threshold = company.budget_alert_threshold
            block_threshold = company.budget_block_threshold
            reached_block = float_compare(budget.consumed_pct, block_threshold, precision_digits=2) >= 0
            reached_alert = float_compare(budget.consumed_pct, alert_threshold, precision_digits=2) >= 0

            if reached_block:
                existing = activity_model.search_count(
                    [
                        ('res_model', '=', 'project.budget'),
                        ('res_id', '=', budget.id),
                        ('summary', '=', 'Critical: budget at or above block threshold'),
                    ]
                )
                if not existing:
                    activity_model.create(
                        {
                            'res_model': 'project.budget',
                            'res_model_id': budget_model_id,
                            'res_id': budget.id,
                            'activity_type_id': activity_type.id,
                            'user_id': budget.project_id.user_id.id,
                            'summary': 'Critical: budget at or above block threshold',
                            'note': _(
                                'Budget %(budget)s has consumed %(pct).2f%% (block threshold: %(threshold).2f%%).'
                            )
                            % {
                                'budget': budget.display_name,
                                'pct': budget.consumed_pct,
                                'threshold': block_threshold,
                            },
                            'date_deadline': fields.Date.today(),
                        }
                    )
            elif reached_alert:
                existing = activity_model.search_count(
                    [
                        ('res_model', '=', 'project.budget'),
                        ('res_id', '=', budget.id),
                        ('summary', '=', 'Warning: budget at or above alert threshold'),
                    ]
                )
                if not existing:
                    activity_model.create(
                        {
                            'res_model': 'project.budget',
                            'res_model_id': budget_model_id,
                            'res_id': budget.id,
                            'activity_type_id': activity_type.id,
                            'user_id': budget.project_id.user_id.id,
                            'summary': 'Warning: budget at or above alert threshold',
                            'note': _(
                                'Budget %(budget)s has consumed %(pct).2f%% (alert threshold: %(threshold).2f%%).'
                            )
                            % {
                                'budget': budget.display_name,
                                'pct': budget.consumed_pct,
                                'threshold': alert_threshold,
                            },
                            'date_deadline': fields.Date.today(),
                        }
                    )

    _PROTECTED_AFTER_SUBMIT = {
        'line_ids',
        'total_planned',
        'project_id',
        'company_id',
        'date_from',
        'date_to',
        'participant_ids',
        'approver_ids',
    }

    def write(self, vals):
        is_admin = self.env.user.has_group('base.group_system')
        if 'approver_ids' in vals and not is_admin:
            raise UserError(_('Only a system administrator can assign approvers.'))
        for budget in self:
            if budget.state in ('submitted', 'rejected'):
                protected = set(self._PROTECTED_AFTER_SUBMIT)
                if is_admin:
                    # The administrator may reassign approvers, but the proposal
                    # itself must still be reset to draft before it is edited.
                    protected.discard('approver_ids')
                if protected.intersection(vals):
                    raise UserError(_('This proposal is read-only. Reset it to draft to edit it.'))
            if budget.state in ('approved', 'canceled'):
                if self._PROTECTED_AFTER_SUBMIT.intersection(vals):
                    raise UserError(
                        _('An approved or canceled budget cannot be modified. Use a change order.')
                    )
        result = super().write(vals)
        if 'project_id' in vals:
            # Keep the project manager as participant so the record rules do not
            # hide the budget from the person responsible for the project.
            for budget in self:
                partner = budget.project_id.user_id.partner_id
                if partner and partner.active and partner not in budget.participant_ids:
                    budget.sudo().participant_ids = [(4, partner.id)]
        return result

    def action_submit(self):
        for budget in self:
            if budget.state != 'draft':
                raise UserError(_('Only draft budgets can be submitted.'))
            if not budget.line_ids:
                raise UserError(_('You cannot submit a budget without lines.'))
            if not budget.approver_ids:
                raise UserError(
                    _(
                        'Assign at least one approver before submitting the proposal. '
                        'Ask an administrator to configure default approvers or to '
                        'assign them on this proposal.'
                    )
                )
            budget.state = 'submitted'
            budget.date_submitted = fields.Date.context_today(self)
            budget.submitted_by = self.env.user
            budget.message_post(body=_('Budget proposal submitted for approval.'))
            budget._notify_approvers()

    def action_approve(self):
        for budget in self:
            if budget.state != 'submitted':
                raise UserError(_('Only submitted budgets can be approved.'))
            if not budget._is_budget_approver():
                raise UserError(_('Only the approvers assigned to this budget can approve it.'))
            budget.state = 'approved'
            budget.approved_by = self.env.user
            budget.date_approval = fields.Date.context_today(self)
            budget.message_post(body=_('Budget approved.'))
            budget._close_approval_activities()

    def action_reject(self):
        self.ensure_one()
        if self.state != 'submitted':
            raise UserError(_('Only submitted budgets can be rejected.'))
        if not self._is_budget_approver():
            raise UserError(_('Only the approvers assigned to this budget can reject it.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reject Budget'),
            'res_model': 'project.budget.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_res_model': self._name,
                'default_res_id': self.id,
            },
        }

    def action_reject_with_reason(self, reason):
        for budget in self:
            if budget.state != 'submitted':
                raise UserError(_('Only submitted budgets can be rejected.'))
            if not budget._is_budget_approver():
                raise UserError(_('Only the approvers assigned to this budget can reject it.'))
            reason = (reason or '').strip()
            if not reason:
                raise UserError(_('Please enter the reason for the rejection.'))
            budget.state = 'rejected'
            budget.rejected_by = self.env.user
            budget.date_rejected = fields.Date.context_today(self)
            budget.rejection_reason = reason
            budget.message_post(
                body=_('Budget rejected. Reason: %(reason)s', reason=reason),
                message_type='comment',
                subtype_xmlid='mail.mt_comment',
            )
            budget._close_approval_activities()

    def action_reset_draft(self):
        for budget in self:
            if budget.state not in ('submitted', 'rejected'):
                raise UserError(_('Only submitted or rejected budgets can be reset to draft.'))
            submitter = budget.submitted_by or budget.create_uid
            if submitter != self.env.user and not self.env.user.has_group(
                'project_budget_governance.group_budget_manager'
            ):
                raise UserError(
                    _('Only the user who submitted the budget or a manager can reset it to draft.')
                )
            budget.state = 'draft'
            budget.date_submitted = False
            budget.submitted_by = False
            budget.rejected_by = False
            budget.date_rejected = False
            budget.rejection_reason = False
            budget.approved_by = False
            budget.date_approval = False
            budget.message_post(body=_('Budget reset to draft.'))
            budget._close_approval_activities()

    def action_cancel(self):
        for budget in self:
            if budget.state == 'canceled':
                raise UserError(_('This budget is already canceled.'))
            if budget.state == 'approved' and not self.env.user.has_group(
                'project_budget_governance.group_budget_manager'
            ):
                raise UserError(_('Only a manager can cancel an approved budget.'))
            if budget.change_order_ids.filtered(lambda co: co.state == 'approved'):
                raise UserError(
                    _('You cannot cancel a budget with approved change orders. Create a reduction change order first.')
                )
            for change_order in budget.change_order_ids.filtered(lambda co: co.state in ('draft', 'submitted')):
                change_order.action_cancel()
            budget.state = 'canceled'
            budget.message_post(body=_('Budget canceled.'))
            budget._close_approval_activities()

    @api.depends('state')
    def _compute_hide_cancel_button(self):
        for budget in self:
            is_manager = self.env.user.has_group('project_budget_governance.group_budget_manager')
            if budget.state in ('draft', 'submitted'):
                budget.hide_cancel_button = False  # any user can cancel
            elif budget.state == 'approved':
                budget.hide_cancel_button = not is_manager  # managers only
            else:
                budget.hide_cancel_button = True  # rejected, canceled or unknown: nobody

    @api.depends('state', 'submitted_by', 'create_uid')
    def _compute_can_reset_draft(self):
        is_manager = self.env.user.has_group('project_budget_governance.group_budget_manager')
        for budget in self:
            submitter = budget.submitted_by or budget.create_uid
            budget.can_reset_draft = budget.state in ('submitted', 'rejected') and (
                is_manager or submitter == self.env.user
            )

    @api.depends('state', 'approver_ids', 'submitted_by', 'create_uid')
    def _compute_can_approve(self):
        for budget in self:
            budget.can_approve = budget.state == 'submitted' and budget._is_budget_approver()

    @api.depends('state')
    def _compute_can_edit_approvers(self):
        is_admin = self.env.user.has_group('base.group_system')
        for budget in self:
            budget.can_edit_approvers = is_admin and budget.state in ('draft', 'submitted')

    @api.depends('state', 'line_ids', 'approved_change_amount')
    def _compute_can_edit_total(self):
        for budget in self:
            budget.can_edit_total = (
                budget.state == 'draft'
                and not budget.line_ids
                and not budget.approved_change_amount
            )
