/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatCurrency } from "@web/core/currency";

export class BudgetCockpit extends Component {
    static template = "project_budget_governance.BudgetCockpit";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            loading: true,
            budgets: [],
            counts: {
                total: 0,
                approved: 0,
                atRisk: 0,
                overBudget: 0,
            },
        });
        onWillStart(() => this.loadData());
    }

    async loadData() {
        this.state.loading = true;
        const [budgets, total, approved, atRisk, overBudget] = await Promise.all([
            this.orm.searchRead(
                "project.budget",
                [],
                [
                    "name",
                    "project_id",
                    "state",
                    "total_planned",
                    "total_committed",
                    "total_actual",
                    "total_available",
                    "consumed_pct",
                    "currency_id",
                ],
                { limit: 20, order: "consumed_pct desc" }
            ),
            this.orm.searchCount("project.budget", []),
            this.orm.searchCount("project.budget", [["state", "=", "approved"]]),
            this.orm.searchCount("project.budget", [
                ["consumed_pct", ">=", 80],
                ["consumed_pct", "<", 100],
            ]),
            this.orm.searchCount("project.budget", [["consumed_pct", ">=", 100]]),
        ]);
        this.state.budgets = budgets;
        this.state.counts = { total, approved, atRisk, overBudget };
        this.state.loading = false;
    }

    formatAmount(value, budget) {
        const currencyId = Array.isArray(budget.currency_id)
            ? budget.currency_id[0]
            : budget.currency_id;
        return formatCurrency(value || 0, currencyId);
    }

    stateClass(state) {
        return {
            draft: "text-bg-secondary",
            submitted: "text-bg-info",
            approved: "text-bg-success",
            canceled: "text-bg-dark",
        }[state] || "text-bg-secondary";
    }

    progressWidth(budget) {
        return Math.min(budget.consumed_pct || 0, 100);
    }

    progressClass(budget) {
        if (budget.consumed_pct >= 100) {
            return "bg-danger";
        }
        if (budget.consumed_pct >= 80) {
            return "bg-warning";
        }
        return "bg-success";
    }

    roundedPct(budget) {
        return Math.round(budget.consumed_pct || 0);
    }

    openBudgets() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Project Budgets",
            res_model: "project.budget",
            views: [
                [false, "list"],
                [false, "form"],
            ],
            domain: [],
            target: "current",
        });
    }

    openBudget(budget) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: budget.name,
            res_model: "project.budget",
            res_id: budget.id,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("budget_cockpit", BudgetCockpit);
