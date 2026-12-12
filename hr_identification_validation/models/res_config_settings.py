from odoo import api, fields, models

from . import id_rules


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    hr_identification_skip_country_ids = fields.Many2many(
        related="company_id.hr_identification_skip_country_ids",
        readonly=False,
    )
    hr_identification_supported_country_ids = fields.Many2many(
        "res.country",
        "res_config_settings_hr_identification_supported_country_rel",
        string="Checked Nationalities",
        compute="_compute_hr_identification_supported_country_ids",
    )

    @api.depends("company_id")
    def _compute_hr_identification_supported_country_ids(self):
        countries = self.env["res.country"].search(
            [("code", "in", sorted(id_rules.supported_country_codes()))]
        )
        for settings in self:
            settings.hr_identification_supported_country_ids = countries
