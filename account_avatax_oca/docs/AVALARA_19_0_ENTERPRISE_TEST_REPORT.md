# Odoo 19.0 Enterprise AvaTax Connector — Live Sandbox Test Report

**Test Date:** 2026-12-08  
**Target Environment:** Odoo 19.0 Enterprise (`account_avatax`, `account_avatax_sale`, `account_avatax_stock`, `gml_avatax_usetax`, `gml_avatax_enterprise_usetax`)  
**Odoo Database:** `bk-demo`  
**Avalara Environment:** Sandbox (`https://sandbox-rest.avatax.com/api/v2`)  
**Avalara Account ID:** `2000425404`  
**Avalara Company Code:** `ACMETEST` (`Acme Test`, Company ID `8958101`)  
**Credentials Handling:** License Key redacted in this report.

---

## 1. Executive Summary

Live functional testing of Odoo 19.0 Enterprise's native AvaTax integration (`account_avatax`, `account_avatax_sale`, `account_avatax_stock`) and the GML Use Tax Enterprise bridge (`gml_avatax_enterprise_usetax`) was executed against the live Avalara Sandbox (`ACMETEST`).

- **Core Sales Tax & Use Tax flows passed** (`ping`, exemption code sync, Sales Order quotes, multi-line + freight invoices, multi-warehouse `shipFrom`, customer entity use exemptions, Credit Memo returns with `TaxOverride`, address validation, deferred commit toggle, and Purchase/Use Tax `PurchaseInvoice` + `DocVoided`).
- **Scope / Certification Note:** Odoo Enterprise `account_avatax` transmits Odoo SA's built-in client header (`X-Avalara-Client: Odoo; 19.0+e; Python SDK; 18.5; None;`) and does not implement several OCA connector features required for third-party Avalara certification under connector ID `Odoo;a0nUz00000lVIX3IAO` (`ListTaxCodes` sync, `reportingLocationCode`, `exemptionNo`, `button_draft` -> `DocVoided`, lat/long-only fallback, and fiscal period-closing lock guard).

---

## 2. Test Configuration Preconditions (`bk-demo`)

1. **Company (`My Company`, US CA `94105`):**
   - `avalara_api_id`: `2000425404`
   - `avalara_environment`: `sandbox`
   - `avalara_commit`: `True` (toggled to `False` for `ENT-10`)
   - `avalara_address_validation`: `True`
   - `avalara_partner_code`: `ACMETEST`
2. **Fiscal Position (`Automatic Tax Mapping (AvaTax)`):**
   - `is_avatax = True`
   - `avatax_invoice_account_id` / `avatax_refund_account_id`: `251000 Tax Received` (`liability_current`)
3. **Products (`product.avatax.category`):**
   - `ENT-APPAREL-01` → `PC040100` (`$100.00`)
   - `ENT-SOFT-02` → `DC010500` (`$200.00`)
   - `ENT-FREIGHT-03` → `FR020100` (`$25.00`)

---

## 3. Test Sequence & Observed Results

| Test ID | Test Scenario | Execution Sequence in Odoo 19 (`bk-demo`) | Expected Result | Observed Live Sandbox Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ENT-01** | Connection & Auth Ping + Logging | Enable logging (`res.config.settings.avatax_log()`), run **Test Connection** (`avatax_ping()`), inspect `X-Avalara-Client` on `_get_client()` | `authenticated == True` via `/api/v2/utilities/ping` | `avatax_ping()` returned `Authentication success.` (`Version: 26.11.1`, `Authenticated: True`, `AccountIdLicenseKey`); client header = `Odoo; 19.0+e; Python SDK; 18.5; None;` | **PASS** *(Header is Odoo SA's, not OCA's)* |
| **ENT-02** | Company Parameter Sync & Tax Categories | Run `avatax_sync_company_params()` and inspect `avatax.exemption` + `product.avatax.category` | Sync entity use codes; verify non-generic categories available | Synced `21` `avatax.exemption` records from Avalara; `3,483` pre-seeded `product.avatax.category` records present (`PC040100`, `DC010500`, `FR020100`). *(No `ListTaxCodes` endpoint in Enterprise)* | **PASS (with diff)** |
| **ENT-03** | Real Customer Code & Non-`P0000000` Tax Codes | Create customer `CUST-ENT-CA-001` (`Los Angeles, CA 90012`) with `avalara_partner_code` and post invoice with `PC040100`, `DC010500`, `FR020100` | Avalara transaction stores real `customerCode` and line-level non-`P0000000` `taxCode`s | `Journal Entry 138` (`INV/2026/00001`) recorded `customerCode: CUST-ENT-CA-001` and line tax codes `PC040100` (`$10.25`), `DC010500` (`$0.00`), `FR020100` (`$0.00`) | **PASS** |
| **ENT-04** | Sales Order Quote, Multi-Line & Freight (`>= 2` Committed Invoices) | 1) Create SO `S00028` (`ENT-APPAREL-01` + `ENT-FREIGHT-03`) & compute external taxes.<br>2) Post `INV/2026/00001` (3 lines incl. `FR020100`).<br>3) Post `INV/2026/00002` (`$150.00` `PC040100`). | Quote calculates `SalesOrder` tax; both invoices commit in Avalara (`SalesInvoice`) | `S00028` (`Sales Order 28`): `$125.00` + `$10.25` tax = `$135.25`.<br>`INV/2026/00001` (`Journal Entry 138`): `Committed`, `SalesInvoice`, `3` lines, `$325.00` + `$10.25` = `$335.25`.<br>`INV/2026/00002` (`Journal Entry 139`): `Committed`, `SalesInvoice`, `$150.00` + `$15.38` = `$165.38` | **PASS** |
| **ENT-05** | Multi-Warehouse `shipFrom` (`account_avatax_stock`) | Create warehouse `WH-02` (`111 Congress Ave, Austin, TX 78701`), confirm SO, create & post `INV/2026/00003` | Line-level `shipFrom` reflects `WH-02` Austin address in Avalara | `INV/2026/00003` (`Journal Entry 140`) `Committed`; Avalara addresses included `111 Congress Ave, Austin, TX 78701-4050` alongside `100 S Main St, Los Angeles, CA 90012-3712`. *(Enterprise does not send `reportingLocationCode`)* | **PASS (shipFrom only)** |
| **ENT-06** | Customer Exemptions (`entityUseCode`) | Create `CUST-ENT-EX-001` (`Sacramento, CA 95814`) with `avalara_exemption_id = G` (`Resale`), post `INV/2026/00004` (`$200.00`) | `$0.00` tax, `Committed`, `entityUseCode = G`, zero warnings | `INV/2026/00004` (`Journal Entry 141`) `Committed`, `entityUseCode: G`, `totalTax: 0.0`, `messages: []` | **PASS** |
| **ENT-07** | Credit Memo / Return + `TaxOverride` | Create Credit Note from `INV/2026/00001` via `account.move.reversal` and post `RINV/2026/00001` | `ReturnInvoice` `Committed` with negative totals & `TaxDate` override | `RINV/2026/00001` (`Journal Entry 142`) `Committed`, `ReturnInvoice`, `totalAmount: -325.0`, `totalTax: -10.25`, `taxOverrideType: TaxDate`, `taxDate: 2026-12-08` | **PASS** |
| **ENT-08** | Reset to Draft & Cancel (`button_draft` / `button_cancel`) | Call `button_draft()` and `button_cancel()` on posted `INV/2026/00002` (`Journal Entry 139`) | Verify Avalara transaction status change | `INV/2026/00002` moved to Odoo `cancel`; Avalara status became `Saved` (uncommitted). *(Enterprise `account_external_tax` calls `_uncommit_external_taxes()` on `button_draft()`, and calls `_void_external_taxes()` -> `Cancelled` only on `unlink()`)* | **PASS (Uncommitted on draft; void on unlink)** |
| **ENT-09** | Address Validation Wizard | Run `avatax.validate.address` (`action_save_validated()`) on `"350 mission st, san francisco, ca 94105"` | Normalized street, ZIP+4, and geo coordinates saved | Partner updated to `350 Mission St`, `San Francisco`, `94105-2203`, `lat: 37.79089`, `lng: -122.396699`. *(Enterprise `_check_address` requires `zip`/`state`/`country` on `partner_id`; no lat/long-only fallback)* | **PASS (Address validation)** |
| **ENT-10** | Deferred Commit Toggle | Set `company.avalara_commit = False`, post `INV/2026/00005`, then set `avalara_commit = True` and call `_commit_avatax_taxes()` | Uncommitted `Saved` on post, then `Committed` on explicit commit | `INV/2026/00005` (`Journal Entry 143`) created as `Saved` on post, then transitioned to `Committed` via `_commit_avatax_taxes()`. *(No closing lock guard in Enterprise)* | **PASS (No lock guard)** |
| **ENT-11** | Use Tax Bridge (`gml_avatax_enterprise_usetax`) | Set `usetax_engine = 'avatax'`, post Vendor Bill `BILL/2026/12/0006` (`2 × $100`, `$6.50` NV prior tax), then `button_draft()` + `button_cancel()` | `PurchaseInvoice` `Committed` (`$17.25` gross / `$10.75` net due), then `Cancelled` (`DocVoided`) | `UT/2026/0011` (`GMLUT-1-usetax.assessment-11`): `PurchaseInvoice` `Committed` (`totalTax: 17.25`, `total_use_tax_due: 10.75`, `taxCode: PC040100`), then voided to `Cancelled` | **PASS** |

---

## 4. Summary Conclusion

- **Enterprise Sales Tax + Use Tax (`bk-demo`):** **11 / 11 scenarios executed live against Avalara Sandbox (`ACMETEST`)** with zero runtime errors.
- **Enterprise vs. OCA Distinction:** Enterprise `account_avatax` is suitable for customers running Odoo SA's standard Enterprise integration. Official Avalara Partner certification under `X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO` applies to the **OCA `account_avatax_oca` connector suite** (separately verified on `bk-avatax-uat`).
