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
        this.companyService = useService("company");
        this.state = useState({
            loading: true,
            budgets: [],
            counts: {
                total: 0,
                approved: 0,
                atRisk: 0,
                overBudget: 0,
            },
            thresholds: {
                alert: 80,
                block: 100,
            },
        });
        onWillStart(() => this.loadData());
    }

    async loadData() {
        this.state.loading = true;
        const company = this.companyService.currentCompany;
        const [settings] = await this.orm.read(
            "res.company",
            [company.id],
            ["budget_alert_threshold", "budget_block_threshold"]
        );
        const alertThreshold = settings.budget_alert_threshold;
        const blockThreshold = settings.budget_block_threshold;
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
                ["consumed_pct", ">=", alertThreshold],
                ["consumed_pct", "<", blockThreshold],
            ]),
            this.orm.searchCount("project.budget", [["consumed_pct", ">=", blockThreshold]]),
        ]);
        this.state.budgets = budgets;
        this.state.counts = { total, approved, atRisk, overBudget };
        this.state.thresholds = { alert: alertThreshold, block: blockThreshold };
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
            rejected: "text-bg-danger",
            canceled: "text-bg-dark",
        }[state] || "text-bg-secondary";
    }

    progressWidth(budget) {
        return Math.min(budget.consumed_pct || 0, 100);
    }

    progressClass(budget) {
        const { alert, block } = this.state.thresholds;
        if (budget.consumed_pct >= block) {
            return "bg-danger";
        }
        if (budget.consumed_pct >= alert) {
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
