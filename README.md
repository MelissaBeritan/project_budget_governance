# Budget Governance by Project

[![Odoo](https://img.shields.io/badge/Odoo-18.0-875A7B)](https://www.odoo.com/)
[![License: AGPL-3](https://img.shields.io/badge/License-AGPL--3-blue.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-27%20passing-brightgreen)](project_budget_governance/tests/test_budget.py)

<img src="project_budget_governance/static/description/icon.png" alt="Budget Governance icon" width="96" align="right"/>

Odoo 18 module to **govern each project's budget**: plan how much can be spent, track
committed and actual spending, approve scope changes, and block operations when the
budget reaches its limit.

It is not a budget CRUD: it connects purchases, vendor invoicing, analytic accounting,
multi-company security, alerts and reporting into a single flow.

> **Branch `18.0`:** contains only the module and its minimal documentation. The full
> portfolio documentation, CI, Docker setup and architecture notes live on the
> [`main`](https://github.com/MelissaBeritan/project_budget_governance/tree/main) branch.

## What it solves

| Problem | Solution |
|---|---|
| The budget lives in a spreadsheet and nobody controls it | Budget per project and period, with lines by analytic account |
| Committed spending is unknown before invoicing | Committed = confirmed purchase orders pending invoicing |
| Actual spending is double-counted or wrong with refunds | Actual = posted vendor bills and refunds, with sign |
| Anyone can spend without a limit | Configurable blocking when the consumption threshold is reached |
| Scope changes are approved by email | Change orders with an approval workflow and traceability |
| Users see budgets from other companies | Company **and** participant rule in a single record rule |
| No global visibility | OWL cockpit, activities and a PDF report with deviations |

## Features

- **Budgets by project and period** (`project.budget`) with states
  `draft → submitted → approved → rejected → canceled`. A rejected budget keeps its
  state; the user who submitted it (or a manager) can reset it to draft.
- **Lines by analytic account** (`project.budget.line`) with planned, committed, actual
  and available amounts.
- **Stored totals** (`store=True`) for sorting and grouping, refreshed by purchase and
  accounting hooks, plus a daily cron as a safety net.
- **Committed** from confirmed purchase orders (`purchase`/`done`), converted to the
  company currency and net of the invoiced part.
- **Actual** from posted vendor bills and refunds, using the signed `balance`.
- **Configurable overrun blocking** when confirming orders, posting bills or editing
  confirmed/posted lines. Refunds are never blocked.
- **Change orders** with approval, rejection, reset and locked approved lines.
- **Rejected budgets and change orders** stay in `rejected` (red badge); only the
  submitter or a manager can reset them to draft.
- **Multi-company security**: users see budgets from their company where they are
  participants; managers see the whole company.
- **OWL cockpit** with KPIs, budget list and consumption bars.
- **PDF report** with a KPI strip, consumption bar, lines with totals, deviation
  analysis, change orders, control policy and signatures.
- **Automatic activities** when the alert or block threshold is reached.
- **Demo data**, **Spanish translation** and **27 automated tests**.
- **Migrations** for existing databases (`18.0.1.1.0`, `18.0.1.2.0`, `18.0.1.3.0`,
  `18.0.1.4.0`).

## Requirements

- Odoo 18.0.
- Standard modules: `project`, `purchase`, `account`, `analytic`, `mail` and `web`.
- No external Python dependencies.

## Installation

```bash
git clone --branch 18.0 https://github.com/MelissaBeritan/project_budget_governance.git
odoo-bin -d <database> \
  --addons-path=<odoo_addons>,/path/to/project_budget_governance \
  -i project_budget_governance --stop-after-init
```

Odoo 18 loads demo data by default when installing; use `--without-demo=all` if you do
not want it.

To upgrade an already installed module:

```bash
odoo-bin -d <database> \
  --addons-path=<odoo_addons>,/path/to/project_budget_governance \
  -u project_budget_governance --stop-after-init
```

## Configuration

**Budget Governance → Configuration → Settings** (or **Settings → Budgets →
Consumption control**), per company:

| Setting | Field | Default |
|---|---|---|
| Alert threshold | `budget_alert_threshold` | 80 % |
| Block threshold | `budget_block_threshold` | 100 % |
| Block overrun | `budget_block_overrun` | Yes |

The limit is evaluated **after** applying the change. If consumption lands exactly on
the threshold (100 % by default), the operation is blocked: there must always be
remaining budget. Vendor refunds are always allowed because they reduce actual spending.

To enter the **analytic distribution** on purchase order lines, users need the standard
**Analytic Accounting** group (`analytic.group_analytic_accounting`). Odoo 18 provides
the field; this module reads it to update the budget.

## Usage

1. Go to **Budget Governance → Project Budget** and create a budget.
2. Add lines with a planned amount and an analytic account.
3. Submit it for approval; a **Budget Manager** approves or rejects it.
4. With an approved budget, change orders can be created.
5. Use **Budget Governance → Cockpit** for KPIs and consumption.
6. Committed and actual amounts are refreshed when orders are confirmed, bills are
   posted, their state changes, or their lines are edited.
7. If consumption reaches the block threshold, Odoo prevents further operations until
   an approved change order increases the budget.

## Security

| Role | Scope | Can |
|---|---|---|
| **Budget User** | Own company **and** budgets where the user is a participant | Create/edit budgets and change orders; cannot delete |
| **Budget Manager** | Whole company | All of the above plus approve, reject, cancel and delete |
| **Settings** | System administrator | Configure thresholds and blocking per company |

The company and participant conditions live in a **single** rule with `AND`. In Odoo 18
group rules are combined with `OR`; splitting them would widen access instead of
restricting it.

A rejected budget or change order keeps its `rejected` state. Only the user who submitted
it or a manager can reset it to draft; everyone else can read the rejection but cannot
reopen it.

## Tests

```bash
odoo-bin -d <database> \
  --addons-path=<odoo_addons>,/path/to/project_budget_governance \
  -u project_budget_governance --test-enable \
  --test-tags /project_budget_governance --stop-after-init
```

The 27 tests cover totals, change orders, locked lines, committed amounts, bills and
refunds, exact limits (99.99 %, 100 %, overrun), editing confirmed/posted lines, period
filtering, analytic distribution with accounts from the same plan and from different
plans, participant/manager/multi-company rules, rejected budgets and change orders,
the configuration menu, the activity cron and report rendering.

## Full documentation

The [`main`](https://github.com/MelissaBeritan/project_budget_governance/tree/main)
branch keeps the complete portfolio:

- [Architecture](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/architecture.md)
- [Design decisions](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/decisions.md)
- [Security](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/security.md)
- [CI](https://github.com/MelissaBeritan/project_budget_governance/blob/main/.github/workflows/ci.yml)
- [Docker Compose](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docker-compose.yml)
- [Makefile](https://github.com/MelissaBeritan/project_budget_governance/blob/main/Makefile)

## License

AGPL-3. See [`LICENSE`](LICENSE).
