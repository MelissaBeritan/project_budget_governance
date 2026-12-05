from datetime import date, timedelta

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestProjectBudget(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager_group = cls.env.ref('project_budget_governance.group_budget_manager')
        cls.user_group = cls.env.ref('project_budget_governance.group_budget_user')
        cls.base_user_group = cls.env.ref('base.group_user')
        if not cls.env.user.partner_id.email:
            cls.env.user.partner_id.email = 'admin@example.com'

        cls.plan = cls.env['account.analytic.plan'].search([], limit=1)
        if not cls.plan:
            cls.plan = cls.env['account.analytic.plan'].create({'name': 'Test Plan'})
        cls.analytic = cls.env['account.analytic.account'].create(
            {
                'name': 'Test Analytic Account',
                'plan_id': cls.plan.id,
            }
        )
        cls.analytic_same_plan = cls.env['account.analytic.account'].create(
            {
                'name': 'Test Analytic Account Same Plan',
                'plan_id': cls.plan.id,
            }
        )
        cls.other_plan = cls.env['account.analytic.plan'].create(
            {
                'name': 'Other Test Plan',
            }
        )
        cls.analytic_other_plan = cls.env['account.analytic.account'].create(
            {
                'name': 'Test Analytic Account Other Plan',
                'plan_id': cls.other_plan.id,
            }
        )
        cls.vendor = cls.env['res.partner'].create(
            {
                'name': 'Test Vendor',
                'supplier_rank': 1,
            }
        )
        cls.expense_account = cls.env['account.account'].search([('account_type', '=', 'expense')], limit=1)
        cls.product = cls.env['product.product'].create(
            {
                'name': 'Test Service',
                'type': 'service',
                'purchase_ok': True,
                'sale_ok': False,
                'property_account_expense_id': cls.expense_account.id or False,
            }
        )

    def _create_budget(
        self,
        date_from=None,
        date_to=None,
        analytic=None,
        planned=1000.0,
        project=None,
        approvers=None,
    ):
        today = date.today()
        budget = self.env['project.budget'].create(
            {
                'project_id': project.id if project else False,
                'date_from': date_from or (today - timedelta(days=30)),
                'date_to': date_to or (today + timedelta(days=30)),
            }
        )
        if approvers is None:
            approvers = [self.env.ref('base.user_admin')]
        budget.approver_ids = [(6, 0, [user.id for user in approvers])]
        self.env['project.budget.line'].create(
            {
                'budget_id': budget.id,
                'name': 'Test line',
                'analytic_account_id': analytic.id if analytic else False,
                'planned_amount': planned,
            }
        )
        return budget

    def _create_purchase_order(self, analytic=None, amount=100.0):
        return self.env['purchase.order'].create(
            {
                'partner_id': self.vendor.id,
                'order_line': [
                    (
                        0,
                        0,
                        {
                            'product_id': self.product.id,
                            'product_qty': 1,
                            'price_unit': amount,
                            'analytic_distribution': {str(analytic.id): 100} if analytic else False,
                        },
                    )
                ],
            }
        )

    def _create_bill(self, purchase_order=None, analytic=None, amount=100.0, move_type='in_invoice', distribution=None):
        if distribution is None:
            distribution = {str(analytic.id): 100} if analytic else False
        return self.env['account.move'].create(
            {
                'move_type': move_type,
                'partner_id': self.vendor.id,
                'invoice_date': date.today(),
                'invoice_line_ids': [
                    (
                        0,
                        0,
                        {
                            'product_id': self.product.id,
                            'quantity': 1,
                            'price_unit': amount,
                            'purchase_line_id': purchase_order.order_line.id if purchase_order else False,
                            'analytic_distribution': distribution,
                        },
                    )
                ],
            }
        )

    def _create_internal_user(self, name, login, groups, company=None):
        company = company or self.env.company
        return self.env['res.users'].create(
            {
                'name': name,
                'login': login,
                'email': f'{login}@example.com',
                'groups_id': [(6, 0, groups)],
                'company_id': company.id,
                'company_ids': [(6, 0, [company.id])],
            }
        )

    def test_budget_totals_and_change_order(self):
        budget = self._create_budget()
        self.assertEqual(budget.total_planned, 1000.0)
        self.assertEqual(budget.total_available, 1000.0)
        self.assertEqual(budget.consumed_pct, 0.0)

        budget.state = 'approved'
        change = self.env['project.budget.change.order'].create(
            {
                'budget_id': budget.id,
                'description': 'Extra scope',
                'amount': 200.0,
            }
        )
        change.action_submit()
        self.env.user.groups_id = [(4, self.manager_group.id)]
        change.action_approve()

        self.assertEqual(change.state, 'approved')
        self.assertEqual(budget.approved_change_amount, 200.0)
        self.assertEqual(budget.total_planned, 1200.0)
        self.assertEqual(budget.total_available, 1200.0)

    def test_approved_budget_blocks_line_changes(self):
        budget = self._create_budget()
        line = budget.line_ids
        budget.state = 'approved'

        with self.assertRaises(UserError):
            line.write({'planned_amount': 2000.0})
        with self.assertRaises(UserError):
            self.env['project.budget.line'].create(
                {
                    'budget_id': budget.id,
                    'name': 'Blocked line',
                    'planned_amount': 1.0,
                }
            )
        with self.assertRaises(UserError):
            line.unlink()

    def test_committed_and_actual_from_purchase_and_bill(self):
        budget = self._create_budget(analytic=self.analytic)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic)
        order.button_confirm()
        self.assertEqual(budget.total_committed, 100.0)
        self.assertEqual(budget.total_actual, 0.0)
        self.assertEqual(budget.total_available, 900.0)

        bill = self._create_bill(purchase_order=order, analytic=self.analytic)
        bill.action_post()
        self.assertEqual(budget.total_committed, 0.0)
        self.assertEqual(budget.total_actual, 100.0)
        self.assertEqual(budget.total_available, 900.0)

        refund = self._create_bill(
            purchase_order=order,
            analytic=self.analytic,
            move_type='in_refund',
        )
        refund.action_post()
        self.assertEqual(budget.total_committed, 100.0)
        self.assertEqual(budget.total_actual, 0.0)
        self.assertEqual(budget.total_available, 900.0)

    def test_purchase_order_below_budget_is_allowed(self):
        budget = self._create_budget(analytic=self.analytic, planned=100.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=99.99)
        order.button_confirm()
        self.assertEqual(order.state, 'purchase')
        self.assertEqual(budget.total_committed, 99.99)
        self.assertAlmostEqual(budget.consumed_pct, 99.99, places=2)

    def test_purchase_order_at_exact_budget_is_blocked(self):
        budget = self._create_budget(analytic=self.analytic, planned=100.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            order.button_confirm()
        self.assertEqual(order.state, 'draft')
        self.assertEqual(budget.total_committed, 0.0)
        self.assertEqual(budget.consumed_pct, 0.0)

    def test_vendor_bill_at_exact_budget_is_blocked(self):
        budget = self._create_budget(analytic=self.analytic, planned=100.0)
        budget.state = 'approved'
        bill = self._create_bill(analytic=self.analytic, amount=100.0)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            bill.action_post()
        self.assertEqual(bill.state, 'draft')
        self.assertEqual(budget.total_actual, 0.0)

    def test_purchase_order_over_budget_is_blocked(self):
        budget = self._create_budget(analytic=self.analytic, planned=50.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            order.button_confirm()
        self.assertEqual(order.state, 'draft')
        self.assertEqual(budget.total_committed, 0.0)

    def test_zero_planned_purchase_is_blocked(self):
        budget = self._create_budget(analytic=self.analytic, planned=0.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            order.button_confirm()
        self.assertEqual(order.state, 'draft')
        self.assertEqual(budget.total_committed, 0.0)

    def test_vendor_bill_over_budget_is_blocked(self):
        budget = self._create_budget(analytic=self.analytic, planned=50.0)
        budget.state = 'approved'
        bill = self._create_bill(analytic=self.analytic, amount=100.0)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            bill.action_post()
        self.assertEqual(bill.state, 'draft')
        self.assertEqual(budget.total_actual, 0.0)

    def test_refund_is_not_blocked_when_budget_is_over(self):
        budget = self._create_budget(analytic=self.analytic, planned=50.0)
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        # The budget is still draft, so confirming the order is allowed.
        order.button_confirm()
        budget.action_submit()
        self.env.user.groups_id = [(4, self.manager_group.id)]
        budget.action_approve()
        self.assertTrue(budget._is_over_budget())

        refund = self._create_bill(
            purchase_order=order,
            analytic=self.analytic,
            amount=10.0,
            move_type='in_refund',
        )
        refund.action_post()
        self.assertEqual(refund.state, 'posted')

    def test_confirmed_order_line_cannot_exceed_budget(self):
        budget = self._create_budget(analytic=self.analytic, planned=100.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=80.0)
        order.button_confirm()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            order.order_line.write({'price_unit': 100.0})
        self.assertEqual(order.order_line.price_unit, 80.0)
        self.assertEqual(budget.total_committed, 80.0)

    def test_period_filter_excludes_outside_transactions(self):
        budget = self._create_budget(
            date_from=date(2020, 1, 1),
            date_to=date(2020, 12, 31),
            analytic=self.analytic,
        )
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic)
        order.button_confirm()
        self.assertEqual(budget.total_committed, 0.0)
        self.assertEqual(budget.total_actual, 0.0)

    def test_analytic_distribution_same_plan_uses_last_account(self):
        budget = self._create_budget(analytic=self.analytic)
        self.env['project.budget.line'].create(
            {
                'budget_id': budget.id,
                'name': 'Same plan line',
                'analytic_account_id': self.analytic_same_plan.id,
                'planned_amount': 1000.0,
            }
        )
        budget.state = 'approved'
        distribution = {
            f'{self.analytic.id},{self.analytic_same_plan.id}': 100,
        }
        bill = self._create_bill(amount=100.0, distribution=distribution)
        bill.action_post()

        first_line = budget.line_ids.filtered(lambda line: line.analytic_account_id == self.analytic)
        second_line = budget.line_ids.filtered(lambda line: line.analytic_account_id == self.analytic_same_plan)
        self.assertEqual(first_line.actual_amount, 0.0)
        self.assertEqual(second_line.actual_amount, 100.0)

    def test_analytic_distribution_different_plans_receive_full_amount(self):
        budget = self._create_budget(analytic=self.analytic)
        self.env['project.budget.line'].create(
            {
                'budget_id': budget.id,
                'name': 'Other plan line',
                'analytic_account_id': self.analytic_other_plan.id,
                'planned_amount': 1000.0,
            }
        )
        budget.state = 'approved'
        distribution = {
            f'{self.analytic.id},{self.analytic_other_plan.id}': 100,
        }
        bill = self._create_bill(amount=100.0, distribution=distribution)
        bill.action_post()

        first_line = budget.line_ids.filtered(lambda line: line.analytic_account_id == self.analytic)
        other_line = budget.line_ids.filtered(lambda line: line.analytic_account_id == self.analytic_other_plan)
        self.assertEqual(first_line.actual_amount, 100.0)
        self.assertEqual(other_line.actual_amount, 100.0)

    def test_block_threshold_is_configurable(self):
        self.env.company.write(
            {
                'budget_alert_threshold': 40.0,
                'budget_block_threshold': 50.0,
            }
        )
        budget = self._create_budget(analytic=self.analytic, planned=200.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            order.button_confirm()
        self.assertEqual(order.state, 'draft')
        self.assertEqual(budget.total_committed, 0.0)

    def test_overrun_block_can_be_disabled(self):
        self.env.company.budget_block_overrun = False
        budget = self._create_budget(analytic=self.analytic, planned=100.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        order.button_confirm()
        self.assertEqual(order.state, 'purchase')
        self.assertEqual(budget.total_committed, 100.0)

    def test_cron_creates_alert_activity(self):
        project = self.env['project.project'].create(
            {
                'name': 'Budget Alert Project',
                'user_id': self.env.user.id,
            }
        )
        budget = self._create_budget(
            analytic=self.analytic,
            planned=100.0,
            project=project,
        )
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=80.0)
        order.button_confirm()

        self.env['project.budget']._activity_notification()
        activity = self.env['mail.activity'].search(
            [
                ('res_model', '=', 'project.budget'),
                ('res_id', '=', budget.id),
                ('summary', '=', 'Warning: budget at or above alert threshold'),
            ],
            limit=1,
        )
        self.assertTrue(activity)
        self.assertEqual(activity.user_id, project.user_id)

    def test_cron_creates_critical_activity(self):
        project = self.env['project.project'].create(
            {
                'name': 'Budget Critical Project',
                'user_id': self.env.user.id,
            }
        )
        budget = self._create_budget(
            analytic=self.analytic,
            planned=100.0,
            project=project,
        )
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        order.button_confirm()
        budget.action_submit()
        self.env.user.groups_id = [(4, self.manager_group.id)]
        budget.action_approve()
        self.assertTrue(budget._is_over_budget())

        self.env['project.budget']._activity_notification()
        activity = self.env['mail.activity'].search(
            [
                ('res_model', '=', 'project.budget'),
                ('res_id', '=', budget.id),
                ('summary', '=', 'Critical: budget at or above block threshold'),
            ],
            limit=1,
        )
        self.assertTrue(activity)
        self.assertEqual(activity.user_id, project.user_id)

    def test_manager_is_blocked_by_overrun(self):
        manager = self._create_internal_user(
            'Budget Purchase Manager',
            'budget_purchase_manager',
            [
                self.base_user_group.id,
                self.manager_group.id,
                self.env.ref('purchase.group_purchase_user').id,
            ],
        )
        budget = self._create_budget(analytic=self.analytic, planned=100.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=100.0)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            order.with_user(manager).button_confirm()
        self.assertEqual(order.state, 'draft')
        self.assertEqual(budget.total_committed, 0.0)

    def test_block_threshold_is_configured_per_company(self):
        other_company = self.env['res.company'].create(
            {
                'name': 'Budget Strict Company',
                'budget_alert_threshold': 5.0,
                'budget_block_threshold': 10.0,
            }
        )
        self.assertEqual(self.env.company.budget_block_threshold, 100.0)
        self.assertEqual(other_company.budget_block_threshold, 10.0)

        budget = self._create_budget(analytic=self.analytic, planned=100.0)
        budget.state = 'approved'
        order = self._create_purchase_order(analytic=self.analytic, amount=50.0)
        order.button_confirm()
        self.assertEqual(order.state, 'purchase')
        self.assertEqual(budget.total_committed, 50.0)

    def test_record_rules_require_participant(self):
        user = self._create_internal_user(
            'Budget Test User',
            'budget_test_user',
            [self.base_user_group.id, self.user_group.id],
        )
        other = self._create_internal_user(
            'Budget Other User',
            'budget_other_user',
            [self.base_user_group.id, self.user_group.id],
        )
        budget = self._create_budget()
        budget.participant_ids = [(6, 0, [user.partner_id.id])]

        self.assertEqual(
            budget.with_user(user).search([('id', '=', budget.id)]).ids,
            [budget.id],
        )
        self.assertEqual(
            budget.with_user(other).search([('id', '=', budget.id)]).ids,
            [],
        )
        with self.assertRaises(AccessError):
            budget.with_user(other).read(['name'])
        with self.assertRaises(AccessError):
            budget.with_user(other).write({'date_to': date.today()})

    def test_manager_sees_all_company_budgets(self):
        manager = self._create_internal_user(
            'Budget Manager User',
            'budget_manager_user',
            [self.base_user_group.id, self.manager_group.id],
        )
        budget = self._create_budget()
        self.assertNotIn(manager.partner_id, budget.participant_ids)
        self.assertEqual(
            budget.with_user(manager).search([('id', '=', budget.id)]).ids,
            [budget.id],
        )

    def test_other_company_user_cannot_see_budget_even_as_participant(self):
        other_company = self.env['res.company'].create(
            {
                'name': 'Budget Other Company',
            }
        )
        user = self._create_internal_user(
            'Budget Foreign User',
            'budget_foreign_user',
            [self.base_user_group.id, self.user_group.id],
            company=other_company,
        )
        budget = self._create_budget()
        budget.participant_ids = [(4, user.partner_id.id)]

        self.assertEqual(
            budget.with_user(user).search([('id', '=', budget.id)]).ids,
            [],
        )
        with self.assertRaises(AccessError):
            budget.with_user(user).read(['name'])

    def test_report_renders(self):
        budget = self._create_budget()
        budget.line_ids.name = 'Report line'
        report = self.env.ref('project_budget_governance.report_project_budget')
        html = self.env['ir.actions.report']._render_qweb_html(report.id, [budget.id])[0]
        self.assertIn(b'Report line', html)
        self.assertIn(b'Lines total', html)
        self.assertIn(b'Total planned', html)
        self.assertIn(b'Deviation analysis', html)
        self.assertIn(b'Control policy', html)

    def test_rejected_budget_stays_rejected_and_only_submitter_resets(self):
        other = self._create_internal_user(
            'Other Budget User',
            'other_budget_reset',
            [self.base_user_group.id, self.user_group.id],
        )
        budget = self._create_budget()
        budget.participant_ids = [(4, other.partner_id.id)]
        budget.action_submit()

        wizard = self.env['project.budget.reject.wizard'].create(
            {
                'res_model': 'project.budget',
                'res_id': budget.id,
                'reason': 'Scope not approved by the client',
            }
        )
        wizard.action_confirm()

        self.assertEqual(budget.state, 'rejected')
        self.assertEqual(budget.rejected_by, self.env.user)
        self.assertTrue(budget.date_rejected)
        self.assertEqual(budget.rejection_reason, 'Scope not approved by the client')
        self.assertTrue(
            budget.message_ids.filtered(
                lambda message: 'Scope not approved by the client' in (message.body or '')
            )
        )

        with self.assertRaises(UserError):
            budget.with_user(other).action_reset_draft()

        budget.action_reset_draft()
        self.assertEqual(budget.state, 'draft')
        self.assertFalse(budget.rejected_by)
        self.assertFalse(budget.date_rejected)
        self.assertFalse(budget.rejection_reason)

    def test_rejection_requires_a_reason(self):
        budget = self._create_budget()
        budget.action_submit()

        with self.assertRaises(UserError):
            budget.action_reject_with_reason('   ')
        self.assertEqual(budget.state, 'submitted')
        self.assertFalse(budget.rejection_reason)

    def test_reject_button_opens_the_wizard(self):
        budget = self._create_budget()
        budget.action_submit()

        action = budget.action_reject()
        self.assertEqual(action['res_model'], 'project.budget.reject.wizard')
        self.assertEqual(action['context']['default_res_model'], 'project.budget')
        self.assertEqual(action['context']['default_res_id'], budget.id)

    def test_rejected_change_order_stays_rejected_and_only_submitter_resets(self):
        other = self._create_internal_user(
            'Other Order User',
            'other_order_reset',
            [self.base_user_group.id, self.user_group.id],
        )
        budget = self._create_budget()
        budget.participant_ids = [(4, other.partner_id.id)]
        budget.action_submit()
        budget.action_approve()
        order = self.env['project.budget.change.order'].create(
            {
                'budget_id': budget.id,
                'description': 'Rejected order',
                'amount': 50.0,
            }
        )
        order.action_submit()

        wizard = self.env['project.budget.reject.wizard'].create(
            {
                'res_model': 'project.budget.change.order',
                'res_id': order.id,
                'reason': 'The vendor quote is too high',
            }
        )
        wizard.action_confirm()

        self.assertEqual(order.state, 'rejected')
        self.assertEqual(order.rejected_by, self.env.user)
        self.assertTrue(order.date_rejected)
        self.assertEqual(order.rejection_reason, 'The vendor quote is too high')
        self.assertTrue(
            order.message_ids.filtered(
                lambda message: 'The vendor quote is too high' in (message.body or '')
            )
        )

        with self.assertRaises(UserError):
            order.with_user(other).action_reset_draft()

        order.action_reset_draft()
        self.assertEqual(order.state, 'draft')
        self.assertFalse(order.rejected_by)
        self.assertFalse(order.date_rejected)
        self.assertFalse(order.rejection_reason)

    def test_only_assigned_approvers_can_approve_a_budget(self):
        approver = self._create_internal_user(
            'Assigned Approver',
            'assigned_approver',
            [self.base_user_group.id, self.manager_group.id],
        )
        other_manager = self._create_internal_user(
            'Other Manager',
            'other_manager',
            [self.base_user_group.id, self.manager_group.id],
        )
        budget = self._create_budget(approvers=[approver])
        budget.action_submit()

        budget.with_user(approver).invalidate_recordset(['can_approve'])
        self.assertTrue(budget.with_user(approver).can_approve)
        budget.with_user(other_manager).invalidate_recordset(['can_approve'])
        self.assertFalse(budget.with_user(other_manager).can_approve)
        with self.assertRaises(UserError):
            budget.with_user(other_manager).action_approve()

        budget.with_user(approver).action_approve()
        self.assertEqual(budget.state, 'approved')
        self.assertEqual(budget.approved_by, approver)

    def test_submitter_cannot_approve_own_proposal(self):
        submitter = self._create_internal_user(
            'Budget Submitter',
            'budget_submitter',
            [self.base_user_group.id, self.manager_group.id],
        )
        budget = self._create_budget(approvers=[submitter])
        budget.with_user(submitter).action_submit()

        budget.with_user(submitter).invalidate_recordset(['can_approve'])
        self.assertFalse(budget.with_user(submitter).can_approve)
        with self.assertRaises(UserError):
            budget.with_user(submitter).action_approve()

        # The administrator remains the safety valve.
        budget.action_approve()
        self.assertEqual(budget.state, 'approved')

    def test_change_order_uses_the_budget_approvers(self):
        approver = self._create_internal_user(
            'Order Approver',
            'order_approver',
            [self.base_user_group.id, self.manager_group.id],
        )
        other_manager = self._create_internal_user(
            'Order Other Manager',
            'order_other_manager',
            [self.base_user_group.id, self.manager_group.id],
        )
        budget = self._create_budget(approvers=[approver])
        budget.state = 'approved'
        order = self.env['project.budget.change.order'].create(
            {
                'budget_id': budget.id,
                'description': 'Approver routing',
                'amount': 100.0,
            }
        )
        order.action_submit()

        order.with_user(approver).invalidate_recordset(['can_approve'])
        self.assertTrue(order.with_user(approver).can_approve)
        order.with_user(other_manager).invalidate_recordset(['can_approve'])
        self.assertFalse(order.with_user(other_manager).can_approve)
        with self.assertRaises(UserError):
            order.with_user(other_manager).action_approve()

        order.with_user(approver).action_approve()
        self.assertEqual(order.state, 'approved')
        self.assertEqual(order.approved_by, approver)

    def test_only_admin_can_assign_approvers(self):
        manager = self._create_internal_user(
            'Approver Assigner',
            'approver_assigner',
            [self.base_user_group.id, self.manager_group.id],
        )
        budget = self._create_budget()

        with self.assertRaises(UserError):
            budget.with_user(manager).write({'approver_ids': [(6, 0, [manager.id])]})
        with self.assertRaises(UserError):
            self.env['project.budget'].with_user(manager).create(
                {
                    'date_from': date.today(),
                    'date_to': date.today() + timedelta(days=30),
                    'approver_ids': [(6, 0, [manager.id])],
                }
            )

    def test_approvers_must_be_budget_managers(self):
        plain_user = self._create_internal_user(
            'Plain Budget User',
            'plain_budget_user',
            [self.base_user_group.id, self.user_group.id],
        )
        budget = self._create_budget()

        with self.assertRaises(ValidationError):
            budget.write({'approver_ids': [(6, 0, [plain_user.id])]})

    def test_company_default_approvers_are_applied(self):
        approver = self._create_internal_user(
            'Default Approver',
            'default_approver',
            [self.base_user_group.id, self.manager_group.id],
        )
        self.env.company.budget_default_approver_ids = [(6, 0, [approver.id])]
        budget = self.env['project.budget'].create(
            {
                'date_from': date.today(),
                'date_to': date.today() + timedelta(days=30),
            }
        )
        self.assertEqual(budget.approver_ids, approver)

    def test_settings_can_assign_default_approvers(self):
        approver = self._create_internal_user(
            'Settings Approver',
            'settings_approver',
            [self.base_user_group.id, self.manager_group.id],
        )
        settings = self.env['res.config.settings'].create(
            {
                'budget_default_approver_ids': [(6, 0, [approver.id])],
            }
        )
        settings.execute()
        self.assertEqual(self.env.company.budget_default_approver_ids, approver)

    def test_total_planned_can_be_entered_on_an_empty_proposal(self):
        budget = self.env['project.budget'].create(
            {
                'date_from': date.today(),
                'date_to': date.today() + timedelta(days=30),
            }
        )
        self.assertTrue(budget.can_edit_total)
        budget.total_planned = 1500.0

        self.assertEqual(budget.total_planned, 1500.0)
        self.assertEqual(len(budget.line_ids), 1)
        self.assertEqual(budget.line_ids.name, 'General')
        self.assertEqual(budget.line_ids.planned_amount, 1500.0)
        self.assertFalse(budget.can_edit_total)

    def test_submitted_proposal_is_read_only_until_reset(self):
        submitter = self._create_internal_user(
            'Proposal Submitter',
            'proposal_submitter',
            [self.base_user_group.id, self.manager_group.id],
        )
        budget = self._create_budget(approvers=[self.env.ref('base.user_admin')])
        budget.with_user(submitter).action_submit()

        with self.assertRaises(UserError):
            budget.with_user(submitter).write(
                {'date_to': date.today() + timedelta(days=60)}
            )
        with self.assertRaises(UserError):
            budget.line_ids.with_user(submitter).write({'planned_amount': 2000.0})

        budget.with_user(submitter).action_reset_draft()
        self.assertEqual(budget.state, 'draft')
        budget.with_user(submitter).write(
            {'date_to': date.today() + timedelta(days=60)}
        )
        self.assertEqual(budget.date_to, date.today() + timedelta(days=60))

    def test_configuration_menu_opens_module_settings(self):
        action = self.env.ref('project_budget_governance.action_budget_config_settings')
        menu = self.env.ref('project_budget_governance.menu_budget_config_settings')
        parent = self.env.ref('project_budget_governance.menu_budget_configuration')

        self.assertEqual(action.res_model, 'res.config.settings')
        self.assertEqual(menu.action, action)
        self.assertEqual(menu.parent_id, parent)
        self.assertIn(self.env.ref('base.group_system'), parent.groups_id)
