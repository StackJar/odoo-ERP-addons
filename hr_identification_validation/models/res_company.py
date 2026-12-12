from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    hr_identification_skip_country_ids = fields.Many2many(
        "res.country",
        "res_company_hr_identification_skip_country_rel",
        "company_id",
        "country_id",
        string="Nationalities Without ID Checks",
        help="Identification No and SSN No are not checked for employees "
        "with one of these nationalities.",
    )
