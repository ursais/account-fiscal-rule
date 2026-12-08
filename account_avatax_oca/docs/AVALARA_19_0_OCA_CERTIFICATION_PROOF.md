# Avalara AvaTax Connector — Odoo 19.0 Certification Proof Packet

**Connector Package:** OCA / GML Avalara AvaTax Connector Suite (`account_avatax_oca`, `account_avatax_sale_oca`, `account_avatax_oca_log`, `account_avatax_exemption_base`, `account_avatax_exemption`, `account_avatax_website_sale`) + Use Tax Bridge (`gml_avatax_oca_usetax`)  
**Target Odoo Release:** Odoo 19.0 (`Python 3.14` / `Avalara` REST v2 SDK `26.11.1`)  
**Assigned Avalara Connector ID (`X-Avalara-Client`):** `Odoo;a0nUz00000lVIX3IAO`  
**Live UAT Execution Date:** `2026-12-08`  
**Avalara Sandbox Account:** `2000425404` | **Company Code:** `ACMETEST` (`Acme Test`, ID `8958101`)  
**Odoo UAT Database:** `bk-avatax-uat` (also verified `gml_avatax_enterprise_usetax` and standalone `gml_avatax_usetax` on `bk-demo`)  
**Credentials Handling:** All License Keys are redacted from logs, payloads, and documentation.

---

## 1. Automated Regression Verification (Post-Fix)

After fixing Odoo 19 Credit Note reversal propagation (`AccountMove._reverse_moves` replacing removed `_reverse_move_vals` in `account_avatax_oca/models/account_move.py`) and adding regression assertions in `tests/test_certification_readiness.py`, the full mocked test suite passed on disposable database `test_oca_avatax`:

- **Result:** **`0 failed, 0 error(s) of 25 tests`**
  - `account_avatax_oca`: 35 test methods passed
  - `account_avatax_sale_oca`: 3 test methods passed
  - `gml_avatax_oca_usetax`: 3 test methods passed
  - `gml_avatax_usetax`: 4 test methods passed

---

## 2. Live Avalara Sandbox UAT Proof (UAT-01 through UAT-11)

### UAT-01 — Certified Client Header (`Odoo;a0nUz00000lVIX3IAO`) & Connection Ping
- **Odoo Action:** Configured `avalara.salestax` (`Account ID: 2000425404`, `Company Code: ACMETEST`, `Service URL: Sandbox`, `Log API Requests: True`), ran **Test Connection** (`ping()`), and posted Sales Invoices.
- **Observed Result:** **PASS**
  - `ping()` returned `True` (`authenticated: true`, `authenticationType: AccountIdLicenseKey`, SDK `26.11.1`).
  - Odoo server log recorded: `INFO bk-avatax-uat odoo.addons.account_avatax_oca.models.avatax_rest_api: AvaTax Certified Header X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`
  - `INV/2026/00001` captured full `avatax_request_log` and `avatax_response_log`; `avatax.log` recorded API events (`cancel`, `others`).
- **Visual Proof:**
  ![Odoo 19 OCA AvaTax API Configuration (ACMETEST Sandbox, Last Tax Code Sync)](screenshots/01-odoo-avatax-api.png)
  ![Odoo 19 AVATAX 0% Tax Template](screenshots/02-odoo-avatax-tax-template.png)
  ![Odoo 19 Avatax Log List (Cancel/Void and API Audit Records)](screenshots/12-odoo-avatax-log-list.jpg)

---

### UAT-02 — Dynamic Tax Code Sync (`ListTaxCodes`)
- **Odoo Action:** Executed **Sync Tax Codes** (`action_sync_tax_codes()`) on `avalara.salestax`.
- **Observed Result:** **PASS**
  - `tax_code_last_sync` stamped `2026-12-08 19:46:45`.
  - Populated **`5,761`** `product.tax.code` records (including `PC040100` `product`, `DC010500` `other`, `FR020100` `freight`).
  - Verified raw `GET https://sandbox-rest.avatax.com/api/v2/definitions/taxcodes` returned `@recordsetCount: 5761`, `len(value): 5761`, `@nextLink: null` in a single page (no `@nextLink` pagination needed).
- **Visual Proof:**
  ![Odoo 19 Synced Product Tax Codes (5,761 AvaTax Definitions)](screenshots/09-odoo-product-tax-codes.jpg)

---

### UAT-03 — Real Customer Code & Non-`P0000000` Product Tax Codes
- **Odoo Action:** Created customer `UAT Standard Customer CA` with `customer_code = CUST-UAT-CA-001` (`100 Main St, Los Angeles, CA 90012`) and assigned synced non-`P0000000` `tax_code_id` values (`PC040100`, `DC010500`, `FR020100`) to three products.
- **Observed Result:** **PASS**
  - Live Avalara Sandbox transaction `INV/2026/00001` verified `customerCode: "CUST-UAT-CA-001"` and line `taxCode`s `PC040100` (`$10.25`), `DC010500` (`$0.00`), and `FR020100` (`$0.00`).
- **Visual Proof:**
  ![Odoo 19 Partner AvaTax Tab (Customer Code CUST-UAT-CA-001 & Address Validation)](screenshots/13-odoo-partner-cust.png)
  ![Odoo 19 Product AvaTax Tab (Non-Generic Tax Code PC040100)](screenshots/14-odoo-product-pc040100.png)

---

### UAT-04 — Multi-Line & Shipping Line (`>= 2` Committed Invoices + Sales Order Quote)
- **Odoo Action:** Computed Sales Order quote `S00031` (`$100.00` Apparel + `$25.00` Freight), then created & posted `INV/2026/00001` (3 lines including Freight `FR020100`) and `INV/2026/00002` (`$150.00` Apparel).
- **Observed Result:** **PASS**
  - `S00031`: `amount_untaxed = $125.00`, `amount_tax = $10.25`, `amount_total = $135.25`.
  - `INV/2026/00001`: Odoo `Posted`, `committed_to_avatax = 2026-12-08 19:46:46`, `$325.00 + $10.25 = $335.25`; Avalara Sandbox `SalesInvoice`, `Committed`, `3` lines, `totalTax: 10.25`.
  - `INV/2026/00002`: Odoo `Posted`, `$150.00 + $15.38 = $165.38`; Avalara Sandbox `SalesInvoice`, `Committed`, `totalTax: 15.38`.
- **Visual Proof:**
  ![Odoo 19 Multi-Line + Freight Invoice INV/2026/00001 ($335.25)](screenshots/03-odoo-inv1-form.jpg)
  ![Odoo 19 INV/2026/00001 Avatax API Request Log (PC040100, DC010500, FR020100)](screenshots/04-odoo-inv1-req-log.jpg)
  ![Odoo 19 INV/2026/00001 Avatax API Response Log (Company ID 8958101, Committed)](screenshots/05-odoo-inv1-resp-log.jpg)
  ![Avalara Sandbox ACMETEST Transactions List Page 1 (INV/2026/00005, INV/2026/00006, GMLUT-1-usetax.assessment-6)](screenshots/08-ava-tx-list.jpg)
  ![Avalara Sandbox ACMETEST Transactions List Page 2 (INV/2026/00001..00004, RINV/2026/00001)](screenshots/16-ava-oca-tx-list-p2.png)
  ![Avalara Sandbox INV/2026/00001 Header Detail (Committed, CUST-UAT-CA-001)](screenshots/17-ava-inv1-header.png)
  ![Avalara Sandbox INV/2026/00001 Line 309 (PC040100 Apparel, $10.25 Tax)](screenshots/18-ava-inv1-line309-pc040100.png)
  ![Avalara Sandbox INV/2026/00001 Line 310 (DC010500 Digital Software B2B)](screenshots/19-ava-inv1-line310-dc010500.png)
  ![Avalara Sandbox INV/2026/00001 Line 311 (FR020100 Freight Shipping)](screenshots/20-ava-inv1-line311-fr020100.png)

---

### UAT-05 — Multi-Location (`reportingLocationCode`)
- **Odoo Action:** Created alternate warehouse `WH-02` (`111 Congress Ave, Austin, TX 78701`) and posted `INV/2026/00003` with `warehouse_id = WH-02` and `location_code = "WH-02"`.
- **Observed Result:** **PASS**
  - Live Avalara Sandbox `GET /transactions/INV_-ava2f-_2026_-ava2f-_00003` returned `status: "Committed"`, `reportingLocationCode: "WH-02"`, and `shipFrom`: `111 Congress Ave, Austin, TX 78701-4050`.
- **Visual Proof:**
  ![Odoo 19 Multi-Location Invoice INV/2026/00003 (Location Code WH-02)](screenshots/10-odoo-inv3-wh02.png)
  ![Avalara Sandbox INV/2026/00003 Detail (Location code WH-02, Austin TX Ship From)](screenshots/21-ava-inv3-wh02.png)

---

### UAT-06 — Exemptions & Entity Use Code
- **Odoo Action:** Created `UAT Exempt Reseller CA` (`CUST-UAT-EX-001`, `EXEMPT-UAT-2026`, `entityUseCode = G` Resale, `property_exemption_country_wide = True`) and posted `INV/2026/00004` (`$200.00`).
- **Observed Result:** **PASS**
  - Live Avalara Sandbox returned `status: "Committed"`, `exemptNo: "EXEMPT-UAT-2026"`, `entityUseCode: "G"`, `totalTax: 0.0`, and `messages: []` (zero `NoExemptionNoOrCustomerUsageType` warnings).
- **Visual Proof:**
  ![Odoo 19 Exempt Invoice INV/2026/00004 (EXEMPT-UAT-2026, Entity Use Code G, $0.00 Tax)](screenshots/11-odoo-inv4-exempt.png)
  ![Avalara Sandbox INV/2026/00004 Detail (EXEMPT-UAT-2026, G - Resale, $0.00 Tax)](screenshots/22-ava-inv4-exempt.png)

---

### UAT-07 — Credit Memo / Return + `TaxOverride`
- **Odoo Action:** Issued Credit Note `RINV/2026/00001` from `INV/2026/00001` via `account.move.reversal` (`invoice_doc_no = "INV/2026/00001"`) and posted it.
- **Observed Result:** **PASS**
  - Request payload sent negative line amounts (`-100.0`, `-200.0`, `-25.0`) and `taxOverride: {'type': 'TaxDate', 'taxAmount': 0, 'taxDate': '2026-12-08', 'reason': 'Return Items'}`.
  - Live Avalara Sandbox confirmed `type: "ReturnInvoice"`, `status: "Committed"`, `totalAmount: -325.0`, `totalTax: -10.25`, `taxOverrideType: "TaxDate"`, `taxDate: "2026-12-08"`.
- **Visual Proof:**
  ![Odoo 19 Credit Note RINV/2026/00001 (-$335.25 linked to INV/2026/00001)](screenshots/06-odoo-rinv1-form.jpg)
  ![Avalara Sandbox RINV/2026/00001 Return Invoice Detail (TaxDate Override, Return Items)](screenshots/23-ava-rinv1-return.png)

---

### UAT-08 — Void / Cancel Transaction (`DocVoided`)
- **Odoo Action:** Clicked **Reset to Draft** (`button_draft()`) on posted `INV/2026/00002`.
- **Observed Result:** **PASS**
  - Odoo `INV/2026/00002` returned to `draft` with `committed_to_avatax = False`.
  - `avatax.log` recorded `cancel` (`DocVoided`), and live Avalara Sandbox confirmed `INV/2026/00002` `status: "Cancelled"`.
- **Visual Proof:**
  ![Avalara Sandbox INV/2026/00002 Detail (Status Voided)](screenshots/24-ava-inv2-voided.png)

---

### UAT-09 — Address Validation (`Mixed`/`Upper`) & Lat/Long Fallback
- **Odoo Action:** Validated `"350 mission st, san francisco, ca 94105"` in both Mixed and Upper modes; created coordinate-only delivery partner (`34.0522, -118.2437`, no street/city/ZIP) and posted `INV/2026/00005`.
- **Observed Result:** **PASS**
  - Mixed mode normalized to `"350 Mission St"`, `"San Francisco"`, `"94105-2203"`, `date_validation: 2026-12-08`, `validation_method: "avatax"`.
  - Upper mode normalized to `"350 MISSION ST"`, `"SAN FRANCISCO"`, `"94105-2203"`.
  - `INV/2026/00005` sent `shipTo: {"latitude": 34.0522, "longitude": -118.2437}` and committed `$10.25` Los Angeles tax in Avalara Sandbox.
- **Visual Proof:**
  ![Odoo 19 Validated Partner Address (100 S Main St, Los Angeles CA 90012-3712)](screenshots/13-odoo-partner-cust.png)
  ![Odoo 19 Coordinate-Only Delivery Invoice INV/2026/00005 (latitude/longitude Avatax Log)](screenshots/15-odoo-inv5-latlong.png)

---

### UAT-10 — Deferred Commit & Fiscal Period Lock Guard
- **Odoo Action:** Switched `commit_to_avatax = "prior_account_close"`, posted `INV/2026/00006`, attempted `fiscalyear_lock_date = "2026-12-31"`, then ran **Action → Commit to Avatax** (`avatax_compute_taxes(commit=True)`).
- **Observed Result:** **PASS**
  - Pre-commit: `committed_to_avatax = False`, Avalara HTTP `404 EntityNotFoundError`, and `fiscalyear_lock_date = 2026-12-31` raised `RedirectWarning` blocking close.
  - Post-commit: `committed_to_avatax = 2026-12-08 19:46:52`, Avalara `status: "Committed"`, and `fiscalyear_lock_date = 2026-12-31` succeeded.
- **Visual Proof:**
  ![Avalara Sandbox Transactions List Showing INV/2026/00006 Committed](screenshots/08-ava-tx-list.jpg)

---

### UAT-11 — Purchase / Use Tax Bridge (`gml_avatax_oca_usetax`)
- **Odoo Action:** Set `usetax_engine = "avatax"`, posted Vendor Bill `BILL/2026/12/0002` (`2 × $100.00`, `$6.50` NV prior tax, `PC040100`, `VEND-UAT-NV-01`), then reset & cancelled (`button_draft()` + `button_cancel()`).
- **Observed Result:** **PASS**
  - Sent `X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`.
  - `UT/2026/0006` (`trace_number: GMLUT-1-usetax.assessment-6`) committed `PurchaseInvoice` in Avalara (`totalTax: $17.25`, `total_use_tax_due: $10.75` after `$6.50` NV reciprocity credit, `taxCode: PC040100`), logged in `avatax.log` (`others` + `cancel`), and voided to `Cancelled` (`DocVoided`) with reversal JE `UTAXJ/2026/12/0004`.
  - *(Also verified `gml_avatax_enterprise_usetax` `UT/2026/0009` and standalone `gml_avatax_usetax` `UT/2026/0010` live against Avalara Sandbox on `bk-demo`.)*
- **Visual Proof:**
  ![Odoo 19 Use Tax Assessment UT/2026/0006 (avatax, GMLUT-1-usetax.assessment-6, $10.75 net due)](screenshots/07-odoo-ut6-assessment.png)
  ![Avalara Sandbox GMLUT-1-usetax.assessment-6 Purchase Invoice Voided (VEND-UAT-NV-01)](screenshots/25-ava-ut6-usetax-voided.png)
