# UI Execution Report — CC-BSA-KEI-01

| Field | Value |
|---|---|
| Date | 2026-12-14 |
| Source UI | Local Odoo `http://127.0.0.1:8071/odoo`; disposable source database |
| Target UI | Local Odoo `http://127.0.0.1:8072/odoo`; separate disposable target database |
| User | Source: local system administrator. Target: local system administrator for persisted-state/restore review; Marc Demo ordinary-user session for A-10. |
| Model calls | None |
| Overall UI result | **PASS within the CC UI scope**; target import screens were user-operated and are attributed as user-confirmed. |

## Observed Steps

| Step | Observed result | Status |
|---|---|---|
| Open source Knowledge Catalog | Visible Catalog with 11 bundled Knowledge records. | PASS |
| Single Mapping export and download | The source UI selected Contact Mapping and opened the Export Knowledge Package wizard. **Download ZIP** saved the file, archived as [source-ui-single-export.zip](source-ui-single-export.zip). The ZIP opens and contains `manifest.json` plus one Markdown object for `mapping.contact`; SHA-256 is `76ed13a2b623a1b2cf5fda0d8670068119c55d18d13e347f8a3baf9e870a3472`. | PASS |
| Batch export | Source UI selected Contact Mapping and KEI Cross Skill v2; the wizard listed both. The downloaded [batch ZIP](source-ui-batch-export.zip) contains three objects: the two selected objects plus the Skill's referenced Mapping B. SHA-256 is `33b40e62da41204d82672d18d2299249f8e09c5062f144e8a3c96f81d1796b03`. | PASS |
| Target package upload, preview, Import, Draft and Publish | User confirmed completing Upload, Validate/Preview, Import as Draft, and Publish through the target UI. The target Knowledge Catalog contains `skill.kei.cross.efb25b76b47c4e1b9d9e448c4d7731e2`; its published version detail shows source package version 2 provenance. The transient upload/preview/Draft screens were not captured by the agent and are attributed to the user's confirmation. | PASS (user-confirmed; persisted record verified) |
| Restore through target UI | Opened the historical Skill v2 in the version form, selected **Restore**, confirmed, and reloaded. The document now shows current published version v2, the relation to Mapping B, v1 in History and v2 Published. | PASS |
| Ordinary-user UI visibility | Signed into the target disposable database as Marc Demo, an ordinary Odoo user. Knowledge Catalog omitted the admin-only Code, Kind, Visibility and Owner columns. The gear menu showed Odoo's generic **Import records** and **Export All** only; after selecting a record, the Actions menu likewise did not show **Import Knowledge Package** or **Export Knowledge Package**. Custom package actions are hidden as required. Server-side denial remains covered by automated tests. | PASS for the Knowledge Package feature; see scope note below |

## Browser Control Observation

In the first follow-up attempt, the source Chrome session expired before the batch download completed, and the target Chrome extension denied local file access while the upload chooser tried to set a file. The user later completed the target upload/preview/import/publish steps in the UI and confirmed this in chat. The source batch export was then completed through the existing in-app source session. These browser-session/file-access observations did not establish a product defect or product-side root cause.

The earlier report text recorded a prior attempt that had no download path and a non-responsive row selection. That earlier result is preserved as historical execution evidence; the later single and batch downloads above supersede its factual status for export.

**Scope note:** The ordinary-user session still displayed Odoo's generic list actions **Import records** and **Export All**. These are standard Odoo actions, distinct from the CC's ZIP-based **Import Knowledge Package** and **Export Knowledge Package** actions. The package actions were not visible to Marc Demo. This UI check does not claim that generic Odoo list import/export is disabled.

A screenshot of the ordinary-user catalog with its gear menu open was captured in the browser execution record; the DOM snapshot records the same menu contents. The transient package upload/preview/Draft wizard screens were user-operated and not separately captured by the agent. The shell-level two-database results are separately recorded in [Cross-Database ORM Results](Cross-Database-ORM-Results.md).
