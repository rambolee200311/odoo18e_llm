{
    "name": "BeeSmart Agent Prototype",
    "version": "18.0.1.0.15",
    "summary": "Odoo-native Agent prototype using OpenAI Responses API",
    "license": "LGPL-3",
    "depends": ["base", "web"],
    "external_dependencies": {"python": ["openai"]},
    "data": [
        "security/ir.model.access.csv",
        "security/wd_agent_rules.xml",
        "data/view_generator_cron.xml",
        "views/wd_agent_views.xml",
        "views/knowledge_catalog_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "wd_agent/static/src/js/wd_agent_action.js",
            "wd_agent/static/src/js/wd_agent_form_button.js",
            "wd_agent/static/src/xml/wd_agent_action.xml",
            "wd_agent/static/src/scss/wd_agent_action.scss",
        ],
    },
    "installable": True,
    "application": True,
}
