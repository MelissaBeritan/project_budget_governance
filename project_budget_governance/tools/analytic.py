from collections import defaultdict

from odoo.tools import float_compare


def allocate_analytic_distribution(env, distribution):
    """Return the ratio of the amount that Odoo assigns to each analytic account.

    Odoo stores an analytic distribution as ``{"account_a,account_b": 100}``.
    On posting, ``account.move.line._prepare_analytic_distribution_line`` keeps
    one account per plan for that key: if several accounts belong to the same
    plan, the last one wins; if they belong to different plans, each plan
    receives the full amount.

    This helper mirrors that behaviour outside ``account.move.line`` (purchase
    order lines do not create analytic lines until they are invoiced). The
    integration tests keep it aligned with Odoo's real behaviour.
    """
    allocations = defaultdict(float)
    if not distribution:
        return allocations

    precision = env['decimal.precision'].precision_get('Percentage Analytic')
    cumulative_by_plan = defaultdict(float)
    account_model = env['account.analytic.account']

    for key, value in distribution.items():
        value = float(value)
        account_ids = [int(account_id) for account_id in str(key).split(',') if account_id]
        accounts = account_model.browse(account_ids).exists()
        if not accounts:
            continue

        ratio = 0.0
        last_account_by_plan = {}
        for account in accounts:
            cumulative = cumulative_by_plan.get(account.root_plan_id, 0.0)
            distribution_plan = cumulative + value
            if float_compare(distribution_plan, 100, precision_digits=precision) == 0:
                ratio = (100.0 - cumulative) / 100.0
            else:
                ratio = value / 100.0
            cumulative_by_plan[account.root_plan_id] = distribution_plan
            last_account_by_plan[account.root_plan_id] = account

        for account in last_account_by_plan.values():
            allocations[account.id] += ratio

    return allocations
