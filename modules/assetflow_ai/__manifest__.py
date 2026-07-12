{
    "name": "AssetFlow AI",
    "version": "18.0.1.0.0",
    "summary": "Enterprise Decision Intelligence Platform",

    "author": "Oman Aggarwal",

    "category": "Inventory",

    "depends": ["base"],

    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "views/asset_views.xml",
        "views/action.xml",
        "views/ai_decision_views.xml",
        "views/prediction_views.xml",
        "views/dashboard_views.xml",
        "views/menu.xml",
        "views/dashboard_menu.xml",
    ],

    "installable": True,

    "application": True,

    "license": "LGPL-3",
}
