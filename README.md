# Budget Governance by Project

[![CI](https://github.com/MelissaBeritan/project_budget_governance/actions/workflows/ci.yml/badge.svg)](https://github.com/MelissaBeritan/project_budget_governance/actions/workflows/ci.yml)
[![Odoo](https://img.shields.io/badge/Odoo-18.0-875A7B)](https://www.odoo.com/)
[![License: AGPL-3](https://img.shields.io/badge/License-AGPL--3-blue.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-38%20passing-brightgreen)](project_budget_governance/tests/test_budget.py)

<img src="project_budget_governance/static/description/icon.png" alt="Budget Governance icon" width="96" align="right"/>

Odoo 18 module to **govern each project's budget**: plan how much can be spent, track
committed and actual spending, approve scope changes, and block operations when the
budget reaches its limit.

It is not a budget CRUD: it connects purchases, vendor invoicing, analytic accounting,
multi-company security, alerts and reporting into a single flow.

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

- **Budget proposals and budgets by project and period** (`project.budget`) with
  states `draft → submitted → approved → rejected → canceled`. The menu separates
  **Budget Proposals** (`draft`, `submitted`, `rejected`) from **Budgets**
  (`approved`, `canceled`). Submitted proposals are read-only until **Reset to Draft**.
- **Rejection with a mandatory reason**: a wizard stores the reason in
  `rejection_reason`, posts it in the chatter and clears it on reset. Rejected records
  stay rejected and show a red badge.
- **Per-proposal approvers**: only the users assigned to a proposal can approve or
  reject it (system administrators remain a safety valve). Nobody can approve their own
  proposal. Administrators assign approvers; new proposals inherit the company default
  approvers configured in Settings.
- **Editable proposal amount**: enter the total planned amount on an empty proposal and
  the module creates a **General** line. Once lines exist, the total is edited through
  them.
- **Lines by analytic account** (`project.budget.line`) with planned, committed, actual
  and available amounts.
- **Stored totals** (`store=True`) for sorting and grouping, refreshed by purchase and
  accounting hooks, plus a daily cron as a safety net.
- **Committed** from confirmed purchase orders (`purchase`/`done`), converted to the
  company currency and net of the invoiced part.
- **Actual** from posted vendor bills and refunds, using the signed `balance`.
- **Configurable overrun blocking** when confirming orders, posting bills or editing
  confirmed/posted lines. Refunds are never blocked.
- **Change orders** with approval, rejection (with reason), reset and locked approved
  lines. Change orders inherit the budget approvers.
- **Rejected budgets and change orders** stay in `rejected` (red badge); only the
  submitter or a manager can reset them to draft.
- **Multi-company security**: users see budgets from their company where they are
  participants; managers see the whole company.
- **OWL cockpit** with KPIs, budget list and consumption bars.
- **PDF report** with a KPI strip, consumption bar, lines with totals, deviation
  analysis, change orders, control policy and signatures.
- **Automatic activities** when the alert or block threshold is reached.
- **Demo data**, **Spanish translation** and **38 automated tests**.
- **Migrations** for existing databases (`18.0.1.1.0`, `18.0.1.2.0`, `18.0.1.3.0`,
  `18.0.1.4.0`).

## Architecture

```mermaid
flowchart LR
    PO[Purchase orders] -->|confirm / edit / delete| Hooks[Extended models]
    AM[Vendor bills and refunds] -->|post / cancel / edit| Hooks
    Hooks -->|recompute affected accounts only| Budget[project.budget]
    Budget --> Cockpit[OWL cockpit]
    Budget --> Report[PDF report]
    Cron[Daily cron] -->|safety net| Budget
    Cron --> Activities[Activities]
    Settings[Per-company settings] --> Budget
```

The hooks live in `purchase.order`, `purchase.order.line`, `account.move` and
`account.move.line`. They invalidate the affected lines, recompute the stored totals and,
when applicable, validate the block threshold.

## Data model

```mermaid
erDiagram
    PROJECT ||--o{ PROJECT_BUDGET : has
    PROJECT_BUDGET ||--o{ PROJECT_BUDGET_LINE : contains
    PROJECT_BUDGET ||--o{ PROJECT_BUDGET_CHANGE_ORDER : requests
    ACCOUNT_ANALYTIC_ACCOUNT ||--o{ PROJECT_BUDGET_LINE : classifies
    RES_COMPANY ||--o{ PROJECT_BUDGET : owns

    PROJECT_BUDGET {
        char name
        date date_from
        date date_to
        selection state
        monetary total_planned
        monetary total_committed
        monetary total_actual
        monetary total_available
        float consumed_pct
    }
    PROJECT_BUDGET_LINE {
        char name
        monetary planned_amount
        monetary committed_amount
        monetary actual_amount
        monetary available_amount
    }
    PROJECT_BUDGET_CHANGE_ORDER {
        text description
        monetary amount
        selection state
    }
```

## Security

| Role | Scope | Can |
|---|---|---|
| **Budget User** | Own company **and** budgets where the user is a participant | Create/edit budgets and change orders; cannot delete |
| **Budget Manager** | Whole company | All of the above plus approve, reject, cancel and delete |
| **Settings** | System administrator | Configure thresholds and blocking per company |

The company and participant rule lives in a **single** rule with `AND`. In Odoo 18 group
rules are combined with `OR`; splitting them would widen access instead of restricting
it.

A rejected budget or change order keeps its `rejected` state. Only the user who submitted
it or a manager can reset it to draft; everyone else can read the rejection but cannot
reopen it.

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

## Quick installation with Docker

```bash
git clone https://github.com/MelissaBeritan/project_budget_governance.git
cd project_budget_governance
cp .env.example .env   # optional: change credentials and port
docker compose up -d
```

Open <http://localhost:8069> (or the `ODOO_PORT` value in `.env`) and create a database,
or use the `odoo` database that the service installs with the module and demo data. To
follow the logs:

```bash
docker compose logs -f odoo
```

## Installation from source

```bash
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

## Tests and CI

```bash
# Local
odoo-bin -d <database> \
  --addons-path=<odoo_addons>,/path/to/project_budget_governance \
  -u project_budget_governance --test-enable \
  --test-tags /project_budget_governance --stop-after-init

# Docker, clean database (Odoo 18 loads demo data by default)
make docker-test
```

The 38 tests cover:

- totals, approved change orders and locked lines;
- committed amounts, bills and refunds;
- exact limits (99.99 %, 100 %, overrun) on orders and bills;
- editing confirmed/posted lines;
- period filtering;
- analytic distribution with accounts from the same plan and from different plans;
- participant, manager and multi-company rules;
- rejected budgets and change orders, including the mandatory reason and who may
  reset them to draft;
- assigned approvers, self-approval prevention, default approvers and admin-only
  assignment;
- the editable proposal amount, submitted read-only rules and line guards;
- the configuration menu, the activity cron and report rendering.

The GitHub Actions workflow (`/.github/workflows/ci.yml`) runs on the `18.0` branch,
validates lint and translations, performs a **clean install without demo data** and runs
the tests. It then validates a second install with demo data to check
`demo/budget_demo.xml`.

## Design decisions

- **Stored totals + explicit hooks**, because Odoo cannot infer dependencies from
  `purchase.order.line` or `account.move.line` to the budget. Details are in
  [`docs/decisions.md`](docs/decisions.md).
- **Committed and actual are disjoint**: invoiced amounts leave committed and enter
  actual, with no double counting.
- **Signed refunds**: they subtract from actual.
- **Blocking at the threshold**, not only when exceeding it.
- **A single security rule** for company + participant.
- **Analytic semantics replicated from Odoo** and isolated in `tools/analytic.py` so it
  is testable and easy to adjust if Odoo changes.

## Structure

```text
project_budget_governance/
├── models/              # Budget, lines, change orders and hooks
├── security/            # Groups, ACLs and record rules
├── views/               # Forms, lists, cockpit and settings
├── report/              # PDF report and paperformat
├── static/src/          # OWL component, template and styles
├── data/                # Sequences and cron
├── demo/                # Demo data
├── migrations/          # Versioned migrations
├── i18n/es.po           # Spanish translation
└── tests/test_budget.py # 38 tests
```

## Known limits

- Covers purchases and vendor bills; it does not include expenses, timesheets or
  inventory commitments.
- Overrun blocking applies to everyone, including managers. To continue operating, an
  approved change order must increase the budget.
- Canceling a budget with approved change orders is blocked on purpose.
- The report shows a deviation table and bar, not a cumulative historical chart.

## License

AGPL-3. See [`LICENSE`](LICENSE).
