# Expert B review policy — option 2

This is an incremental update based on second_check_policy_update.zip (December 11) and the matching latest uploaded app.py. Replace the six Python files inside the existing project's visualization/ directory. It is not a complete standalone project.

## Review rules
- A-Corrected and A-Uncertain: B must explicitly resolve each remaining field. Pending and Uncertain block final submission. B can select Verified when retaining A's value or Corrected when editing it (with an evidence note).
- A-Verified: Accepted by default; optional editing via Verified or All Fields. No click needed. If B explicitly reopens a field as Pending or Uncertain, B must resolve it before submission. Once B explicitly reviews a field, it is not mislabeled as default Accepted.
- Mandatory progress counts only A-Corrected and A-Uncertain fields. Default-accepted and B-added fields are shown separately.
- Existing structural operations remain: intentionally deleted materials/records leave the scope; B-added fields are accepted directly. Existing saved drafts are retained; previously finalized database records are not modified.
- New final package imports, including old unmarked packages, must satisfy the current mandatory-review policy. Old packages lacking B decisions for A-Corrected/Uncertain fields will be rejected. No administrator adjudication is introduced.

## Install
1. Back up visualization/ and keep MongoDB volumes.
2. Extract the six Python files into visualization/ and replace the old versions. Update A, B and the central importer with the same files.
3. Run `python visualization/test_second_pass_core.py` in the project environment, then `docker compose up -d --build app`.
4. Open the existing app. Do not use `docker compose down -v`.

## Verification
19 pure-Python regression tests passed, including optional editing, mandatory completion, progress counts, migration, and import validation. Python compilation passed. Live Streamlit/MongoDB Docker integration was not run in this workspace.
