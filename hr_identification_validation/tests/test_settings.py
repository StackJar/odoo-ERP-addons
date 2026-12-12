from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestIdentificationSettings(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hr_manager = new_test_user(
            cls.env,
            login="id_hr_manager",
            groups="base.group_user,base.group_system,hr.group_hr_manager",
        )

    def test_supported_and_skipped_countries(self):
        za = self.env.ref("base.za")
        settings = Form(self.env["res.config.settings"].with_user(self.hr_manager))
        self.assertIn(za, settings.hr_identification_supported_country_ids)
        self.assertNotIn(self.env.ref("base.de"), settings.hr_identification_supported_country_ids)
        settings.hr_identification_skip_country_ids.add(za)
        settings.save().execute()
        self.assertEqual(self.env.company.hr_identification_skip_country_ids, za)
