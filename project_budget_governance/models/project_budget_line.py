from odoo import models, fields,api
from odoo.exceptions import ValidationError
from odoo import _

class ProjectBudgetLine(models.Model):
    _name = 'project.budget.line'
    _description = "Project Budget Line"
    _order = 'budget_id, id desc'

    budget_id = fields.Many2one('project.budget', string='Project Budget', required=True, ondelete='cascade')
    company_id = fields.Many2one('res.company', related = 'budget_id.company_id', store=True, readonly=True,string='Company')
    currency_id = fields.Many2one('res.currency',readonly=True,related='budget_id.currency_id',string='Currency')

    name = fields.Char(string='Name')
    planned_amount = fields.Monetary(string='Planned Amount', currency_field='currency_id')

    @api.constrains('planned_amount')
    def _check_planned_amount(self):
        for line in self:
           if line.planned_amount < 0:
               raise ValidationError(_('Planned amount must be greater than or equal to 0'))