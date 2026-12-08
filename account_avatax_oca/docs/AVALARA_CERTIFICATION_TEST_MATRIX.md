# Avalara Certification Test Matrix (Working Draft)

## Purpose
This matrix is a working draft based on Avalara public certification guidance and
the certify endpoint behavior. It will be reconciled against your official
certification packet once shared.

## Scope
- Module under certification work: `account_avatax_oca`
- Related extension in this stack: `mit_avatax_extended`
- Explicitly excluded: core Odoo/Enterprise AvaTax modules

## Matrix
| Test Case / Check | Requirement Type | Implementation / Control | Automated Test | Manual / Live Sandbox Evidence (2026-12-08, `ACMETEST`) |
| --- | --- | --- | --- | --- |
| `X-Avalara-Client` must be `Odoo;a0nUz00000lVIX3IAO` | Mandatory | REST client header is forced in `AvaTaxRESTService` | `tests/test_rest_api.py::test_certified_client_header`, `tests/test_certification_readiness.py::test_certified_header_value_is_forced` | **PASS (UAT-01):** Server log recorded `AvaTax Certified Header X-Avalara-Client: Odoo;a0nUz00000lVIX3IAO`; `ping()` `authenticated: true` |
| AvaTax tax code retrieval from Avalara definitions | Recommended | `list_tax_codes` + `action_sync_tax_codes` upsert `product.tax.code` | `tests/test_rest_api.py` list endpoint tests, `tests/test_tax_code_sync.py` | **PASS (UAT-02):** Synced `5,761` tax codes (`@nextLink: null`, single page) |
| Multi-line transaction support | Mandatory behavior (public badge guidance) | `get_tax` sends all line items to Avalara | `tests/test_certification_readiness.py::test_payload_supports_multiline_shipping_and_location` | **PASS (UAT-04):** `INV/2026/00001` (3 lines, `$325.00`, `$10.25` tax) & `INV/2026/00002` (`$150.00`, `$15.38` tax) `Committed` |
| Shipping line handling | Mandatory behavior | Shipping line tax code is sent as a regular line | `tests/test_certification_readiness.py::test_payload_supports_multiline_shipping_and_location` | **PASS (UAT-03/04):** `INV/2026/00001` included freight line `FR020100` (`$25.00`) alongside `PC040100` & `DC010500` |
| Location code propagation | Mandatory behavior for multi-location installs | `reportingLocationCode` is mapped from Odoo | `tests/test_certification_readiness.py::test_payload_supports_multiline_shipping_and_location` | **PASS (UAT-05):** `INV/2026/00003` confirmed `reportingLocationCode: "WH-02"` & Austin `shipFrom` in Avalara |
| Exemption + entity use code support | Mandatory behavior | `exemptionNo` and `entityUseCode` mapped in request | `tests/test_certification_readiness.py::test_payload_supports_exemption_usage_and_return_override` | **PASS (UAT-06):** `INV/2026/00004` (`EXEMPT-UAT-2026`, `G`) returned `$0.00` tax, zero warnings |
| Negative return / override support | Mandatory behavior | Negative line amounts, `taxOverride`, and Odoo 19 `_reverse_moves()` | `tests/test_certification_readiness.py::test_payload_supports_exemption_usage_and_return_override`, `test_deferred_commit_and_closing_lock_guard` (`_reverse_moves`) | **PASS (UAT-07):** `RINV/2026/00001` `ReturnInvoice` `Committed` (`-$325.00`, `-$10.25`, `TaxDate=2026-12-08`) |
| Lat/Long-only addresses (`19.0`) | Compatibility / Address flexibility | `ResPartner.get_avatax_address()` emits `latitude`/`longitude` when street/city/zip omitted | `tests/test_certification_readiness.py::test_partner_get_avatax_address_lat_long_and_street` | **PASS (UAT-09):** `INV/2026/00005` sent `{"latitude": 34.0522, "longitude": -118.2437}` and resolved `$10.25` tax |
| Deferred commit & closing lock guard (`19.0`) | Operational control | `commit_to_avatax` + `committed_to_avatax` + `Commit to Avatax` action (`avatax_compute_taxes(commit=True)`) + `ResCompany._validate_locks` | `tests/test_certification_readiness.py::test_deferred_commit_and_closing_lock_guard` | **PASS (UAT-10):** `INV/2026/00006` blocked lock with `RedirectWarning`, then committed (`Committed`) & allowed lock |
| Certified header in `call()` & Use Tax (`19.0`) | Mandatory header propagation | `AvaTaxRESTService.call()` logs header when logging enabled; `gml_avatax_oca_usetax` sends `X-Avalara-Client` on Use Tax | `tests/test_rest_api.py::test_certified_client_header`, `gml_avatax_oca_usetax` tests | **PASS (UAT-08/11):** `INV/2026/00002` voided `Cancelled`; `gml_avatax_oca_usetax` (`UT/2026/0006`), `gml_avatax_enterprise_usetax` (`UT/2026/0009`), & `gml_avatax_usetax` (`UT/2026/0010`) all `Committed` & `Cancelled` |

## Certify Endpoint Readiness (Public Signals)
The Avalara certify endpoint evaluates transaction diversity over recent docs.
The following checks should be covered in UAT data generation before submission:

1. Do not use only generic tax code `P0000000`.
2. Use real customer and document codes (not GUID placeholders).
3. Ensure at least 2 committed invoices are present.
4. Ensure at least one void/cancel event exists.
5. Include at least one multi-line transaction.
6. Include at least one shipping line.
7. Include transaction variety: exemption, usage type, negative return, and multiple addresses.
8. Use `locationCode` where applicable.

## Finalization Step
When official test cases are provided, convert each row to:
- `TC-ID`
- Preconditions
- Exact Odoo steps
- Expected AvaTax request/response assertions
- Pass/fail evidence artifact path
