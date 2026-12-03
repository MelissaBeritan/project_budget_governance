from odoo import models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def _budget_analytic_account_ids(self):
        budget_line_model = self.env['project.budget.line']
        account_ids = set()
        for order in self:
            for line in order.order_line:
                account_ids |= budget_line_model._get_analytic_account_ids(line.analytic_distribution)
        return account_ids

    def _budget_company_ids(self):
        return self.mapped('company_id').ids

    def _refresh_budget_totals(self):
        account_ids = self._budget_analytic_account_ids()
        if account_ids:
            self.env['project.budget.line']._refresh_totals_for_analytics(
                account_ids, company_ids=self._budget_company_ids()
            )

    def write(self, vals):
        old_states = {order.id: order.state for order in self}
        result = super().write(vals)
        if {'state', 'date_order', 'currency_id', 'company_id'} & set(vals):
            account_ids = self._budget_analytic_account_ids()
            if not account_ids:
                return result
            budget_line_model = self.env['project.budget.line']
            if vals.get('state') == 'purchase':
                orders_to_check = self.filtered(
                    lambda order: old_states.get(order.id) in ('draft', 'sent', 'to approve', 'cancel')
                )
                if orders_to_check:
                    budget_line_model._check_overrun_for_analytics(account_ids, company_ids=self._budget_company_ids())
                    return result
            budget_line_model._refresh_totals_for_analytics(account_ids, company_ids=self._budget_company_ids())
        return result

    def unlink(self):
        should_refresh = any(order.state in ('purchase', 'done') for order in self)
        account_ids = self._budget_analytic_account_ids()
        company_ids = self._budget_company_ids()
        result = super().unlink()
        if should_refresh and account_ids:
            self.env['project.budget.line']._refresh_totals_for_analytics(account_ids, company_ids=company_ids)
        return result
