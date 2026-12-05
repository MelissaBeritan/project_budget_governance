# -*- coding: utf-8 -*-
{
    'name': 'Budget Governance by Project',
    'version': '18.0.1.7.0',
    'category': 'Project',
    'summary': 'Project budget control with change orders, approvals and overrun blocking',
    'description': """
Budget Governance by Project
============================

Control project budgets with analytic lines, purchase commitments, vendor bills,
change orders, configurable overrun blocking, a cockpit and a PDF report.
    """,
    'author': 'Melissa Ferrer',
    'website': 'https://github.com/MelissaBeritan/project_budget_governance',
    'license': 'AGPL-3',
    'price': 0.0,
    'currency': 'EUR',
    'images': [
        'static/description/icon.png',
        'static/description/screenshots/cockpit.png',
        'static/description/screenshots/budget-list.png',
        'static/description/screenshots/budgets.png',
        'static/description/screenshots/proposal.png',
        'static/description/screenshots/rejected-budget.png',
        'static/description/screenshots/rejection-wizard.png',
        'static/description/screenshots/budget-form.png',
        'static/description/screenshots/change-orders.png',
        'static/description/screenshots/settings.png',
        'static/description/screenshots/menus.png',
        'static/description/screenshots/report.png',
    ],
    'depends': [
        'base',
        'project',
        'account',
        'purchase',
        'analytic',
        'mail',
        'web',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'data/budget_data.xml',
        'views/project_views.xml',
        'views/project_budget_views.xml',
        'views/project_budget_line_view.xml',
        'views/budget_change_order_views.xml',
        'wizards/budget_reject_wizard_views.xml',
        'views/budget_cockpit.xml',
        'views/res_config_settings_views.xml',
        'views/menus.xml',
        'report/budget_report_templates.xml',
        'report/budget_report.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'project_budget_governance/static/src/js/budget_cockpit.js',
            'project_budget_governance/static/src/xml/budget_cockpit.xml',
            'project_budget_governance/static/src/css/budget_cockpit.css',
        ],
    },
    'demo': [
        'demo/budget_demo.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
