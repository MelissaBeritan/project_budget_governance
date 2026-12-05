from collections import defaultdict
from datetime import datetime, time

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..tools.analytic import allocate_analytic_distribution


class ProjectBudgetLine(models.Model):
    _name = 'project.budget.line'
    _description = 'Project Budget Line'
    _order = 'budget_id, id desc'

    budget_id = fields.Many2one('project.budget', string='Project Budget', required=True, ondelete='cascade')
    company_id = fields.Many2one(
        'res.company', related='budget_id.company_id', store=True, readonly=True, string='Company'
    )
    currency_id = fields.Many2one('res.currency', readonly=True, related='budget_id.currency_id', string='Currency')

    analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account')
    committed_amount = fields.Monetary(
        string='Committed Amount', currency_field='currency_id', compute='_compute_committed_amount'
    )
    actual_amount = fields.Monetary(
        string='Actual Amount', currency_field='currency_id', compute='_compute_actual_amount'
    )

    name = fields.Char(string='Name')
    planned_amount = fields.Monetary(string='Planned Amount', currency_field='currency_id')
    available_amount = fields.Monetary(
        string='Available Amount',
        compute='_compute_available_amount',
        currency_field='currency_id',
    )

    @api.depends('planned_amount', 'committed_amount', 'actual_amount')
    def _compute_available_amount(self):
        for line in self:
            line.available_amount = line.planned_amount - line.committed_amount - line.actual_amount

    @api.constrains('planned_amount')
    def _check_planned_amount(self):
        for line in self:
            if line.planned_amount < 0:
                raise ValidationError(_('Planned amount must be greater than or equal to 0'))

    @api.depends(
        'analytic_account_id',
        'budget_id.company_id',
        'budget_id.currency_id',
        'budget_id.date_from',
        'budget_id.date_to',
    )
    def _compute_committed_amount(self):
        """Committed = pending amount of confirmed purchase orders in the budget period.

        Only the part of each purchase order line that has not been invoiced yet
        is considered committed. This keeps ``committed`` and ``actual`` disjoint:
        a fully invoiced order contributes 0 to committed and its invoice is
        counted in ``actual_amount``. ``price_subtotal`` is expressed in the
        purchase order currency, so it is converted to the company currency.
        """
        cache = {}
        for line in self:
            if not line.analytic_account_id:
                line.committed_amount = 0.0
                continue
            key = (line.company_id.id, line.budget_id.date_from, line.budget_id.date_to)
            if key not in cache:
                cache[key] = self._committed_by_analytic_account(*key)
            line.committed_amount = cache[key].get(line.analytic_account_id.id, 0.0)

    @api.model
    def _committed_by_analytic_account(self, company_id, date_from, date_to):
        domain = [
            ('order_id.state', 'in', ('purchase', 'done')),
            ('company_id', '=', company_id),
        ]
        if date_from:
            domain.append(('order_id.date_order', '>=', datetime.combine(date_from, time.min)))
        if date_to:
            domain.append(('order_id.date_order', '<=', datetime.combine(date_to, time.max)))

        amounts = defaultdict(float)
        purchase_lines = self.env['purchase.order.line'].sudo().search(domain)
        if not purchase_lines:
            return amounts

        posted_qty = defaultdict(float)
        invoice_lines = (
            self.env['account.move.line']
            .sudo()
            .search(
                [
                    ('parent_state', '=', 'posted'),
                    ('move_id.move_type', 'in', ('in_invoice', 'in_refund')),
                    ('purchase_line_id', 'in', purchase_lines.ids),
                    ('display_type', '=', 'product'),
                ]
            )
        )
        for invoice_line in invoice_lines:
            qty = invoice_line.quantity
            if invoice_line.product_uom_id and invoice_line.purchase_line_id.product_uom:
                qty = invoice_line.product_uom_id._compute_quantity(qty, invoice_line.purchase_line_id.product_uom)
            if invoice_line.move_id.move_type == 'in_refund':
                qty = -qty
            posted_qty[invoice_line.purchase_line_id.id] += qty

        for order_line in purchase_lines:
            distribution = order_line.analytic_distribution or {}
            if not distribution:
                continue
            order_qty = order_line.product_qty or 0.0
            if order_qty:
                remaining_ratio = min(
                    1.0,
                    max(0.0, 1.0 - posted_qty.get(order_line.id, 0.0) / order_qty),
                )
            else:
                remaining_ratio = 1.0
            if remaining_ratio <= 0:
                continue
            date = order_line.order_id.date_order.date() if order_line.order_id.date_order else fields.Date.today()
            amount = (
                order_line.currency_id._convert(
                    order_line.price_subtotal,
                    order_line.company_id.currency_id,
                    order_line.company_id,
                    date,
                )
                * remaining_ratio
            )
            for account_id, ratio in self._get_distribution_allocations(distribution).items():
                amounts[account_id] += amount * ratio
        return amounts

    @api.depends(
        'analytic_account_id',
        'budget_id.company_id',
        'budget_id.currency_id',
        'budget_id.date_from',
        'budget_id.date_to',
    )
    def _compute_actual_amount(self):
        """Executed = posted vendor bills and refunds in the budget period.

        ``balance`` is already expressed in the company currency. Refunds have a
        negative balance, so they reduce the executed amount instead of adding to it.
        """
        cache = {}
        for line in self:
            if not line.analytic_account_id:
                line.actual_amount = 0.0
                continue
            key = (line.company_id.id, line.budget_id.date_from, line.budget_id.date_to)
            if key not in cache:
                cache[key] = self._actual_by_analytic_account(*key)
            line.actual_amount = cache[key].get(line.analytic_account_id.id, 0.0)

    @api.model
    def _actual_by_analytic_account(self, company_id, date_from, date_to):
        domain = [
            ('parent_state', '=', 'posted'),
            ('move_id.move_type', 'in', ('in_invoice', 'in_refund')),
            ('company_id', '=', company_id),
        ]
        if date_from:
            domain.append(('date', '>=', date_from))
        if date_to:
            domain.append(('date', '<=', date_to))

        amounts = defaultdict(float)
        move_lines = self.env['account.move.line'].sudo().search(domain)
        for move_line in move_lines:
            distribution = move_line.analytic_distribution or {}
            if not distribution:
                continue
            for account_id, ratio in self._get_distribution_allocations(distribution).items():
                amounts[account_id] += move_line.balance * ratio
        return amounts

    @api.model
    def _get_analytic_account_ids(self, distribution):
        account_ids = set()
        for key in distribution or {}:
            for account_id in str(key).split(','):
                if account_id:
                    account_ids.add(int(account_id))
        return account_ids

    @api.model
    def _get_distribution_allocations(self, distribution):
        """Return the amount ratio that Odoo assigns to each analytic account."""
        return allocate_analytic_distribution(self.env, distribution)

    @api.model
    def _refresh_totals_for_analytics(self, analytic_account_ids, company_ids=None):
        """Refresh stored budget totals after purchases/accounting change.

        The committed/actual amounts are read from purchase orders and vendor
        bills, which live in other models. Their changes cannot trigger the
        Odoo dependency graph, so the affected budget totals are refreshed
        explicitly from the purchase/account hooks.
        """
        account_ids = set(analytic_account_ids or [])
        if not account_ids:
            return self.env['project.budget']
        domain = [('analytic_account_id', 'in', list(account_ids))]
        if company_ids:
            domain.append(('company_id', 'in', list(company_ids)))
        lines = self.sudo().search(domain)
        budgets = lines.mapped('budget_id')
        if budgets:
            budgets._refresh_totals()
        return budgets

    @api.model
    def _check_overrun_for_analytics(self, analytic_account_ids, company_ids=None):
        """Refresh and validate the budgets linked to the given accounts."""
        budgets = self._refresh_totals_for_analytics(analytic_account_ids, company_ids=company_ids)
        if budgets:
            budgets._check_overrun()

    def _check_budget_is_editable(self):
        for line in self:
            if line.budget_id.state != 'draft':
                raise UserError(
                    _('Lines can only be edited while the budget proposal is in draft. '
                      'Reset it to draft first.')
                )

    @api.model_create_multi
    def create(self, vals_list):
        budget_ids = {vals.get('budget_id') for vals in vals_list if vals.get('budget_id')}
        budgets = self.env['project.budget'].browse(list(budget_ids))
        if any(budget.state != 'draft' for budget in budgets):
            raise UserError(_('You can only add lines to a draft budget proposal.'))
        return super().create(vals_list)

    def write(self, vals):
        self._check_budget_is_editable()
        if vals.get('budget_id'):
            target = self.env['project.budget'].browse(vals['budget_id'])
            if target.state != 'draft':
                raise UserError(_('You can only move lines to a draft budget proposal.'))
        return super().write(vals)

    def unlink(self):
        self._check_budget_is_editable()
        return super().unlink()
