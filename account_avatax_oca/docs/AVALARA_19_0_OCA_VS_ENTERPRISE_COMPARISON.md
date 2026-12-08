# Odoo 19.0 AvaTax Connector Comparison: OCA (`account_avatax_oca`) vs. Odoo Enterprise (`account_avatax`)

**Comparison Date:** 2026-12-08  
**Odoo Target Release:** Odoo 19.0  
**Evidence Basis:** Direct source inspection and live Avalara Sandbox testing (`AccountID: 2000425404`, `CompanyCode: ACMETEST`) across `bk-avatax-uat` (OCA suite) and `bk-demo` (Enterprise suite), plus automated regression tests (`test_oca_avatax`).

---

## 1. Executive Verdict — Which Is Better and Why?

**Overall Winner for Capabilities, Compliance Controls, and Partner Certification: OCA (`account_avatax_oca` suite + `gml_avatax_oca_usetax`).**

In live Avalara Sandbox UAT across 11 certification scenarios (`UAT-01` through `UAT-11`):
- **OCA (`account_avatax_oca` suite)** passed **11 / 11** scenarios with full Avalara certification compliance, including enforced partner header (`Odoo;a0nUz00000lVIX3IAO`), live `ListTaxCodes` sync (`5,761` codes), human-readable DocCodes (`INV/2026/00001`), `reportingLocationCode`, `exemptionNo` + `entityUseCode`, immediate `DocVoided` on Reset to Draft, lat/long-only delivery fallback, deferred commit with fiscal period-closing lock guard, and full per-document request/response audit logs.
- **Odoo Enterprise (`account_avatax` suite)** passed **7 / 11** scenarios identically and had **4 partial / behavioral differences** (`Odoo; 19.0+e` header instead of partner ID, pre-seeded categories instead of live `ListTaxCodes` sync, no `reportingLocationCode` or `exemptionNo`, `Saved`/`Uncommitted` instead of `Voided` on Reset to Draft, no coordinate-only address fallback, and no closing lock guard).

**Choose OCA (`account_avatax_oca`) when:**
- You need **official Avalara Partner certification** under your assigned Connector ID (`Odoo;a0nUz00000lVIX3IAO`).
- You run **Odoo Community** or want the same connector across Community and Enterprise.
- Accounting/tax teams require **human-readable invoice numbers as Avalara DocCodes**, **multi-location `reportingLocationCode`**, **`exemptionNo` + portal exemption certificates**, **immediate voiding on Reset to Draft**, **coordinate-only ship-to support**, **period-close lock guards**, or **persistent per-invoice request/response logs**.

**Choose Odoo Enterprise (`account_avatax`) when:**
- You run **Odoo Enterprise** and want **zero third-party connector maintenance** with first-party Odoo SA support and native `account_external_tax` integration.
- Standard US/CA Sales Tax calculation, warehouse `shipFrom`, entity use exemptions, Credit Note `TaxDate` overrides, and basic address validation meet your requirements without needing `reportingLocationCode`, `exemptionNo`, closing lock guards, or custom `X-Avalara-Client` branding.

---

## 2. Architecture & Ecosystem Overview

| Dimension | OCA (`account_avatax_oca` Suite) | Odoo Enterprise (`account_avatax` Suite) |
| :--- | :--- | :--- |
| **License & Edition** | `AGPL-3` (`account_avatax_exemption_base`: `LGPL-3`); works on **Community & Enterprise** | `OEEL-1` (Odoo Enterprise only) |
| **Modules in Scope** | `account_avatax_oca`, `account_avatax_sale_oca`, `account_avatax_oca_log`, `account_avatax_exemption_base`, `account_avatax_exemption`, `account_avatax_website_sale` | `account_avatax`, `account_avatax_sale`, `account_avatax_stock`, `account_avatax_geolocalize` |
| **Use Tax Bridge** | `gml_avatax_oca_usetax` (`OPL-1`) bridging `avalara.salestax`, `product.tax.code`, `customer_code`, `X-Avalara-Client`, & `avatax.log` | `gml_avatax_enterprise_usetax` (`OPL-1`) bridging `avalara_api_id`/`key`, `product.avatax.category`, & `avalara_partner_code` |
| **REST SDK** | Official `Avalara` Python SDK `26.11.1` wrapped by `AvaTaxRESTService` | `account_external_tax` mixin + stripped vendored `lib/avatax_client.py` |
| **Tax Posting Mechanism** | Creates/reuses dynamic `account.tax` rates (`10.25%*`) cloned from `AVATAX` template | Uses Odoo core `account_external_tax` (`_process_external_taxes`) and Fiscal Position `avatax_invoice_account_id` / `avatax_refund_account_id` |

---

## 3. Side-by-Side Feature & Live Sandbox UAT Comparison

| Capability / UAT Check | OCA (`account_avatax_oca` on `bk-avatax-uat`) | Enterprise (`account_avatax` on `bk-demo`) | Advantage |
| :--- | :--- | :--- | :--- |
| **UAT-01: `X-Avalara-Client` Header & Ping** | **PASS:** Enforces `Odoo;a0nUz00000lVIX3IAO`; `ping()` verified `authenticated: true` | **PASS (Odoo SA Header):** Sends `Odoo; 19.0+e; Python SDK; 18.5; None;`; `avatax_ping()` succeeded | **OCA** (required for partner certification) |
| **UAT-02: Tax Code Definitions Sync** | **PASS:** Live `GET /definitions/taxcodes` synced `5,761` `product.tax.code` rows (`tax_code_last_sync` stamped) | **PARTIAL:** Ships `3,483` pre-seeded `product.avatax.category` rows; `avatax_sync_company_params()` syncs `21` exemption codes only | **OCA** (stays current with Avalara catalog) |
| **UAT-03: Customer & Product Tax Codes** | **PASS:** `CUST-UAT-CA-001` + `PC040100`, `DC010500`, `FR020100` verified in `INV/2026/00001` | **PASS:** `CUST-ENT-CA-001` + `PC040100`, `DC010500`, `FR020100` verified in `Journal Entry 138` | **Tie** |
| **UAT-04: DocCode Traceability & Multi-Line / Freight** | **PASS:** `INV/2026/00001` (`$335.25`), `INV/2026/00002` (`$165.38`), `S00031` (`$135.25`) use real Odoo doc numbers as Avalara `code` | **PASS:** `Journal Entry 138` (`$335.25`), `Journal Entry 139` (`$165.38`), `Sales Order 28` (`$135.25`) use DB-ID `avatax_unique_code` | **OCA** (real invoice numbers in Avalara) |
| **UAT-05: Multi-Location (`reportingLocationCode` & `shipFrom`)** | **PASS:** `INV/2026/00003` sent both Austin `shipFrom` (`WH-02`) and `reportingLocationCode: "WH-02"` | **PARTIAL:** `Journal Entry 140` sent Austin per-line `shipFrom` (`account_avatax_stock`), but has **no `reportingLocationCode`** | **OCA** (supports location-based tax reporting) |
| **UAT-06: Exemptions & Entity Use Codes** | **PASS:** `INV/2026/00004` sent both `exemptionNo: EXEMPT-UAT-2026` and `entityUseCode: G` (`$0.00` tax); supports per-state/country-wide & portal certs | **PASS (Entity Use only):** `Journal Entry 141` sent `entityUseCode: G` (`$0.00` tax), but **no `exemptionNo`** (`Exemption number: Not provided`) | **OCA** (full exemption no + portal workflow) |
| **UAT-07: Credit Memos / `TaxOverride`** | **PASS:** `RINV/2026/00001` (`ReturnInvoice`, `-$325.00`, `-$10.25`, `TaxDate` override) after 19.0 `_reverse_moves()` fix | **PASS:** `Journal Entry 142` (`ReturnInvoice`, `-$325.00`, `-$10.25`, `TaxDate` override) worked out-of-the-box | **Tie** (both verified live) |
| **UAT-08: Void / Cancel Lifecycle** | **PASS:** `button_draft()` on `INV/2026/00002` immediately sent `DocVoided` → Avalara `Voided` (`Cancelled`) | **DIFF:** `button_draft()` on `Journal Entry 139` called `uncommit` → Avalara `Uncommitted` (`Saved`); void only occurs on `unlink()` | **OCA** (prevents orphan `Saved` docs in Avalara) |
| **UAT-09: Address Validation & Lat/Long Fallback** | **PASS:** Validated Mixed & Upper case + `INV/2026/00005` resolved LA tax using **lat/long-only** (`34.0522, -118.2437`) | **PARTIAL:** `avatax.validate.address` validated street + populated coords, but `_check_address` **blocks coordinate-only partners** | **OCA** (supports Mixed/Upper + geo fallback) |
| **UAT-10: Deferred Commit & Lock Guard** | **PASS:** `prior_account_close` deferred commit (`INV/2026/00006`) + `RedirectWarning` blocked `fiscalyear_lock_date` until committed | **PARTIAL:** `avalara_commit=False` left `Journal Entry 143` `Saved` until `_commit_avatax_taxes()`, with **no closing lock guard** | **OCA** (protects financial period close) |
| **UAT-11: Use Tax Bridge & Audit Logging** | **PASS:** `gml_avatax_oca_usetax` (`UT/2026/0006`) sent certified header, logged in `avatax.log` & invoice `Avatax Log` tab, and voided cleanly | **PASS:** `gml_avatax_enterprise_usetax` (`UT/2026/0011`) calculated & voided live; logging via transient `ir.logging` debug window only | **OCA** (persistent audit trail + counter alerts) |

---

## 4. Operational Trade-Offs & Risks to Consider

1. **Setup & Chart-of-Accounts Ergonomics (Enterprise Edge):**
   - **Enterprise** integrates directly with Odoo's `account.chart.template` and routes all AvaTax tax lines cleanly through `avatax_invoice_account_id` / `avatax_refund_account_id` on the Fiscal Position (`251000 Tax Received`).
   - **OCA** requires creating/maintaining the `0%` `AVATAX` tax template per company (and when installing alongside demo chart loading, `l10n_us` / CoA must be initialized before `account_avatax_oca` data loads so `ChartTemplate` doesn't clear taxes). Dynamic rate taxes (`10.25%*`) also proliferate in `account.tax` over time as rates vary by jurisdiction.
2. **Coexistence Rule:**
   - **Never keep both `account_avatax` (Enterprise) and `account_avatax_oca` (OCA) installed in the same database.** Both modules share `account.fiscal.position.is_avatax`, `account.move.is_avatax`, and `sale.order.is_avatax`, and `account_avatax_oca/hooks.py` explicitly expects `account_avatax` to be uninstalled after migrating XMLIDs to `account_avatax_oca`.
3. **Maintenance & Upgrades:**
   - **Enterprise** is maintained and upgraded across Odoo versions directly by Odoo SA.
   - **OCA (`account_avatax_oca`)** requires maintaining the `account-fiscal-rule` `19.0` branch (for example, live UAT caught an Odoo 19 regression where `_reverse_move_vals` had to be updated to `_reverse_moves` for Credit Note metadata propagation).

---

## 5. Final Recommendation

- **For GML / OSI Avalara Partner Certification & Full Tax Compliance in Odoo 19.0:** Use the **OCA `account_avatax_oca` suite + `gml_avatax_oca_usetax`**. It is the only option that transmits your certified `X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO` header, syncs live Avalara tax codes, handles `reportingLocationCode`, `exemptionNo`, coordinate-only shipping addresses, immediate voiding on Reset to Draft, and period-closing lock guards, and keeps persistent per-document audit logs.
- **For Standard Enterprise Deployments Without Custom Certification Needs:** Odoo Enterprise `account_avatax` (+ `gml_avatax_enterprise_usetax` if Use Tax is needed) is a reliable, lower-maintenance choice if its missing controls (`reportingLocationCode`, `exemptionNo`, lat/long-only addresses, closing lock guard, and `button_draft` voiding) are not required.
