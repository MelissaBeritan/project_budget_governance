from odoo import api, fields, models


class ProjectProject(models.Model):
    _inherit = 'project.project'

    budget_ids = fields.One2many(
        'project.budget',
        'project_id',
        string='Budgets',
    )
    budget_count = fields.Integer(compute='_compute_budget_count', string='Budget Count')

    @api.depends('budget_ids')
    def _compute_budget_count(self):
        for project in self:
            project.budget_count = len(project.budget_ids)

    def action_view_budgets(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('project_budget_governance.project_budget_view_action')
        action['domain'] = [('project_id', '=', self.id)]
        action['context'] = {'default_project_id': self.id}
        return action
