from odoo import models, fields

class Budget(models.Model):
    _name = 'project.budget'
    _description = "Project Budget"
    _order = 'date_from desc,id desc'

    name = fields.Char(string='Name', required = True)
    project_id = fields.Many2one('project.project', string ='Project')
    state = fields.Selection([
        ('draft','Draft'),
        ('confirmed','Confirmed'),
        ('canceled','Canceled')
    ],default = 'draft',string='State')
    date_from = fields.Date(string='Date from')
    date_to = fields.Date(string='Date to')
