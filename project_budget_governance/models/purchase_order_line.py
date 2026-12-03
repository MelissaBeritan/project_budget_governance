from odoo import api, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    _BUDGET_RELEVANT_FIELDS = {
        'product_id',
        'product_qty',
        'product_uom',
        'price_unit',
        'discount',
        'taxes_id',
        'analytic_distribution',
        'order_id',
    }

    def _budget_account_ids(self, extra_distributions=()):
        budget_line_model = self.env['project.budget.line']
        account_ids = set()
        for line in self:
            account_ids |= budget_line_model._get_analytic_account_ids(line.analytic_distribution)
        for distribution in extra_distributions:
            account_ids |= budget_line_model._get_analytic_account_ids(distribution)
        return account_ids

    def _budget_company_ids(self):
        return self.mapped('order_id.company_id').ids

    def _refresh_budget_totals(self, extra_distributions=()):
        account_ids = self._budget_account_ids(extra_distributions)
        if account_ids:
            self.env['project.budget.line']._refresh_totals_for_analytics(
                account_ids, company_ids=self._budget_company_ids()
            )

    def _check_budget_overrun(self, extra_distributions=()):
        account_ids = self._budget_account_ids(extra_distributions)
        if account_ids:
            self.env['project.budget.line']._check_overrun_for_analytics(
                account_ids, company_ids=self._budget_company_ids()
            )

    def _budget_is_committed(self):
        return any(line.order_id.state in ('purchase', 'done') for line in self)

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        if lines._budget_is_committed():
            lines._check_budget_overrun()
        return lines

    def write(self, vals):
        if not (self._BUDGET_RELEVANT_FIELDS & set(vals)):
            return super().write(vals)
        old_should_refresh = self._budget_is_committed()
        old_distributions = [line.analytic_distribution for line in self]
        result = super().write(vals)
        if self._budget_is_committed():
            self._check_budget_overrun(old_distributions)
        elif old_should_refresh:
            self._refresh_budget_totals(old_distributions)
        return result

    def unlink(self):
        should_refresh = self._budget_is_committed()
        account_ids = self._budget_account_ids()
        company_ids = self._budget_company_ids()
        result = super().unlink()
        if should_refresh and account_ids:
            self.env['project.budget.line']._refresh_totals_for_analytics(account_ids, company_ids=company_ids)
        return result
