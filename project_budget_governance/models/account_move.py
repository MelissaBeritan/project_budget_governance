from odoo import models


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _budget_analytic_account_ids(self):
        budget_line_model = self.env['project.budget.line']
        account_ids = set()
        for move in self:
            for line in move.line_ids:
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

    def _check_budget_overrun(self):
        account_ids = self._budget_analytic_account_ids()
        if account_ids:
            self.env['project.budget.line']._check_overrun_for_analytics(
                account_ids, company_ids=self._budget_company_ids()
            )

    def action_post(self):
        result = super().action_post()
        budget_line_model = self.env['project.budget.line']
        for move in self:
            account_ids = move._budget_analytic_account_ids()
            if not account_ids:
                continue
            company_ids = move.company_id.ids
            if move.move_type == 'in_invoice':
                budget_line_model._check_overrun_for_analytics(account_ids, company_ids=company_ids)
            else:
                # Refunds and other entries reduce or do not affect the actual
                # amount, so they must never be blocked by an overrun.
                budget_line_model._refresh_totals_for_analytics(account_ids, company_ids=company_ids)
        return result

    def button_draft(self):
        result = super().button_draft()
        self._refresh_budget_totals()
        return result

    def button_cancel(self):
        result = super().button_cancel()
        self._refresh_budget_totals()
        return result

    def unlink(self):
        account_ids = self._budget_analytic_account_ids()
        company_ids = self._budget_company_ids()
        result = super().unlink()
        if account_ids:
            self.env['project.budget.line']._refresh_totals_for_analytics(account_ids, company_ids=company_ids)
        return result
