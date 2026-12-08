# Copyright 2026 Open Source Integrators
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from types import SimpleNamespace
from unittest.mock import patch

from odoo.exceptions import RedirectWarning
from odoo.tests import common
from odoo.tests.common import tagged

from ..models import avatax_rest_api
from ..models.avatax_rest_api import AvaTaxRESTService


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


class FakeAddress:
    def __init__(self, street, city, state, zip_code):
        self.street = street
        self.city = city
        self.state = state
        self.zip = zip_code
        self.zip_code = zip_code
        self.state_id = SimpleNamespace(code=state)
        self.country_id = SimpleNamespace(code="US")

    def get_avatax_address(self):
        return {
            "line1": self.street,
            "city": self.city,
            "region": self.state,
            "postalCode": self.zip_code,
            "country": "US",
        }


class FakeLineRef:
    def __init__(self, line_id):
        self.id = line_id


class FakeAvataxClientCapture:
    def __init__(self, app_name, app_version, machine_name, environment):
        self.app_name = app_name
        self.app_version = app_version
        self.machine_name = machine_name
        self.environment = environment
        self.client_id = ""
        self.client_header = {}
        self.credentials = None
        self.last_payload = None

    def add_credentials(self, username, password):
        self.credentials = (username, password)

    def create_or_adjust_transaction(self, payload):
        self.last_payload = payload
        return FakeResponse(
            {
                "lines": [
                    {
                        "details": [
                            {
                                "rate": 0.0825,
                                "tax": 1.65,
                            }
                        ]
                    }
                ]
            }
        )


@tagged("-at_install", "post_install")
class TestCertificationReadiness(common.TransactionCase):
    def _build_service(self):
        with patch.object(avatax_rest_api, "AvataxClient", FakeAvataxClientCapture):
            return AvaTaxRESTService(
                username="account",
                password="license",
                url="https://sandbox-rest.avatax.com/api/v2",
            )

    def test_certified_header_value_is_forced(self):
        service = self._build_service()
        self.assertEqual(
            service.client.client_id,
            AvaTaxRESTService.AVALARA_CLIENT_HEADER,
        )
        self.assertEqual(
            service.client.client_header.get("X-Avalara-Client"),
            AvaTaxRESTService.AVALARA_CLIENT_HEADER,
        )

    def test_payload_supports_multiline_shipping_and_location(self):
        service = self._build_service()
        origin = FakeAddress("100 Origin St", "Austin", "TX", "73301")
        destination = FakeAddress("200 Ship St", "Phoenix", "AZ", "85001")
        lines = [
            {
                "id": FakeLineRef(1),
                "description": "Primary Product",
                "itemcode": "ITEM-001",
                "qty": 2,
                "amount": 25.0,
                "tax_code": "PC030000",
            },
            {
                "id": FakeLineRef(2),
                "description": "Shipping",
                "itemcode": "SHIP-001",
                "qty": 1,
                "amount": 10.0,
                "tax_code": "FR000000",
            },
        ]

        service.get_tax(
            company_code="COMPANY-A",
            doc_date="2026-03-06",
            doc_type="SalesInvoice",
            partner_code="CUSTOMER-123",
            doc_code="INV-0001",
            origin=origin,
            destination=destination,
            received_lines=lines,
            reference_code="SO-0001",
            location_code="WH-A",
            currency_code="USD",
            vat="US123456",
        )

        payload = service.client.last_payload["createTransactionModel"]
        self.assertEqual(payload["code"], "INV-0001")
        self.assertEqual(payload["customerCode"], "CUSTOMER-123")
        self.assertEqual(payload["reportingLocationCode"], "WH-A")
        self.assertEqual(len(payload["lines"]), 2)
        self.assertEqual(payload["lines"][1]["taxCode"], "FR000000")
        self.assertEqual(payload["lines"][1]["amount"], 10.0)

    def test_payload_supports_exemption_usage_and_return_override(self):
        service = self._build_service()
        origin = FakeAddress("100 Origin St", "Austin", "TX", "73301")
        destination = FakeAddress("200 Ship St", "Phoenix", "AZ", "85001")
        lines = [
            {
                "id": FakeLineRef(1),
                "description": "Return Item",
                "itemcode": "ITEM-RETURN-1",
                "qty": 1,
                "amount": -15.0,
                "tax_code": "PC030000",
            }
        ]

        service.get_tax(
            company_code="COMPANY-A",
            doc_date="2026-03-06",
            doc_type="ReturnInvoice",
            partner_code="CUSTOMER-123",
            doc_code="RINV-0001",
            origin=origin,
            destination=destination,
            received_lines=lines,
            exemption_no="EXEMPT-100",
            customer_usage_type="A",
            is_override=True,
            invoice_date="2026-03-06",
        )

        payload = service.client.last_payload["createTransactionModel"]
        self.assertEqual(payload["entityUseCode"], "A")
        self.assertEqual(payload["exemptionNo"], "EXEMPT-100")
        self.assertEqual(payload["lines"][0]["amount"], -15.0)
        self.assertEqual(payload["taxOverride"]["type"], "TaxDate")

    def test_partner_get_avatax_address_lat_long_and_street(self):
        us = self.env.ref("base.us")
        ca = self.env.ref("base.state_us_5")
        partner_coords = self.env["res.partner"].create({
            "name": "Geo Coords Only",
            "partner_latitude": 34.0522,
            "partner_longitude": -118.2437,
        })
        self.assertEqual(
            partner_coords.get_avatax_address(),
            {"latitude": 34.0522, "longitude": -118.2437},
        )
        partner_addr = self.env["res.partner"].create({
            "name": "Street Address Partner",
            "street": "350 Mission St",
            "city": "San Francisco",
            "state_id": ca.id,
            "country_id": us.id,
            "zip": "94105",
        })
        self.assertEqual(
            partner_addr.get_avatax_address(),
            {
                "city": "San Francisco",
                "country": "US",
                "line1": "350 Mission St",
                "postalCode": "94105",
                "region": "CA",
            },
        )

    def test_deferred_commit_and_closing_lock_guard(self):
        company = self.env["res.company"].create({"name": "Deferred Commit Co"})
        ava_cfg = self.env["avalara.salestax"].create({
            "company_id": company.id,
            "account_number": "12345",
            "license_key": "KEY-12345",
            "company_code": "DEF-CO",
            "commit_to_avatax": "prior_account_close",
        })
        fp = self.env["account.fiscal.position"].create({
            "name": "AvaTax Deferred",
            "company_id": company.id,
            "is_avatax": True,
        })
        us = self.env.ref("base.us")
        ca = self.env.ref("base.state_us_5")
        company.partner_id.write({
            "street": "350 Mission St",
            "city": "San Francisco",
            "state_id": ca.id,
            "country_id": us.id,
            "zip": "94105",
        })
        partner = self.env["res.partner"].with_company(company).create({
            "name": "Deferred Customer",
            "company_id": company.id,
            "street": "100 Main St",
            "city": "Redlands",
            "state_id": ca.id,
            "country_id": us.id,
            "zip": "92373",
            "customer_code": "CUST-DEF-1",
            "property_account_position_id": fp.id,
        })
        tax_group = self.env["account.tax.group"].create({
            "name": "AvaTax Def",
            "company_id": company.id,
        })
        self.env["account.tax"].with_company(company).create({
            "name": "AVATAX",
            "amount_type": "percent",
            "amount": 0.0,
            "type_tax_use": "sale",
            "is_avatax": True,
            "company_id": company.id,
            "tax_group_id": tax_group.id,
            "country_id": us.id,
        })
        journal = self.env["account.journal"].create({
            "name": "Sales Def",
            "code": "SDEF",
            "type": "sale",
            "company_id": company.id,
        })
        income_acc = self.env["account.account"].create({
            "name": "Sales Income",
            "code": "4000DF",
            "account_type": "income",
            "company_ids": [(4, company.id)],
        })
        receivable_acc = self.env["account.account"].create({
            "name": "AR Def",
            "code": "1200DF",
            "account_type": "asset_receivable",
            "reconcile": True,
            "company_ids": [(4, company.id)],
        })
        partner.with_company(company).property_account_receivable_id = receivable_acc.id
        move = self.env["account.move"].with_company(company).create({
            "move_type": "out_invoice",
            "company_id": company.id,
            "partner_id": partner.id,
            "journal_id": journal.id,
            "fiscal_position_id": fp.id,
            "invoice_date": "2026-03-06",
            "date": "2026-03-06",
            "invoice_line_ids": [(0, 0, {
                "name": "Service",
                "account_id": income_acc.id,
                "price_unit": 100.0,
                "quantity": 1.0,
            })],
        })
        line_id = move.invoice_line_ids[0].id
        fake_tax_resp = {
            "totalTax": 0.0,
            "lines": [{
                "lineNumber": str(line_id),
                "taxableAmount": 100.0,
                "tax": 0.0,
                "taxCalculated": 0.0,
                "details": [],
            }],
        }
        with patch.object(
            type(ava_cfg), "create_transaction", return_value=fake_tax_resp
        ):
            move.action_post()
            self.assertEqual(move.state, "posted")
            self.assertFalse(move.committed_to_avatax)

            with self.assertRaises(RedirectWarning):
                company._validate_locks({"fiscalyear_lock_date": "2026-03-31"})

            move.avatax_compute_taxes(commit=True)
            self.assertTrue(move.committed_to_avatax)
            company._validate_locks({"fiscalyear_lock_date": "2026-03-31"})

            move.location_code = "WH-REV-1"
            credit_note = move._reverse_moves(
                [{"invoice_date": "2026-03-10", "date": "2026-03-10"}], cancel=False
            )
            self.assertEqual(credit_note.move_type, "out_refund")
            self.assertEqual(credit_note.invoice_doc_no, move.name)
            self.assertEqual(credit_note.location_code, "WH-REV-1")
            self.assertEqual(credit_note.get_origin_tax_date(), move.invoice_date)
