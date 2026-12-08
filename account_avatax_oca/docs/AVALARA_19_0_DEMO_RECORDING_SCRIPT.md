# Avalara Functional Review — Demo Recording Script & Readiness Checklist (Odoo 19.0 OCA)

**Target Submission Email:** `DG-PartnerLaunch@avalara.com`  
**Required Attachments:** (1) Screen recording following this walkthrough + (2) User Guide ([AVALARA_19_0_OCA_USER_GUIDE.pdf](file:///opt/odoo19/src/public-submodules/account-fiscal-rule/account_avatax_oca/docs/AVALARA_19_0_OCA_USER_GUIDE.pdf))  
**Demo Environment:** Odoo 19.0 DB `bk-avatax-uat` (`http://localhost:8169`) + Avalara Sandbox (`ACMETEST` / Account `2000425404`)  
**Estimated Recording Length:** ~8–10 minutes (enable **Developer Mode** in Odoo Settings before recording).

---

## 1. Avalara Checklist Coverage Audit (Pre-Recording)

| Avalara Requirement | Supported in OCA 19.0? | How to Demonstrate |
| :--- | :--- | :--- |
| Installation / enablement | **Yes** | Show **Apps** list (`account_avatax_oca`, `account_avatax_sale_oca`, `account_avatax_oca_log`, `account_avatax_exemption`, `gml_avatax_oca_usetax`) + Fiscal Position & `AVATAX` tax |
| Configuration & authentication controls | **Yes** | Show **AvaTax API** (`Account Number`, `License Key`, **Test Connection**, **Disable Document Recording/Committing**, **Disable Address Validation**, **Service URL** Sandbox/Prod, **Log API Requests**, **Company Code**, **Countries** US/CA) |
| Customer identification & exemptions | **Yes** | Show `CUST-UAT-CA-001` (`Customer Code`) and `UAT Exempt Reseller CA` (`Is Tax Exempt`, `EXEMPT-UAT-2026`, `(G) Resale`) |
| Product/service ID & tax code mapping | **Yes** | Show **Sync Tax Codes** (`5,761` codes) and product `AvaTax` tab (`UAT-APPAREL-01` → `PC040100`, `UAT-FREIGHT-03` → `FR020100`) |
| Quote-to-Cash & DocCodes (`SalesOrder` vs `SalesInvoice`) | **Yes** | Call out that Quotes/Drafts send `SalesOrder` (`commit=False`) and Posting sends `SalesInvoice` (`commit=True`) **once** |
| Tax amount, Discounts, Entity Use Code, Refunds, Use Tax | **Yes** | Live examples already verified in `bk-avatax-uat`: `INV/2026/00001` (multi-line), `INV/2026/00007` (discounts), `INV/2026/00004` (`G` Resale), `RINV/2026/00001` (`ReturnInvoice`), `UT/2026/0006` (Use Tax) |
| `X-Avalara-Client` header & NA address filter & API ratio | **Yes** | Show `Countries: US, CA` on config, `Avatax Log` tab (`SalesOrder` vs single `SalesInvoice`), and server/audit log header `Odoo;a0nUz00000lVIX3IAO` |
| **ECM** (`CreateCustomers`, `GetCustomer`, Request Cert, Update) | **Partial / Not Provisioned** | `account_avatax_exemption` implements `create_customers`, `create_certificates`, `link_certificates_to_customer`, `get_certificate`, `update_certificate` (missing CertExpress invitation), and Sandbox `8958101` returns `AccountNotProvisioned` for CertCapture. **Omit ECM badge unless CertCapture is provisioned.** |
| **POS Advanced Feature** (`reportingLocationCode`, cash-and-carry) | **Optional / Partial** | `reportingLocationCode` (`WH-02` on `INV/2026/00003`) & same-address calculation work on Invoices/SOs, but OCA has no `point_of_sale` bridge module. **Omit POS badge unless POS module is added.** |

---

## 2. Step-by-Step Recording Script (10 Scenes)

### Scene 1 — Installation & Enablement (~45 sec)
1. Open **Apps** and filter by `avatax` to show the installed OCA 19.0 modules (`account_avatax_oca`, `account_avatax_sale_oca`, `account_avatax_oca_log`, `account_avatax_exemption`, `account_avatax_website_sale`, `gml_avatax_oca_usetax`).
2. Briefly show **Accounting → Configuration → Accounting → Fiscal Positions** (`Automatic Tax Mapping (AvaTax)` with `Use Avatax API = True`) and **Taxes** (`AVATAX` `0.00%`).

### Scene 2 — AvaTax Configuration & Authentication (~60 sec)
1. Open **Accounting → Configuration → AvaTax → AvaTax API → `2000425404`**.
2. Point out on **Connection** tab:
   - `Account Number` (`2000425404`) and masked `License Key`
   - `Service URL` dropdown (**Sandbox** vs **Production**)
   - **Test Connection** button → click it and show the success response
   - `Company Code` (`ACMETEST`) and **Select Company**
   - **Disable AvaTax Calculation** and **Disable Document Recording/Committing**
   - **Disable Address Validation** and **Sync Tax Codes** button (`5,761` synced definitions)
3. Open **Tax Calculation** tab → highlight **Log API Requests** checked and **Commit to AvaTax**.
4. Open **Address Validation** tab → highlight **Countries** restricted to **United States** and **Canada** (North America scope).

### Scene 3 — Customer Identification, Address Validation & Exemptions (~60 sec)
1. Open **Contacts → `UAT Standard Customer CA` → `AvaTax` tab**:
   - Point out `Customer Code: CUST-UAT-CA-001`, `Last Validation Date`, and **Validate** button.
2. Open **Contacts → `UAT Exempt Reseller CA` → `AvaTax` tab**:
   - Point out `Is Tax Exempt = True`, `Exemption Number = EXEMPT-UAT-2026`, `Exemption Code = (G) Resale`, and `Exemption Applies Country Wide`.

### Scene 4 — Product Identification & Tax Code Mapping (~45 sec)
1. Open **Accounting → Configuration → AvaTax → Product Tax Codes** to show the `5,761` synced codes from `ListTaxCodes`.
2. Open **Sales → Products → `UAT Apparel Product` → `AvaTax` tab**:
   - Point out `Internal Reference` (`UAT-APPAREL-01` → sent as `itemCode`), product name/line description (`description`), and `Product AvaTax Code` (`PC040100`). Also mention `FR020100` (freight) and `DC010500` (digital software).

### Scene 5 — Quote-to-Cash Flow & Single `SalesInvoice` Call (~90 sec)
1. Open **Sales → Orders → Quotations → `S00031`** (or create a fresh quote for `UAT Standard Customer CA` with `UAT-APPAREL-01` + `UAT-FREIGHT-03`).
2. Click **Compute Taxes** → narrate: *"This calls Avalara with document type `SalesOrder` (`commit=False`) for an estimate only — nothing is recorded for tax remittance yet."*
3. Confirm the Sales Order → click **Create Invoice** → on the **Draft** invoice, narrate that any draft preview/compute still uses `SalesOrder` (`commit=False`).
4. Click **Confirm** to post the invoice → open the **Avatax Log** tab and narrate: *"Posting invokes `CreateOrAdjustTransaction` with `SalesInvoice` and `commit=True` exactly once."* Point out `code`, `customerCode`, `PC040100`, `FR020100`, `totalTax`, and `status: Committed`.
5. Switch to **Avalara Sandbox (`ACMETEST`)** and show `INV/2026/00001` (`Committed`, matching `$10.25` tax).

### Scene 6 — Discounts Scenario (~45 sec)
1. Open **`INV/2026/00007`** in Odoo (`$100.00` @ `10%` discount = `$90.00` + `$200.00` @ `25%` discount = `$150.00`; Untaxed `$240.00`, AvaTax `$24.61`, Total `$264.61`).
2. Open its **Avatax Log** tab (and corresponding transaction in Avalara Sandbox `ACMETEST`) showing discounted line amounts (`90.0` and `150.0`) and matching `$24.61` tax.

### Scene 7 — Entity Use Code / Exemption Scenario (~45 sec)
1. Open **`INV/2026/00004`** (`UAT Exempt Reseller CA`) showing `EXEMPT-UAT-2026`, `(G) Resale`, and `$0.00` AvaTax.
2. Show `INV/2026/00004` in Avalara Sandbox confirming `Exemption number: EXEMPT-UAT-2026`, `Exemption reason: G - Resale`, and `$0.00` tax.

### Scene 8 — Multi-Location (`reportingLocationCode`) & Refunds / Void (~60 sec)
1. Briefly show **`INV/2026/00003`** (`Location Code: WH-02`) in Odoo and Avalara (`Location code: WH-02`, Austin TX `Ship from`).
2. Open **Credit Notes → `RINV/2026/00001`** (linked to `INV/2026/00001`) and show `RINV/2026/00001` in Avalara Sandbox (`Return Invoice`, `Committed`, `-$325.00`, `-$10.25` tax, `Tax override type: Tax date`).
3. Show **`INV/2026/00002`** (`Draft` in Odoo after Reset to Draft) and **`INV/2026/00002`** in Avalara (`Voided`).

### Scene 9 — Use Tax Scenario (`gml_avatax_oca_usetax`) (~45 sec)
1. Open **Accounting → Accounting → Use Tax → Use Tax Assessments → `UT/2026/0006`** (`BILL/2026/12/0002`, Engine: `avatax`, Trace: `GMLUT-1-usetax.assessment-6`, `$200.00` basis, `$6.50` prior credit, `$10.75` net due) and its `PurchaseInvoice` (`Voided`) record in Avalara Sandbox.

### Scene 10 — Certified HTTP Header & Audit Logs (~30 sec)
1. Open **Accounting → Configuration → AvaTax → Avatax log** to show logged API requests/responses.
2. Show the redacted Odoo server log excerpt confirming `AvaTax Certified Header X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`.
