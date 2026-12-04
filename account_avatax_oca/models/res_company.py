import logging

from odoo import _, fields, models
from odoo.exceptions import RedirectWarning

_LOGGER = logging.getLogger(__name__)


class Company(models.Model):
    _inherit = "res.company"

    def get_avatax_config_company(self):
        """Returns the AvaTax configuration for the Company"""
        if self:
            self.ensure_one()
            AvataxConfig = self.env["avalara.salestax"]
            res = AvataxConfig.search(
                [("company_id", "=", self.id), ("disable_tax_calculation", "=", False)]
            )
            if len(res) > 1:
                _LOGGER.warning(
                    self.env._("Company %s has too many Avatax configurations!"),
                    self.display_name,
                )
            if len(res) < 1:
                _LOGGER.warning(
                    self.env._("Company %s has no Avatax configuration."),
                    self.display_name,
                )
            return res and res[0]

    def _validate_locks(self, values):
        res = super()._validate_locks(values)
        fiscalyear_lock_date = fields.Date.to_date(values.get("fiscalyear_lock_date"))
        hard_lock_date = fields.Date.to_date(values.get("hard_lock_date"))
        sale_lock_date = fields.Date.to_date(values.get("sale_lock_date"))
        for company in self:
            avatax_config = company.get_avatax_config_company()
            if not avatax_config or avatax_config.commit_to_avatax == "invoice_posting":
                continue
            lock_date = hard_lock_date or fiscalyear_lock_date
            if avatax_config.commit_to_avatax == "prior_managment_close":
                lock_date = lock_date or sale_lock_date
            if not lock_date:
                continue
            uncommitted_entries = self.env["account.move"].search(
                [
                    ("company_id", "=", company.id),
                    ("move_type", "in", ("out_invoice", "out_refund")),
                    ("state", "=", "posted"),
                    ("is_avatax", "=", True),
                    ("committed_to_avatax", "=", False),
                    ("date", "<=", lock_date),
                ]
            )
            if uncommitted_entries:
                error_msg = _(
                    "There are still uncommitted Avatax entries in the period you "
                    "want to lock. You should commit to Avatax before closing the "
                    "fiscal period."
                )
                action_error = {
                    "view_mode": "list",
                    "name": _("Uncommitted AvaTax Entries"),
                    "res_model": "account.move",
                    "type": "ir.actions.act_window",
                    "domain": [("id", "in", uncommitted_entries.ids)],
                    "search_view_id": [
                        self.env.ref("account.view_account_move_filter").id,
                        "search",
                    ],
                    "views": [
                        [self.env.ref("account.view_move_tree").id, "list"],
                        [self.env.ref("account.view_move_form").id, "form"],
                    ],
                }
                raise RedirectWarning(
                    error_msg, action_error, _("Show uncommitted entries")
                )
        return res
