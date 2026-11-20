from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo import _

class ProjectBudgetChangeOrder(models.Model):
    _name = 'project.budget.change.order'
    _description = 'Project Budget Change Order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_request desc'

    budget_id = fields.Many2one('project.budget', string='Project Budget',required=True, ondelete = 'restrict', domain = "[('state','=','approved')]")
    name = fields.Char(string='Name',default=lambda self: self.env['ir.sequence'].next_by_code('project.budget.change.order'))
    description = fields.Text(string='Description')
    amount = fields.Monetary(currency_field='currency_id',string='Amount')

    state = fields.Selection([
        ('draft','Draft'),
        ('submitted','Submitted'),
        ('approved','Approved'),
        ('rejected','Rejected')
    ],default = 'draft', tracking = True, string = 'State')

    requested_by = fields.Many2one('res.users', default = lambda self:self.env.user, string= 'Requested By')
    approved_by = fields.Many2one('res.users', readonly=True, string = 'Approved By')
    date_request = fields.Date(default = fields.Date.context_today,string = 'Date Request')
    date_approval = fields.Date(readonly = True,string ='Date Approval')
    date_submitted = fields.Date(readonly=True, string='Date Submitted')
    company_id = fields.Many2one('res.company',related='budget_id.company_id', store = True ,readonly=True,string='Company')
    currency_id = fields.Many2one('res.currency',related='budget_id.currency_id', readonly=True,string='Currency')

    def action_submit(self):
        for order in self:
            if order.state != 'draft':
                raise UserError (_('Only draft orders can be submitted.'))
            order.state = 'submitted'
            order.date_submitted = fields.Date.context_today(self)

    def action_approve(self):
        for order in self:
            if order.state != 'submitted':
                raise UserError(_('Only submitted orders can be approved.'))
            if not self.env.user.has_group('project_budget_governance.group_budget_manager'):
                raise UserError(_('Only a manager can approve change orders.'))
            order.state = 'approved'
            order.approved_by = self.env.user
            order.date_approval = fields.Date.context_today(self)

    def action_reject(self):
        for order in self:
            if order.state != 'submitted':
                raise UserError(_('Only submitted orders can be rejected.'))
            if not self.env.user.has_group('project_budget_governance.group_budget_manager'):
                raise UserError(_('Only a manager can reject change orders.'))
            order.state = 'rejected'
            order.approved_by = self.env.user
            order.date_approval = fields.Date.context_today(self)

    def action_reset_draft(self):
        for order in self:
            if order.state != 'submitted':
                raise UserError(_('Only submitted orders can be reset to draft.'))
            order.state = 'draft'
            order.date_submitted = False
            order.approved_by = False
            order.date_approval = False



    #@api.model_create_multi
    #def create(self,vals_list):
    #    for vals in vals_list:
    #        if vals.get('name','New') == 'New':
    #            vals['name'] = self.env['ir.sequence'].next_by_code('project.budget.change.order') or 'New'
    #    return super().create(vals_list)
