from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    """Recompute the new stored totals for existing budgets."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    budgets = env['project.budget'].search([])
    if budgets:
        budgets._refresh_totals()
