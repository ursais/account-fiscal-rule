# Avalara AvaTax Connector — Odoo 19.0 Certification Packet

**Package Family:** OCA / GML Avalara AvaTax Connector Suite (`account-fiscal-rule`) + Optional Use Tax Bridge (`gml-usetax`)  
**Target Odoo Release:** Odoo 19.0 (`Python 3.14` / `Avalara` REST v2 SDK `26.11.1`)  
**Repository & Branch:** `OCA/account-fiscal-rule` @ `19.0-mig-account_avatax_oca` (commits `4677f20d`, `dcb0fe6f`)  
**Packet Date:** 2026-12-04  

---

## 1. Connector Identification & Application Profile

| Property | Value | Source Verification |
| :--- | :--- | :--- |
| **Application Name (`appname`)** | `Odoo` | `account_avatax_oca/models/avatax_rest_api.py` (`AvaTaxRESTService.__init__`) |
| **Assigned Connector ID (`version`)** | `a0nUz00000lVIX3IAO` | `16-dr`/`17-dr`/`18-dr-avatax-cert` & `bk-avatax-certification` |
| **Enforced HTTP Header (`X-Avalara-Client`)** | `Odoo;a0nUz00000lVIX3IAO` | `AvaTaxRESTService.AVALARA_CLIENT_HEADER` + `_set_certified_client_header()` |
| **Avalara SDK Verified** | `Avalara == 26.11.1` | Preserves `client_header['X-Avalara-Client'] = "Odoo;a0nUz00000lVIX3IAO"` across `create_or_adjust_transaction`, `list_tax_codes`, `query_tax_codes`, `call`, `ping`, `resolve_address` |
| **License** | `AGPL-3` (`account_avatax_exemption_base`: `LGPL-3`, `gml_avatax_oca_usetax`: `OPL-1`) | Module `__manifest__.py` files |
| **Neutralization Support** | Yes (`account_avatax_oca/data/neutralize.sql`) | Resets `avalara_salestax.service_url` to `https://sandbox-rest.avatax.com/api/v2` on neutralized DB copies |

### Included Modules (`19.0.1.0.0`)

| Module | Version | Dependencies | Role in Certification Scope |
| :--- | :--- | :--- | :--- |
| `account_avatax_oca` | `19.0.1.0.0` | `sale_stock`, `base_geolocalize` | Core REST v2 connector: configuration (`avalara.salestax`), address validation, customer codes, exemptions, Invoice/Credit Note tax calculation, commit/unvoid/void, closing lock guard, dynamic tax-code sync |
| `account_avatax_sale_oca` | `19.0.1.0.0` | `account_avatax_oca`, `sale_stock` | Sales Order & Quotation tax calculation (estimate `SalesOrder` before invoice commit; `action_quotation_send` auto-compute) |
| `account_avatax_exemption_base` | `19.0.1.0.0` | `mail`, `account` | Base exemption certificate & business type models |
| `account_avatax_exemption` | `19.0.1.0.0` | `website`, `product`, `queue_job`, `account_avatax_oca`, `account_avatax_sale_oca`, `account_avatax_exemption_base` | Portal & backend exemption certificate management, rule export, and async `queue_job` crons |
| `account_avatax_oca_log` | `19.0.1.0.0` | `account_avatax_oca` | API call counter & `avatax.log` audit trail (`SalesOrder`, `SalesInvoice`, `cancel`, `others`) |
| `account_avatax_website_sale` | `19.0.1.0.0` | `account_avatax_sale_oca`, `website_sale` | eCommerce pre-payment Sales Order AvaTax recalculation |
| `gml_avatax_oca_usetax` *(optional)* | `19.0.1.0.0` | `gml_usetax`, `gml_avatax_usetax`, `account_avatax_oca` | Auto-installed bridge forwarding `X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`, `avalara.salestax` credentials, `product.applicable_tax_code_id`, `res.partner.customer_code`, and `avatax.log` to `PurchaseOrder` / `PurchaseInvoice` / `DocVoided` Use Tax flows |

---

## 2. Avalara Certification Capabilities & Compliance Controls

### A. Certified Client Header Propagation
- `AvaTaxRESTService.__init__` initializes `AvataxClient("Odoo", "a0nUz00000lVIX3IAO", hostname, environment)` and invokes `_set_certified_client_header()`, setting both `client.client_id` and `client.client_header["X-Avalara-Client"]` to `"Odoo;a0nUz00000lVIX3IAO"`.
- Verified in `Avalara-26.11.1` source that all SDK requests substitute `"API_VERSION"` into `client.client_id` cleanly, preserving exact `X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO` transmission on every REST call.
- When `logging=True` on `avalara.salestax`, `_log_certified_client_header()` records `AvaTax Certified Header X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO` in both `get_tax()` (`CreateOrAdjustTransaction`) and `call()` (`commit_transaction`, `void_transaction`, `unvoid_transaction`).

### B. REST v2 Endpoints Exercised

| Operation | AvaTax REST v2 Endpoint | Odoo Trigger | Notes |
| :--- | :--- | :--- | :--- |
| **Auth / Health Check** | `GET /api/v2/utilities/ping` (`client.ping()`) | **Test Connection** button / wizard | Confirms `authenticated == True` |
| **Tax Code Definitions** | `GET /api/v2/definitions/taxcodes` (`list_tax_codes`, fallback `query_tax_codes` -> `/api/v2/taxcodes`) | **Sync Tax Codes** (`avalara.salestax.action_sync_tax_codes`) | Upserts `product.tax.code` (`name`, `description`, mapped `type`: `product`, `freight`, `service`, `digital`, `other`) & timestamps `tax_code_last_sync` |
| **Address Validation** | `POST /api/v2/addresses/resolve` (`resolve_address`) | Contact **AvaTax > Validate**, save hook (`validation_on_save`), or posting guard (`force_address_validation`) | Supports US/CA country scope & `result_in_uppercase` (`"Upper"` vs `"Mixed"`) |
| **Tax Calculation (Quote / Invoice / Return)** | `POST /api/v2/transactions/createoradjust` (`create_or_adjust_transaction`) | SO **Compute Taxes**, `action_quotation_send`, Invoice Draft save / `avatax_compute_taxes`, Invoice `_post()` | Uses `SalesOrder`/`ReturnOrder` (`commit=False`) on quotes & drafts; `SalesInvoice`/`ReturnInvoice` (`commit=True`) on post/commit; retries unvoid + commit on error `300` |
| **Commit Deferred Transaction** | `POST /api/v2/companies/{companyCode}/transactions/createoradjust` (`commit=True`) / `.../commit` | **Action > Commit to Avatax** (`avatax_compute_taxes(commit=True)`) | Supported when `commit_to_avatax` is `prior_managment_close` or `prior_account_close`; updates `committed_to_avatax` |
| **Void / Cancel Transaction** | `POST /api/v2/companies/{companyCode}/transactions/{docCode}/void` (`{"code": "DocVoided"}`) | `account.move.button_draft()` on posted invoice/credit note | Clears `committed_to_avatax = False` and voids in AvaTax |

### C. Required Transaction & Compliance Behaviors

1. **Multi-Line & Split Tax Handling:** `get_tax()` sends all non-zero product/service/shipping lines with database line IDs (`line["id"].id` -> response matched on `int(x["lineNumber"])`). `_avatax_compute_tax()` syncs Odoo dynamic tax lines via `_sync_dynamic_lines` + `_check_balanced` (`ae17c618`) and resolves/creates tax rates via `AccountTax.with_company(self.company_id).get_avalara_tax()`.
2. **Shipping / Freight Lines:** Shipping items (e.g. `FR020100` / `FR000000`) transmit as standard line items with line-level `taxCode`.
3. **Origin, Destination & Lat/Long Coordinates (`3ed14a9c`):**
   - `shipFrom` comes from `warehouse_id.partner_id or company_id.partner_id`.
   - `shipTo` comes from `tax_address_id` (customer or `partner_shipping_id` when `tax_on_shipping_address=True`).
   - `ResPartner.get_avatax_address()` emits `{"latitude": ..., "longitude": ...}` when `partner_latitude` / `partner_longitude` are populated without street/city/ZIP; otherwise sends `{line1, city, region, postalCode, country}`.
4. **Location Reporting:** Maps Odoo `location_code` to AvaTax `reportingLocationCode`.
5. **Customer Code, Exemptions & Entity Use Codes:**
   - Auto-generates unique `res.partner.customer_code` when `auto_generate_customer_code=True` (blocking with `UserError` if disabled & blank).
   - Maps `exemption_code` -> `exemptionNo` and `exemption_code_id.code` -> `entityUseCode` (preventing spurious `NoExemptionNoOrCustomerUsageType` warnings), honoring per-state vs `property_exemption_country_wide` exemptions on invoice partners & delivery contacts.
6. **Credit Memos / Negative Returns (`TaxOverride`):**
   - Refund documents (`out_refund`) send `ReturnOrder` / `ReturnInvoice`, negative line `amount`, and `taxOverride`: `{"type": "TaxDate", "taxAmount": 0, "taxDate": <origin_invoice_date>, "reason": "Return Items"}` using `invoice_doc_no` origin date lookup (`get_origin_tax_date()`), propagated on Credit Note creation via Odoo 19 `AccountMove._reverse_moves()`.
7. **Deferred Commit & Fiscal Period Lock Guard (`9c52580e`, `819ce9d5`):**
   - `avalara.salestax.commit_to_avatax`: `invoice_posting` (default), `prior_managment_close`, or `prior_account_close`.
   - When deferred, `ResCompany._validate_locks(self, values)` blocks closing `sale_lock_date` / `fiscalyear_lock_date` / `hard_lock_date` via `RedirectWarning` pointing to uncommitted posted AvaTax invoices until committed.
8. **Multi-Company Isolation:** Resolves `avalara.salestax` configuration and `account.tax` records per document `company_id` (across `account.move`, `sale.order`, `res.partner`, and `res.company`), rather than relying solely on `self.env.company`.

---

## 3. UI Navigation & Configuration Walkthrough (Odoo 19)

1. **API & Credentials (`Accounting → Configuration → AvaTax → AvaTax API`):**
   - Enter `Account ID` (`account_number`), `License Key` (`license_key`), `Service URL` (`Sandbox` / `Production`), and `Company Code` (`company_code`).
   - Click **Test Connection** (`ping()`), click **Sync Tax Codes** (`action_sync_tax_codes`), and verify `Last Tax Code Sync` (`tax_code_last_sync`) populates.
   - Configure **Commit to AvaTax** (`commit_to_avatax`), **Tax Calculation** (`disable_tax_calculation`, `disable_tax_reporting`, `override_line_taxes`, `upc_enable`, `invoice_calculate_tax`, `sale_calculate_tax`), and **Address Validation** (`disable_address_validation`, `validation_on_save`, `force_address_validation`, `result_in_uppercase`, `country_ids`).
2. **Product Tax Codes (`Accounting → Configuration → AvaTax → Product Tax Codes`):**
   - Verify synced `product.tax.code` entries (`name`, `description`, `type`) and assign non-generic codes on Products (`AvaTax` tab -> `tax_code_id`) or Product Categories (`applicable_tax_code_id`).
3. **Fiscal Position & 0% AvaTax Template (`Accounting → Configuration → Accounting`):**
   - Ensure active company Fiscal Position has `Use AvaTax API` (`is_avatax=True`) and `account.tax` template has `Is AvaTax` (`is_avatax=True`, `0.0%`).
4. **Partners & Addresses (`Contacts → AvaTax` tab & Delivery Addresses):**
   - Validate Company address, Warehouse addresses, and Customer billing/delivery addresses via **Validate** (`button_avatax_validate_address`).
   - Verify **Customer Code** (`customer_code`), and configure `Is Tax Exempt` (`property_tax_exempt`), `Exemption Code` (`property_exemption_code_id`), `Exemption Number` (`property_exemption_number`), or `Exemption Applies Country Wide` (`property_exemption_country_wide`).
5. **Sales & Accounting Execution:**
   - **Quotations / Sales Orders:** Assign AvaTax Fiscal Position, click **Compute Taxes** (`avalara_compute_taxes`), or send quote (`action_quotation_send`).
   - **Invoices & Credit Notes:** Post invoice to commit (`SalesInvoice`), use **Action → Commit to Avatax** for deferred workflows (`Not Committed to Avatax` filter), **Reset to Draft** (`button_draft`) to void (`DocVoided`), and create Credit Notes linked via `Source/Ref Invoice No` (`invoice_doc_no`) to trigger `ReturnInvoice` + `TaxOverride`.
6. **Logging (`Accounting → Configuration → AvaTax → Avatax log` & Invoice `Avatax Log` tab):**
   - With `Log API Requests` enabled (and `account_avatax_oca_log` installed), inspect JSON requests/responses and certified `X-Avalara-Client` log lines.

---

## 4. Automated Test Verification Ledger (`19.0`)

Executed cleanly after all `19.0` migration and certification code edits on disposable test database `test_oca_avatax` (`--test-enable --stop-after-init`, `Avalara-26.11.1`):

- **Command:**  
  `/opt/odoo19/env/bin/python /opt/odoo19/odoo/odoo-bin -c /opt/odoo19/odoo-server.conf -d test_oca_avatax --test-enable --test-tags=/account_avatax_oca,/account_avatax_sale_oca,/account_avatax_oca_log,/account_avatax_exemption_base,/account_avatax_exemption,/account_avatax_website_sale,/gml_avatax_usetax,/gml_avatax_oca_usetax --stop-after-init`
- **Observed Results (`0 failed, 0 error(s) of 25 tests`):**
  - `account_avatax_oca`: `35` test assertions passed across:
    - `test_rest_api.py` (`test_enrich_result_lines_with_tax_rate`, `test_certified_client_header`, `test_list_tax_codes_uses_list_endpoint`, `test_list_tax_codes_falls_back_to_query_endpoint`)
    - `test_certification_readiness.py` (`test_certified_header_value_is_forced`, `test_payload_supports_multiline_shipping_and_location`, `test_payload_supports_exemption_usage_and_return_override`, `test_partner_get_avatax_address_lat_long_and_street`, `test_deferred_commit_and_closing_lock_guard`)
    - `test_tax_code_sync.py` (`test_action_sync_tax_codes_creates_and_updates_codes`, `test_action_sync_tax_codes_raises_on_unconfigured_client`)
    - `test_avatax.py`, `test_avatax_api.py`, `test_account_tax.py`, `test_parter.py`
  - `account_avatax_sale_oca`: `3` tests passed (`test_sale_order.py`)
  - `gml_avatax_oca_usetax` + `gml_avatax_usetax`: `3` + `4` tests passed (`PurchaseInvoice`, `PurchaseOrder`, `DocVoided`, certified `X-Avalara-Client` forwarding, `avatax.log` write)
  - `account_avatax_oca_log`, `account_avatax_exemption_base`, `account_avatax_exemption`, `account_avatax_website_sale`: Installed and loaded with zero schema/XPath/ORM errors.

---

## 5. Sandbox UAT & Certify Endpoint Evidence Sign-Off Sheet

> **Live Sandbox Run Completed:** `2026-12-08` against Avalara Sandbox (`https://sandbox-rest.avatax.com/api/v2`, Account ID `2000425404`, Company Code `ACMETEST` / `Acme Test` ID `8958101`; License Key redacted).  
> **Environments Verified:** `bk-avatax-uat` (cloned from `bk-demo` and migrated to `account_avatax_oca` suite + `gml_avatax_oca_usetax`) and `bk-demo` (Enterprise `account_avatax` + `gml_avatax_enterprise_usetax` + standalone `gml_avatax_usetax`).  
> **Post-Fix Automated Regression Re-Run (`test_oca_avatax`, 2026-12-08):** `0 failed, 0 error(s) of 25 tests` (`account_avatax_oca`: 35 tests incl. `_reverse_moves` regression test, `account_avatax_sale_oca`: 3, `gml_avatax_oca_usetax`: 3, `gml_avatax_usetax`: 4).

| Evidence ID | Certify Endpoint / Requirement | Live UAT Test Action in Odoo 19 | Target Assertion / Evidence to Attach | Live Sandbox Status |
| :--- | :--- | :--- | :--- | :--- |
| **UAT-01** | Certified Header (`Odoo;a0nUz00000lVIX3IAO`) | Ran `avalara.salestax.ping()` + Invoice/SO calls with `logging=True` on `bk-avatax-uat` | `ping()` returned `True` (`authenticated: true`, `AccountIdLicenseKey`, SDK `26.11.1`); Odoo server log recorded `AvaTax Certified Header X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`; `INV/2026/00001` captured `avatax_request_log` & `avatax_response_log`; `avatax.log` recorded `cancel` & `others` entries | `[x] PASS (2026-12-08)` |
| **UAT-02** | Dynamic Tax Code Sync (`ListTaxCodes`) | Executed `action_sync_tax_codes()` on `avalara.salestax` | `tax_code_last_sync` updated to `2026-12-08 19:46:45`; `5,761` `product.tax.code` rows populated (e.g. `PC040100` `product`, `DC010500` `other`, `FR020100` `freight`). Live `GET /api/v2/definitions/taxcodes` returned `@recordsetCount: 5761`, `len(value): 5761`, `@nextLink: null` in a single response (no `@nextLink` pagination required) | `[x] PASS (2026-12-08)` |
| **UAT-03** | Real Customer & Non-`P0000000` Product Tax Codes | Assigned `customer_code = CUST-UAT-CA-001` and synced `tax_code_id` (`PC040100`, `DC010500`, `FR020100`) on 3 products | Live `INV/2026/00001` in Avalara Sandbox verified `customerCode = "CUST-UAT-CA-001"` and line `taxCode`s `PC040100` (`$10.25`), `DC010500` (`$0.00`), `FR020100` (`$0.00`) | `[x] PASS (2026-12-08)` |
| **UAT-04** | Multi-Line & Shipping Line (`>= 2` Committed Invoices) | Posted 2 `SalesInvoice` docs (`INV/2026/00001` 3-line w/ Freight `FR020100`, `INV/2026/00002` standard) + SO quote `S00031` | `INV/2026/00001` (`$325.00` + `$10.25` tax = `$335.25`) & `INV/2026/00002` (`$150.00` + `$15.38` tax = `$165.38`) both `Committed` (`SalesInvoice`) in Avalara Sandbox; `S00031` computed `$10.25` tax (`$135.25` total) | `[x] PASS (2026-12-08)` |
| **UAT-05** | Multi-Location (`reportingLocationCode`) | Posted `INV/2026/00003` with `warehouse_id = WH-02` (`111 Congress Ave, Austin, TX 78701`) and `location_code = "WH-02"` | Live Avalara Sandbox `GET /transactions/INV_-ava2f-_2026_-ava2f-_00003` confirmed `status = "Committed"`, `reportingLocationCode = "WH-02"`, and `shipFrom` = `111 Congress Ave, Austin, TX 78701-4050` | `[x] PASS (2026-12-08)` |
| **UAT-06** | Exemptions & Entity Use Code | Posted `INV/2026/00004` for `CUST-UAT-EX-001` (`EXEMPT-UAT-2026`, `entityUseCode = G`) | Live Avalara Sandbox confirmed `status = "Committed"`, `exemptNo = "EXEMPT-UAT-2026"`, `entityUseCode = "G"`, `totalTax = 0.0`, and `messages = []` (zero warnings) | `[x] PASS (2026-12-08)` |
| **UAT-07** | Credit Memo / Return + `TaxOverride` | Issued Credit Note `RINV/2026/00001` from `INV/2026/00001` via `account.move.reversal` (`AccountMove._reverse_moves()` fixed for Odoo 19) | Live Avalara Sandbox confirmed `type = "ReturnInvoice"`, `status = "Committed"`, `totalAmount = -325.0`, `totalTax = -10.25`, `taxOverrideType = "TaxDate"`, `taxDate = "2026-12-08"`, `taxOverrideReason = "Return Items"` | `[x] PASS (2026-12-08)` |
| **UAT-08** | Void / Cancel Transaction | Executed `button_draft()` on posted `INV/2026/00002` | `committed_to_avatax` cleared (`False`), `avatax.log` recorded `cancel`, and live Avalara Sandbox confirmed `INV/2026/00002` `status = "Cancelled"` (`DocVoided`) | `[x] PASS (2026-12-08)` |
| **UAT-09** | Address Validation & Lat/Long Fallback | Validated `"350 mission st, san francisco, ca 94105"` (Mixed & Upper) + posted `INV/2026/00005` to coordinate-only delivery partner (`34.0522, -118.2437`) | Mixed (`"350 Mission St"`, `94105-2203`) & Upper (`"350 MISSION ST"`) stamped `date_validation = 2026-12-08`; `INV/2026/00005` sent `{"latitude": 34.0522, "longitude": -118.2437}` and committed `$10.25` tax in Avalara Sandbox | `[x] PASS (2026-12-08)` |
| **UAT-10** | Optional: Deferred Commit & Lock Guard | Set `commit_to_avatax = prior_account_close`, posted `INV/2026/00006`, tested `fiscalyear_lock_date`, then committed via `avatax_compute_taxes(commit=True)` (**Action → Commit to Avatax**) | Pre-commit `committed_to_avatax = False` (`404 EntityNotFoundError` in Avalara); `fiscalyear_lock_date = 2026-12-31` blocked with `RedirectWarning`; post-`avatax_compute_taxes(commit=True)` Avalara `status = "Committed"` and lock succeeded | `[x] PASS (2026-12-08)` |
| **UAT-11** | Optional: Purchase / Use Tax (`gml_avatax_oca_usetax` + Enterprise + Standalone) | Tested `usetax_engine = 'avatax'` across all 3 adapters against live Avalara Sandbox (`ACMETEST`) | **OCA (`bk-avatax-uat`):** `BILL/2026/12/0002` / `UT/2026/0006` (`GMLUT-1-usetax.assessment-6`) sent `X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`, `PurchaseInvoice` `Committed` (`totalTax = $17.25`, `due = $10.75` after `$6.50` NV credit, `taxCode = PC040100`, `customerCode = VEND-UAT-NV-01`, `avatax.log` `others` + `cancel`), cancelled to `Cancelled` (reversal `UTAXJ/2026/12/0004`). **Enterprise (`bk-demo`):** `BILL/2026/12/0004` / `UT/2026/0009` (`GMLUT-1-usetax.assessment-9`, `UTAXJ/2026/12/0003`) `Committed` (`$17.25` / `$10.75` due, `PC040100`) & voided `Cancelled`. **Standalone (`bk-demo`):** `BILL/2026/12/0005` / `UT/2026/0010` (`GMLUT-1-usetax.assessment-10`, `UTAXJ/2026/12/0005`) `Committed` (`$12.94`, header `GML-UseTax; 19.0; Odoo Use Tax; 19.0`) & voided `Cancelled` | `[x] PASS (2026-12-08)` |
