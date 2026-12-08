# Avalara AvaTax Connector for Odoo 19.0 — User & Configuration Guide

**Connector Package:** OCA / GML Avalara AvaTax Connector Suite (`account_avatax_oca`, `account_avatax_sale_oca`, `account_avatax_oca_log`, `account_avatax_exemption_base`, `account_avatax_exemption`, `account_avatax_website_sale`, and optional `gml_avatax_oca_usetax`)  
**Target Platform:** Odoo 19.0 (`Avalara` REST v2 SDK `26.11.1`)  
**Assigned Client Header (`X-Avalara-Client`):** `Odoo;a0nUz00000lVIX3IAO`  

---

## 1. Installation & Module Overview

Install the connector modules from **Apps** (update Apps List first if newly deployed):

| Module | Purpose |
| :--- | :--- |
| `account_avatax_oca` | Core REST v2 integration: API configuration (`avalara.salestax`), address validation, customer codes, exemptions, Invoice/Credit Note tax calculation, deferred commit, closing lock guard, and `ListTaxCodes` sync |
| `account_avatax_sale_oca` | Sales Order & Quotation real-time `SalesOrder` tax calculation |
| `account_avatax_oca_log` | Persistent API audit trail (`avatax.log`) and daily API call counter notifications |
| `account_avatax_exemption_base` / `account_avatax_exemption` | Exemption certificate & business type management and async `queue_job` sync |
| `account_avatax_website_sale` | eCommerce pre-payment Sales Order AvaTax recalculation |
| `gml_avatax_oca_usetax` *(optional)* | Auto-installed bridge forwarding `X-Avalara-Client`, credentials, tax codes, partner codes, and logs to Purchase / Use Tax workflows (`PurchaseOrder`, `PurchaseInvoice`, `DocVoided`) |

**Prerequisite:** Ensure the Python `Avalara` package (`>= 26.11.1`) is installed in the Odoo Python environment. Do **not** run Odoo Enterprise `account_avatax` simultaneously in the same database as `account_avatax_oca`.

---

## 2. API Configuration & Authentication

Navigate to **Accounting → Configuration → AvaTax → AvaTax API** and create or open the configuration record for your Company:

### Connection Tab
- **Account Number & License Key:** Enter your Avalara Account ID and License Key.
- **Service URL:** Select **Sandbox (REST API)** (`https://sandbox-rest.avatax.com/api/v2`) for testing or **Production (REST API)** (`https://rest.avatax.com/api/v2`) for live operations.
- **Test Connection:** Click **Test Connection** to invoke `GET /api/v2/utilities/ping` and verify authentication.
- **Company Code:** Enter your Avalara Company Code (or click **Select Company** to fetch it from Avalara).
- **Sync Tax Codes:** Click **Sync Tax Codes** to pull live Avalara tax code definitions (`GET /api/v2/definitions/taxcodes`) into **Accounting → Configuration → AvaTax → Product Tax Codes** (`product.tax.code`) and stamp `Last Tax Code Sync`.
- **Commit to AvaTax:**
  - *Invoice Posting* (default): commits `SalesInvoice` / `ReturnInvoice` when the invoice is posted.
  - *Prior to Management Closing* / *Prior to Account Closing*: defers commit until **Action → Commit to Avatax** and blocks fiscal lock date changes until all posted AvaTax invoices are committed.
- **Control Toggles:**
  - **Disable AvaTax Calculation:** Pauses all tax calculation API calls.
  - **Disable Document Recording/Committing:** Runs calculations as `SalesOrder` (`commit=False`) without committing documents in Avalara.
  - **Disable Address Validation:** Turns off address validation calls.

### Tax Calculation & Address Validation Tabs
- **Log API Requests:** Enable to record full request/response JSON payloads on invoices (**Avatax Log** tab in Developer Mode), in `avatax.log`, and in the Odoo server log (`X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`).
- **Auto Calculate Tax on Invoice Save / Sale Order:** Optional automatic recalculation on draft save when lines or shipping addresses change.
- **Enable UPC Taxability:** Sends `UPC:<barcode>` as `itemCode` when enabled; otherwise sends the product Internal Reference (`default_code`, or `ID:<id>`).
- **Address Validation:** Configure **Automatic Address Validation** (`validation_on_save`), **Require Validated Addresses** (`force_address_validation`), **Return validation results in upper case**, and **Countries** (defaulted to **United States** and **Canada** so address validation only runs on North American addresses).

---

## 3. Accounting, Products, and Customers Setup

### Fiscal Position & Tax Template
1. Open **Accounting → Configuration → Accounting → Fiscal Positions** and enable **Use Avatax API** (`is_avatax`) on your US/CA AvaTax fiscal position (or use the seeded **Avatax Tax Mapping (US)**).
2. Confirm a `0.00%` Sales Tax template exists under **Accounting → Configuration → Accounting → Taxes** with **Is AvaTax** checked (`AVATAX`).

### Products & Categories
1. Open a Product (**Inventory / Sales → Products**) or Product Category → **AvaTax** tab.
2. Assign a synced **Product AvaTax Code** (`tax_code_id`, e.g., `PC040100` Apparel, `DC010500` Digital Software, `FR020100` Freight Shipping).
3. Product `default_code` is sent as `itemCode` and the line description is sent as `description`.

### Customers & Exemptions
1. Open a Customer (**Contacts**) → **AvaTax** tab:
   - **Customer Code:** Auto-generated on save when **Automatically generate missing customer code** is enabled (or enter/generate manually). Passed as `customerCode` in every transaction.
   - **Address Validation:** Click **Validate** to normalize the street, city, state, and ZIP+4 via `POST /api/v2/addresses/resolve` and stamp `Last Validation Date`. Coordinate-only delivery contacts (`partner_latitude` / `partner_longitude` without street/city/ZIP) are automatically transmitted as `{"latitude": ..., "longitude": ...}`.
   - **Tax Exemptions:** Check **Is Tax Exempt**, enter **Exemption Number** (`exemptionNo`), select **Exemption Code** (`entityUseCode`, e.g., `(G) Resale`), and optionally check **Exemption Applies Country Wide** (or configure per-state delivery contacts).

---

## 4. Quote-to-Cash, Refunds, Voids, and Use Tax Operations

| Stage | Odoo Action | AvaTax Document Type | Commit State & API Behavior |
| :--- | :--- | :--- | :--- |
| **Quotation / Sales Order** | Click **Compute Taxes** or send quote | `SalesOrder` | `commit = False` (tax estimate only; not recorded for remittance) |
| **Draft Customer Invoice** | Click **Compute Taxes** (or save with auto-calc) | `SalesOrder` | `commit = False` (estimate only; prevents premature `SalesInvoice` calls) |
| **Post Customer Invoice** | Click **Confirm** (`_post`) | `SalesInvoice` | Single `SalesInvoice` call with `commit = True` (when *Invoice Posting* is selected); sets `Committed to Avatax` |
| **Deferred Commit** | **Action → Commit to Avatax** | `SalesInvoice` | Commits posted invoices deferred under *Prior to Management/Account Closing* |
| **Credit Note / Refund** | Click **Credit Note** → **Confirm** | `ReturnInvoice` | Negative line amounts + `taxOverride` (`type: "TaxDate"`) using origin `invoice_doc_no` date |
| **Void / Cancel Invoice** | Click **Reset to Draft** (`button_draft`) | `DocVoided` | Immediately voids the transaction in Avalara (`Voided` / `Cancelled`) and clears `Committed to Avatax` |
| **Vendor Use Tax** *(optional)* | Post / Cancel Vendor Bill (`usetax_qty > 0`) | `PurchaseInvoice` / `DocVoided` | Via `gml_avatax_oca_usetax` with `X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO` |

### Line Discounts & Multi-Location
- **Line Discounts:** Percentage discounts on Sales Order or Invoice lines automatically reduce the taxable line `amount` sent to AvaTax.
- **Multi-Location (`reportingLocationCode`):** Selecting a **Warehouse** on a Sales Order or Invoice sets `shipFrom` from the warehouse partner address and populates **Location Code** (`reportingLocationCode`, e.g., `WH-02`).

---

## 5. Logs & Monitoring

- **Per-Invoice Logs (Developer Mode):** Open any posted AvaTax invoice → **Avatax Log** tab to inspect exact request and response payloads.
- **Central Audit Log:** **Accounting → Configuration → AvaTax → Avatax log** lists transaction calls and void events (`avatax.log`).
- **Server Log Header Verification:** When **Log API Requests** is enabled, Odoo logs `AvaTax Certified Header X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO` on API requests.
