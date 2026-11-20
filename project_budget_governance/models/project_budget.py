from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from odoo import _

class ProjectBudget(models.Model):
    _name = 'project.budget'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Project Budget"
    _order = 'date_from desc, id desc'


    name = fields.Char(string='Reference', default=lambda self: self.env['ir.sequence'].next_by_code('project.budget'),
                       tracking=True, readonly = True,copy=False)
    project_id = fields.Many2one('project.project', check_company = True ,string ='Project')
    participant_ids = fields.Many2many('res.partner', string='Participants')
    line_ids = fields.One2many('project.budget.line','budget_id', string='Lines')
    approved_by = fields.Many2one('res.users',string='Approved by',readonly=True)
    date_approval = fields.Date(string='Date approval',readonly=True)
    date_submitted = fields.Date(string='Date submitted',readonly=True)
    company_id = fields.Many2one('res.company',string='Company', required=True, default= lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', string = 'Currency', readonly=True, related='company_id.currency_id')

    state = fields.Selection([
        ('draft','Draft'),
        ('submitted','Submitted'),
        ('approved','Approved'),
        ('canceled','Canceled')
    ],default = 'draft',string='State',tracking=True)

    date_from = fields.Date(string='Date from',tracking=True)
    date_to = fields.Date(string='Date to',tracking=True)

    change_order_ids = fields.One2many('project.budget.change.order','budget_id',string='Change Orders')

    # Fields calculated
    total_planned = fields.Monetary( compute = '_compute_totals', store = True, currency_field = 'currency_id' ,string='Total Planned')
    total_available = fields.Monetary(compute = '_compute_totals', store = True ,string='Total Available', currency_field = 'currency_id')

    hide_cancel_button = fields.Boolean(compute='_compute_hide_cancel_button')

    @api.depends('line_ids.planned_amount')
    def _compute_totals(self):
        for budget in self:
            budget.total_planned = sum(budget.line_ids.mapped('planned_amount'))
            budget.total_available = budget.total_planned

    @api.constrains('date_to','date_from')
    def _check_dates(self):
        for budget in self:
            if budget.date_from and budget.date_to and budget.date_to < budget.date_from:
                raise ValidationError(_('End date must be greater than or equal to start date'))

    def action_submit(self):
        for budget in self:
            if budget.state != 'draft':
                raise UserError (_('Solo se pueden enviar presupuestos en borrador'))
            budget.state = 'submitted'
            budget.date_submitted = fields.Date.context_today(self)

    def action_approve(self):
        for budget in self:
            if budget.state != 'submitted':
                raise UserError (_('No se pueden aprobar presupuestos no enviados'))
            if not self.env.user.has_group('project_budget_governance.group_budget_manager'):
                raise UserError('Solo un manager puede aprobar presupuestos.')
            budget.state = 'approved'
            budget.approved_by = self.env.user
            budget.date_approval = fields.Date.context_today(self)

    def action_reject(self):
        for budget in self:
            if budget.state != 'submitted':
                raise UserError (_('No se pueden rechazar presupuestos no enviados'))
            if not self.env.user.has_group('project_budget_governance.group_budget_manager'):
                raise UserError('Solo un manager puede rechazar presupuestos.')
            budget.state = 'draft'
            budget.message_post(
                body="Budget rejected",
                message_type="comment",
                subtype_xmlid="mail.mt_comment"
            )

    def action_cancel(self):
        for budget in self:
            if budget.state == 'canceled':
                raise UserError(_('This budget is already canceled.'))
            if budget.state == 'approved' and not self.env.user.has_group('project_budget_governance.group_budget_manager'):
                raise UserError('Only a manager can cancel an approved budget.')
            budget.state = 'canceled'

    def _compute_hide_cancel_button(self):
        for budget in self:
            is_manager = self.env.user.has_group(
                'project_budget_governance.group_budget_manager'
            )
            if budget.state in ('draft', 'submitted'):
                budget.hide_cancel_button = False  # todos pueden cancelar
            elif budget.state == 'approved':
                budget.hide_cancel_button = not is_manager  # solo manager
            else:
                budget.hide_cancel_button = True  # canceled u otro: nadie

    #@api.model_create_multi
    #def create(self, vals_list):
    #    for vals in vals_list:
    #        if vals.get('name', 'New') == 'New':
    #            vals['name'] = self.env['ir.sequence'].next_by_code('project.budget') or 'New'
    #    return super().create(vals_list)
