from odoo import api, models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    _BUDGET_RELEVANT_FIELDS = {
        'move_id',
        'product_id',
        'product_uom_id',
        'quantity',
        'price_unit',
        'discount',
        'tax_ids',
        'account_id',
        'balance',
        'amount_currency',
        'analytic_distribution',
        'display_type',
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
        return self.mapped('move_id.company_id').ids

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

    def _budget_is_posted(self):
        return any(line.move_id.state == 'posted' for line in self)

    def _budget_blocks_overrun(self):
        """Only vendor bills can increase the actual amount.

        Refunds and other journal entries must always be allowed to post, even
        when the budget is already over its limit, because they reduce or do
        not affect the executed amount.
        """
        return any(line.move_id.state == 'posted' and line.move_id.move_type == 'in_invoice' for line in self)

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        if lines._budget_blocks_overrun():
            lines._check_budget_overrun()
        return lines

    def write(self, vals):
        if not (self._BUDGET_RELEVANT_FIELDS & set(vals)):
            return super().write(vals)
        old_should_refresh = self._budget_is_posted()
        old_distributions = [line.analytic_distribution for line in self]
        result = super().write(vals)
        if self._budget_blocks_overrun():
            self._check_budget_overrun(old_distributions)
        elif self._budget_is_posted() or old_should_refresh:
            self._refresh_budget_totals(old_distributions)
        return result

    def unlink(self):
        should_refresh = self._budget_is_posted()
        account_ids = self._budget_account_ids()
        company_ids = self._budget_company_ids()
        result = super().unlink()
        if should_refresh and account_ids:
            self.env['project.budget.line']._refresh_totals_for_analytics(account_ids, company_ids=company_ids)
        return result
