from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    """Backfill participants so existing budgets remain visible after the
    record rules were changed to require company AND participant."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    budgets = env['project.budget'].search([])
    for budget in budgets:
        partners = budget.create_uid.partner_id | budget.project_id.user_id.partner_id
        for partner in partners:
            if partner and partner.active and partner not in budget.participant_ids:
                budget.participant_ids = [(4, partner.id)]
