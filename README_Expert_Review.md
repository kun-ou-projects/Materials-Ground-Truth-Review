# Materials Ground Truth Review

A local, paper-based review platform for expert validation of structured materials science data extracted from scientific literature by large language models (LLMs). The application provides side-by-side access to source PDFs and extracted data, field-level review, data-quality validation, and quantitative evaluation against the final expert-reviewed ground truth.

This guide covers the complete workflow for **Administrators**, **Expert A (first-pass reviewers)**, and **Expert B (second-pass reviewers)**. All three roles use the same repository and separate local Docker environments. No manual editing of application code or Docker role settings is required.

**Quick navigation:** [Installation](#1-installation-all-roles) · [Administrator](#7-administrator-prepare-assign-and-collect-reviews) · [Expert A](#2-expert-a-first-pass-review) · [Expert B](#3-expert-b-second-pass-review-and-final-ground-truth) · [Evaluation and export](#4-expert-b-evaluate-and-export-the-results) · [Troubleshooting](#6-troubleshooting)

## Review workflow

| Stage | Responsible role | Input | Output |
| --- | --- | --- | --- |
| Task assignment | Administrator | Source PDFs and LLM extraction JSON | `expert_a_tasks.zip` |
| First-pass review | Expert A | Administrator's task ZIP | `first_pass_handoff.zip` for each reviewed paper |
| Second-pass review | Expert B | Expert A's handoff ZIP | Final ground truth |
| Evaluation and return | Expert B | Original extraction and final ground truth | `final_ground_truth_with_evaluation.json` |
| Result collection | Administrator | Expert B's final result package | Central ground truth and evaluation records |

Expert A inspects every reviewable field. Expert B must explicitly resolve all fields marked **Corrected** or **Uncertain** by Expert A. Fields marked **Verified** by Expert A are accepted by default, but Expert B may inspect and modify them. Expert B's completed review becomes the final ground truth; no additional scientific adjudication by the administrator is required.

## 1. Installation (all roles)

### 1.1 Install Git and Docker Desktop

- [Git](https://git-scm.com/downloads/)
- Docker Desktop: [macOS installation](https://docs.docker.com/desktop/setup/install/mac-install/) or [Windows installation](https://docs.docker.com/desktop/setup/install/windows-install/).

On a Mac, select the Docker Desktop installer for Apple Silicon or Intel, depending on your processor. Open Docker Desktop after installation and wait for the engine to start.

On macOS, if Git is unavailable, open Terminal and run:

```bash
xcode-select --install
```

Docker Desktop includes Docker Compose. You do not need to install Python, Conda, Streamlit, MongoDB, or the Python dependencies separately. The Docker build installs the application dependencies.

Open Terminal (macOS or Linux) or a WSL terminal (Windows) and check the installation:

```bash
git --version
docker --version
docker compose version
docker info
```

The first three commands should report version information, and `docker info` should connect successfully to the running Docker engine. Use an up-to-date Docker Compose release that supports the `!override` tag in the provided configuration files.

### 1.2 Download the repository

Run the following commands on your own computer:

```bash
mkdir -p ~/Project
cd ~/Project
git clone https://github.com/kun-ou-projects/Materials-Ground-Truth-Review.git
cd Materials-Ground-Truth-Review
```

If GitHub requires authentication, sign in using an account that has access to the repository. If you already cloned the project, navigate to the existing checkout instead of cloning it again.

The repository contains the code, schema and Docker configuration. Expert A and Expert B do not need to download the complete paper collection or extracted JSON dataset: their assigned data are supplied in review packages. Administrators must obtain the source PDFs and corresponding validated extraction JSON files separately, as described in Section 7.

### 1.3 Choose your role

Only run the command for your assigned role. The two experts have separate local databases and do not need access to the administrator's database.

| Role | Browser address | Reviewer ID |
| --- | --- | --- |
| Expert A | [http://localhost:8502](http://localhost:8502) | `expert_a` |
| Expert B | [http://localhost:8503](http://localhost:8503) | `expert_b` |
| Administrator | [http://localhost:8501](http://localhost:8501) | `admin` |

The role is set by the Docker configuration files, not by the browser URL. The administrator configuration is also the common base used to launch the two expert instances. Use the commands below exactly as shown, including their project names.

## 2. Expert A: first-pass review

### 2.1 Start Expert A

From the repository directory:

```bash
docker compose -p demo-expert-a \
  -f docker-compose.expert-admin.yml \
  -f docker-compose.expert-a.yml \
  up -d --build
```

The first build may take several minutes, depending on your connection and computer. Check the running containers with:

```bash
docker ps
```

Open **[http://localhost:8502](http://localhost:8502)** in your browser. Confirm that the sidebar identifies you as **Expert A**, with role Expert and reviewer ID `expert_a`. The review page may initially show no assigned papers; this is expected before importing a task package.

### 2.2 Import the task package

1. Obtain `expert_a_tasks.zip` from the project administrator.
2. In the sidebar, select **Review Exchange**.
3. Under **Import Review Tasks**, upload the task ZIP.
4. Click **Import Tasks** and check the import result.
5. Open **Expert Review** and select an assigned paper from **Paper Selection**.

The task package includes the original extraction data and source PDF for the assigned papers. Do not use a first-pass handoff ZIP in this task-import screen.

### 2.3 Understand the interface

- **Left sidebar:** paper selection, reviewer identity, material samples, data sections, data categories, and **Manage Data**.
- **Original PDF (left panel):** source paper and supporting evidence. Use **Evidence Viewer** to inspect extracted source text and navigate to reported pages where available. Use **Full PDF** to inspect the complete publication. Automatically extracted evidence may be imperfect; use the original paper as the authority.
- **Data Review — First Pass (right panel):** the original extraction values, editable values, field-level review statuses, and progress indicators.

The data is organized by material sample, section (such as composition and processing, microstructure, and mechanical properties), and category. The progress indicators summarize the paper, current section, and current category.

### 2.4 Review individual fields

Compare each field against the original paper. The **Original** column preserves the original extraction value. Enter any necessary changes in the **Corrected** column and select the appropriate **Review Status**.

| Status | When to use it | What happens in Expert B's review |
| --- | --- | --- |
| **Verified** | The extracted value is supported by the original publication, including confirmed absence where appropriate. | Accepted by default; still editable. |
| **Corrected** | The extraction was wrong or incomplete and you have corrected the value. | Mandatory second-pass review. |
| **Uncertain** | Evidence is ambiguous or insufficient to make a confident decision. | Mandatory second-pass review. |
| **Pending** | The field has not yet been inspected or still needs a first-pass decision. | Blocks first-pass handoff. |

Use **Reviewer Comments** to document relevant evidence, corrections, or uncertainty. Select the appropriate review status when changing an existing value; a changed value is not automatically a completed review.

**Not Reported** is a data value, not a review status. It may reflect genuinely unreported information or a missed extraction. If the paper contains the value, enter it and mark the field Corrected. If you confirm that the paper does not report it, retain Not Reported and mark it Verified. When the information cannot be determined, mark the field Uncertain.

The **Hide Not Reported fields** option is only a viewing filter. Hidden in-scope fields still require first-pass review.

### 2.5 Save and navigate efficiently

- **Save Draft:** saves the current category's values and review decisions.
- **Mark Remaining Visible Fields as Reviewed:** bulk reviews remaining visible Pending fields. Use this only after inspecting those fields; explicit Verified, Corrected and Uncertain decisions are preserved.
- **Reset Category Status:** resets the current category's status for re-review.
- **Save & Next Category / Section / Sample:** saves and advances to the next available group.
- **Save & Go to Selected Category:** saves and navigates to the material, section and category selected in the sidebar.
- **Reload Saved Data:** reloads the saved review; save your edits first.

The system warns if fields remain unreviewed when leaving a category or section. You can return to these fields later, but you must complete them before handing off the paper.

You can stop and resume your review later. Saved drafts are retained in the local database. Save before switching papers, changing filters or applying structural changes.

### 2.6 Manage missing or incorrect material samples and records

Use **Manage Data** when the extraction has missed an entire material sample or testing record, or has created an incorrect one. The first-pass interface supports adding, duplicating, and deleting material samples, and adding or deleting testing records.

Only make these changes when justified by the publication. Provide a reason or notes, confirm deletions, and review the fields in added or affected records. Do not delete records merely to reduce the review workload.

### 2.7 Validate and export the first-pass handoff

1. Review all in-scope fields for the selected paper; none may remain Pending. Uncertain is an acceptable first-pass decision.
2. Save the review.
3. Open **Data Quality Validation**. Resolve all validation errors and examine and acknowledge genuine validation warnings.
4. Scroll to **First-pass Handoff**. Confirm that the saved review, including any Uncertain decisions, is ready to transfer.
5. Click **Download First-pass Handoff**.
6. Save `first_pass_handoff.zip` and send it to the project coordinator or Expert B as instructed.

The handoff contains the source PDF, original and first-pass reviewed data, reviewer identity, the saved revision, and field-level statuses. Export a separate handoff for each completed paper; use unique filenames when storing multiple packages so they are not confused or overwritten.

The first-pass handoff is not final ground truth. Expert A does not need to perform the final extraction evaluation. A legacy paper-level status may still show In Progress after exporting a valid first-pass handoff; use the handoff availability and completion message to verify this stage.

## 3. Expert B: second-pass review and final ground truth

### 3.1 Start Expert B

From the repository directory:

```bash
docker compose -p demo-expert-b \
  -f docker-compose.expert-admin.yml \
  -f docker-compose.expert-b.yml \
  up -d --build
```

Open **[http://localhost:8503](http://localhost:8503)** and confirm the sidebar displays **Expert B**, role Expert and reviewer ID `expert_b`. Expert A and Expert B must use different reviewer identities.

### 3.2 Import Expert A's handoff

1. Obtain the completed `first_pass_handoff.zip` from Expert A or the project coordinator.
2. Open **Second-pass Review** in the sidebar.
3. Upload the ZIP under **Upload First-pass Handoff**.
4. Check the paper title and the first and second reviewer identities.

Expert B does not need to import the administrator's original Expert A task ZIP or receive a separate first-pass assignment. The handoff supplies the reviewed snapshot and original PDF. If you need to resume a saved second-pass review, upload the same handoff ZIP again using the same reviewer identity and Docker project.

### 3.3 Review the mandatory fields

By default, the **Requires Review** filter displays unresolved fields. Select a data category and check the values against the original PDF.

| Expert A's decision | Expert B's initial status | Required action |
| --- | --- | --- |
| Corrected | Pending | Confirm or correct the value using the original paper. |
| Uncertain | Pending | Resolve the uncertainty using the original paper. |
| Verified | Accepted | No mandatory action; inspect or modify if necessary. |

For each mandatory field:

- Select **Verified** if you agree with Expert A's saved value and do not need to change it.
- Select **Corrected** and enter the appropriate value if a further correction is needed. Provide supporting evidence in **Evidence / notes**. Changing a value is recorded as a correction.
- Use **Uncertain** only to record a temporary unresolved finding; add a supporting note and return to resolve it before final submission.
- Pending is not complete.

Click **Save Second-pass Category** before selecting another category or changing filters.

### 3.4 Optionally inspect Expert A's verified fields

Select **Verified** or **All Fields** in the **First-pass status** filter to examine fields accepted by default. You may correct these fields if the publication supports a different value; an evidence note is required for corrections. If you reopen an optional field as Pending or Uncertain, it must be resolved before final submission.

The mandatory progress indicator counts only Expert A's Corrected and Uncertain fields. Automatically accepted Verified fields and fields newly added by Expert B are counted separately. This avoids overstating how much mandatory second-pass work has been completed.

The **Only unresolved fields** filter and **Fields still requiring confirmation** list help locate outstanding decisions.

### 3.5 Structural corrections, when necessary

The **Manage Materials / Testing Records** sidebar provides structural operations if a material or testing record must be added, duplicated, renamed (materials), or deleted. Save field edits first, enter a reason, and confirm the structural change. B-added fields appear under **New** and are accepted directly, without another mandatory review step.

Structural changes are optional and must be justified by the original publication. Check all affected data before finalization. In particular, do not delete required fields or records simply to avoid reviewing them.

### 3.6 Submit the final ground truth

In **Finalize Ground Truth**:

1. Confirm that every mandatory field is resolved and that no reopened field is still Pending or Uncertain.
2. Save the category edits.
3. Resolve validation errors and examine any validation warnings.
4. Confirm the saved review, structural changes, and validation warnings.
5. Click **Submit Final Ground Truth**.

Expert B's final submission is the ground truth. No third-reviewer adjudication or administrator approval is required. Finalized data cannot be overwritten through the second-pass workflow. If you discover a substantive error after finalization, contact the coordinator rather than deleting the local database or starting another conflicting submission.

## 4. Expert B: evaluate and export the results

After finalization, the application opens **Paper Evaluation**. You can also select it from the sidebar.

1. Confirm the correct paper is selected.
2. Review the suggested **Material and Testing Record Alignment** between original LLM extraction and finalized ground truth. Ground truth is the reference. Check the matching of materials and testing records, especially if records were added, renamed or removed during the review.
3. Select **I confirm the material and testing record alignments**.
4. Set the **Relative Numerical Tolerance (%)** agreed upon with the project coordinator. The default is 0%; use consistent settings across papers.
5. Inspect Precision, Recall, F1 Score, Accuracy, TP, FP, FN, and TN. Category-level metrics, numerical error details, and field-level results are also available.
6. Click **Download Final Ground Truth + Evaluation Package** to export `final_ground_truth_with_evaluation.json`.
7. Send the JSON package to the project administrator. Keep separate copies for each paper.

Optional CSV exports are **Download Field-level Evaluation CSV** and **Download Category Metrics CSV**. If evaluation is not yet complete, reopen Second-pass Review with the same handoff and use **Download Final Ground Truth Package** to obtain `final_ground_truth_package.json`. This is the portable ground-truth-only package; the plain `ground_truth.json` is a data export, not the administrator import package.

The evaluation results are saved locally after alignment confirmation and calculation. The final import package allows the administrator to reproduce the evaluation from the confirmed alignment and settings.

## 5. Stopping, resuming and updating

When you finish a review session, you may close the browser. To stop the containers without deleting saved reviews, use the command for your role from the repository directory.

Expert A:

```bash
docker compose -p demo-expert-a \
  -f docker-compose.expert-admin.yml \
  -f docker-compose.expert-a.yml \
  stop
```

Expert B:

```bash
docker compose -p demo-expert-b \
  -f docker-compose.expert-admin.yml \
  -f docker-compose.expert-b.yml \
  stop
```

Administrator:

```bash
docker compose -f docker-compose.expert-admin.yml stop
```

To resume, open Docker Desktop and rerun the original role-specific startup command. Use the **same project name** and configuration files to retain access to your saved database. Expert B should retain the original first-pass handoff for reopening a review.

To update the code, save your current work, then run:

```bash
git pull --ff-only origin main
```

Rerun the same role-specific startup command with `--build`.

**Do not run `docker compose down -v`, delete Docker volumes, or remove the `local_test/` data directories during normal use.** Doing so can permanently remove your saved review data. Keep exported task, handoff, and result packages in a safe location.

## 6. Troubleshooting

| Issue | What to check |
| --- | --- |
| Docker commands are unavailable | Install Docker Desktop and restart Terminal. |
| Cannot connect to Docker | Open Docker Desktop and verify that `docker info` succeeds. |
| Error parsing `!override` | Update Docker Desktop / Docker Compose to a current version. |
| Port 8501, 8502 or 8503 is already allocated | Run `docker ps` and identify the existing application using that port. Reuse the same Compose project name rather than starting a duplicate. Do not stop unrelated services without checking. |
| Sidebar shows Administrator or the wrong expert | Check that you used the correct two configuration files and the correct project name. Pull the latest code, recreate the role's app container and reopen the correct localhost address. |
| Administrator has no papers or fewer papers than expected | Check the validated JSON files in `new_prompt/results/` and run the import command in Section 7. PDFs alone do not create reviewable records. |
| No papers assigned to Expert A | Import the administrator's task ZIP through Review Exchange. |
| No papers available in Expert B's first-pass page | Expected if Expert B has no independent first-pass assignment. Open Second-pass Review and upload A's handoff. |
| First-pass handoff cannot be downloaded | Check Pending fields, validation errors, warning acknowledgment, the saved draft, and PDF availability. |
| Final submission is disabled | Resolve mandatory/reopened fields, save edits, fix validation errors, and check the confirmation box. |
| Evaluation is unavailable | Confirm final ground truth has been submitted for the same reviewer. |
| A package fails to import | Verify the correct package type, paper and reviewer identity. Contact the coordinator instead of editing the ZIP or JSON manually. |

For debugging, use the appropriate application log:

```bash
docker logs demo-expert-a-app-1 --tail 100
# or
docker logs demo-expert-b-app-1 --tail 100
# or, for the administrator
docker compose -f docker-compose.expert-admin.yml logs --tail 100 app
```

When requesting support, provide the exact error message and relevant screenshot or log. Do not send confidential data, credentials, or licensed PDFs through public channels.

## 7. Administrator: prepare, assign and collect reviews

The administrator manages the source dataset, paper assignments, task distribution, collection of finalized results, and evaluation of the LLM extraction performance. The administrator is the project coordinator, not a third scientific reviewer. This section is a complete operating guide for setting up a new review project or managing an existing one.

### 7.1 Install and start the administrator application

Follow Section 1 to install Git and Docker Desktop and clone the repository. Open Docker Desktop, then run the following command from the repository directory:

```bash
docker compose -f docker-compose.expert-admin.yml up -d --build
```

Wait for the application and MongoDB containers to start. Check their status:

```bash
docker compose -f docker-compose.expert-admin.yml ps
```

Open **[http://localhost:8501](http://localhost:8501)**. Verify that the sidebar shows:

- User: **Project Administrator**
- Role: **Admin**
- Reviewer ID: `admin`
- Authentication mode: **Local Mode**

An empty paper list is normal for a newly created database. The administrator's MongoDB database is separate from those used by Expert A and Expert B. Review packages, rather than a shared live database, are used to exchange data between computers.

### 7.2 Prepare the source papers and extracted data

Before assigning tasks, obtain the original PDFs and the corresponding validated LLM extraction JSON files. The repository does not need to contain the complete research dataset.

Place the files under the repository directory as follows:

```text
Materials-Ground-Truth-Review/
├── papers/
│   ├── paper_title_1.pdf
│   └── paper_title_2.pdf
├── new_prompt/
│   ├── results/
│   │   ├── paper_title_1_validated.json
│   │   └── paper_title_2_validated.json
│   └── test_papers/
├── ground_truth/
└── review_exchange/
```

The file names above are illustrative. Use the actual paper identifiers from your dataset.

- Put source PDFs in `papers/`. The import script also searches `new_prompt/test_papers/`.
- Put the validated extraction JSON files directly in `new_prompt/results/`.
- Each PDF's filename stem must match the JSON filename stem after removing the `_validated` suffix. Matching is case-insensitive.
- Only files ending in `_validated.json` are imported by the current script. Files ending in `_extracted.json` are not imported as review records.
- A validated JSON file is the original machine-extracted data to be reviewed, not the final human-verified ground truth.

**The number of available reviewable papers depends on the validated JSON files imported into MongoDB, not the total number of PDFs in the paper collection.** For example, a collection of 1,000 PDFs with only 20 corresponding validated extraction JSON files can initially register only those 20 extraction records. Confirm that their PDFs are available before exporting tasks.

### 7.3 Register papers in MongoDB

With the administrator application running, execute:

```bash
docker compose -f docker-compose.expert-admin.yml \
  exec app python /app/visualization/import_data.py
```

Review the terminal output:

- **Found N JSON files:** number of validated extraction JSON files detected.
- **[Imported]:** a new paper record was created.
- **[Skipped]:** that paper ID is already registered. Existing records are not overwritten.
- **Warning: Matching PDF not found:** the paper record may have been created without its source PDF; resolve this before assigning/exporting the paper.
- **Total papers:** number of paper records stored in the administrator's database.

Refresh the browser and open **Review Administration**. Check that the expected papers are listed.

To add more papers later, place the new files in the same directories and rerun the import command. Existing papers and saved review results are retained. Because this is an insert-only import, rerunning it does not repair an existing record's missing PDF or replace its original extraction. Ask the maintainer to correct such records safely before distributing them, rather than deleting the database or changing source data during review.

### 7.4 Assign papers to Expert A

In the sidebar, select **Review Administration** and locate **Paper Assignment**.

1. Review the list of available papers.
2. Check the **Expert A** column for the papers to be reviewed.
3. Uncheck Expert A for papers that should remain unassigned.
4. Leave the other reviewer columns unchecked for the sequential A-to-B workflow.
5. Click **Save Assignments** and verify the updated counts and statuses.

Newly imported papers may receive Expert A as their default reviewer when the assignment table is initialized. Always check which rows are selected before exporting a package. You can select a subset of the available papers rather than distribute the entire dataset.

The interface may also display Project Administrator or Expert C as potential first-pass reviewers. These are not required in the current two-expert workflow. **Do not assign the same task to Expert B as a separate first-pass review.** Expert B receives the first-pass handoff after Expert A finishes.

To change or cancel an assignment before finalization, edit the corresponding checkboxes and save again. An assignment change affects the administrator's assignment records; it does not retract previously distributed offline task packages or erase saved reviews on the experts' computers. Notify the affected reviewers when changing distributed assignments. Assignments cannot be changed after final ground truth is saved through the normal interface.

### 7.5 Understand assignment and workload statistics

The Review Administration dashboard displays the number of registered papers, completed assigned reviews, papers ready for finalization under the assignment system, and papers with final ground truth.

| Column or status | Meaning |
| --- | --- |
| Required | Number of reviewers assigned to the paper in the first-pass assignment table. |
| Completed | Number of assigned reviewers whose completed review records are recorded in the administrator's database. |
| Unassigned | No first-pass reviewer is assigned. |
| Pending | At least one reviewer is assigned, but no qualifying review progress is recorded locally. |
| In Progress | A saved review has started but the assigned reviews are not all completed. |
| Ready for Finalization | The assigned reviews are recorded as completed, but final ground truth is not yet stored. |
| Finalized | Final ground truth is stored for the paper. |

The **Reviewer Workload** table summarizes assigned, completed and remaining tasks for each reviewer.

These assignment-based statistics reflect the administrator's local database; they do not synchronize automatically with the experts' computers. In the sequential package-based workflow, first-pass handoff and second-pass progress may not appear in the legacy completed-review counters. Use the received packages, the **Final Ground Truth** count, and the paper's Finalized status to track final results. The **Ready for Finalization** counter is not an additional approval requirement for Expert B's completed ground truth.

### 7.6 Export and distribute Expert A's task package

After saving the assignments:

1. Open **Review Exchange** from the sidebar.
2. Under **Export Review Tasks**, select **Expert A** in **Assigned Reviewer**.
3. Click **Prepare Task Package**.
4. Check the number of papers prepared.
5. Click **Download Task Package** to save `expert_a_tasks.zip`.
6. Send this ZIP to Expert A through an authorized institutional or project file-sharing channel.

The task package supplies the assigned papers' original extracted data and source PDFs for local review. Expert A follows Section 2 to import it. The experts do not need access to the administrator's MongoDB server.

If the intended paper list changes, save the revised assignments and prepare a new package. Keep track of which package revision was distributed. Do not manually edit the ZIP, its manifest, or the extracted data.

### 7.7 Coordinate first-pass and second-pass review

The review sequence is:

```text
Administrator
    │  expert_a_tasks.zip
    ▼
Expert A — review every in-scope field
    │  first_pass_handoff.zip (one paper)
    ▼
Expert B — resolve Corrected and Uncertain fields
           Verified fields accepted by default, but editable
    │  final_ground_truth_with_evaluation.json (one paper)
    ▼
Administrator — import, monitor and aggregate
```

Expert A sends the completed first-pass handoff directly to Expert B, or the administrator forwards it. Expert B imports the ZIP on **Second-pass Review**, not **Import Review Tasks**.

The administrator should establish a common repository version, review protocol, and numerical evaluation tolerance before distributing tasks. Keep a record of paper IDs, task distribution, handoff receipt, final package receipt, and import status. Because reviewers work locally, the administrator's dashboard alone cannot track every intermediate review decision.

### 7.8 Import Expert B's final ground truth and evaluation

Request the portable result package from Expert B for each completed paper. The preferred file is:

- `final_ground_truth_with_evaluation.json`: contains the finalized ground truth and the evaluation protocol information needed to reproduce the evaluation.

If Expert B has not completed the evaluation, `final_ground_truth_package.json` is the supported ground-truth-only alternative. A plain `ground_truth.json`, a CSV report, or a first-pass handoff ZIP is not a substitute for the final import package.

To import the results:

1. Open **Review Exchange** on the administrator application.
2. Locate **Import Final Ground Truth / Evaluation**.
3. Upload the returned JSON in **Final Ground Truth package**.
4. Verify the sender and paper identity.
5. Check **I confirm that the package came from the authorized second reviewer.**
6. Click **Import Final Results**.
7. Read the success or error message and repeat for the remaining papers.

The import checks the authorized second reviewer, paper and source-data consistency, review completeness, and package integrity. If evaluation information is included, the application reproduces the evaluation using the supplied alignment and settings. Conflicting final ground truth is not overwritten.

Return to **Review Administration** to confirm the imported paper is Finalized and that the **Final Ground Truth** count has increased as expected. Importing final results is a collection and integrity-checking step, not a third scientific review or adjudication. If a package is rejected, retain it and contact the sender or software maintainer; do not manually alter the package or remove existing results.

### 7.9 Inspect individual paper evaluation results

Open **Paper Evaluation** from the administrator sidebar. Use **Evaluation Paper** to select a finalized paper.

The page compares original LLM extraction against the final expert-reviewed ground truth. Review or confirm the material and testing record alignment, and use the same **Relative Numerical Tolerance (%)** agreed upon for the project. The default is 0%.

The page provides:

- Overall Precision, Recall, F1 Score and Accuracy.
- True- and false-positive and negative counts.
- Performance by Category.
- Numerical Error by Field.
- Field-level Evaluation Details and downloadable CSV results.

If a ground-truth-only package was imported, use this page to perform the paper's evaluation. Confirm the alignment and use the agreed settings before accepting the calculated results. Evaluation statistics describe the quality of the original extraction, not the quality or speed of the expert reviewers.

### 7.10 Evaluate the entire dataset and export research reports

Select **Dataset Evaluation** to open the **Dataset Evaluation Dashboard**. Only saved evaluations that match the current evaluation version, selected relative tolerance, zero absolute tolerance, and current original/ground-truth hashes are included. The most recent eligible saved evaluation is used for each paper.

1. Set **Relative Numerical Tolerance (%)** consistently with the paper-level evaluation protocol.
2. Check **Evaluated Papers** to see the number of eligible evaluations out of the finalized papers.
3. Review **Micro-average Performance**, which pools field-level outcomes across included papers.
4. Review **Macro-average Performance**, which averages eligible paper-level metrics (giving each paper equal weight for a defined metric).
5. Examine **Performance by Paper**, **Performance by Category**, and **Numeric Error by Field**.
6. Under **Export Evaluation Reports**, download the CSV files required for research analysis.

| Export | Contents |
| --- | --- |
| `evaluation_summary.csv` | Micro- and macro-average Precision, Recall, F1 and Accuracy. |
| `paper_level_metrics.csv` | Evaluation metrics by paper. |
| `category_level_metrics.csv` | Performance by data category. |
| `numeric_field_metrics.csv` | Numeric field error metrics. |
| `all_field_results.csv` | Detailed field-level results for the included papers. |
| `evaluation_manifest.csv` | Paper IDs, evaluation keys and hashes for reproducibility. |

If a finalized paper is missing from the aggregate, check whether its evaluation has been saved, the relative tolerance matches the dashboard selection, and the saved results match the original and final data. Do not interpret a partial set of evaluated papers as the performance of the complete dataset. Record the coverage and evaluation protocol when reporting results.

### 7.11 Preserve data and resume administration

The administrator's MongoDB data is persisted in the Docker volume. The source and exchange directories are mounted from the repository directory.

- Follow Section 5 to stop or restart the administrator application without deleting data.
- Keep secure copies of original extraction files, authorized source PDFs, issued task packages, received handoffs and final result packages, and exported reports. Use an approved MongoDB backup procedure to preserve the central database.
- Keep the same Compose project name and repository directory when restarting.
- Do not delete the database, run `docker compose down -v`, or overwrite source data simply to start a new assignment round. Change assignments through Review Administration instead, when allowed.
- Do not commit licensed PDFs, review packages, private research data, or database backups to GitHub.

Before a new review round, confirm that the role identities, dataset, assignments and evaluation protocol are correct. Test the full workflow on a small sample before distributing the larger dataset.

## 8. Technical notes and data handling

- Built with Streamlit, Python and MongoDB; Docker manages the runtime and dependencies.
- Role configuration files: `docker-compose.expert-admin.yml` (shared base), `docker-compose.expert-a.yml`, and `docker-compose.expert-b.yml`.
- Application code and tests are in `visualization/`; the extraction schema is in `new_prompt/cpmp_prompts_schemas.py`.
- The review and evaluation scope is defined in `visualization/review_scope.py`. Auxiliary evidence metadata is retained for reference but is not scored as a scientific extraction field.
- The local authentication configuration identifies the reviewer by the launch configuration and binds services to localhost. It is intended for trusted local research environments, not public deployment.
- Task packages may contain licensed source PDFs and research data. Use only authorized sharing channels, and do not upload private data, credentials, review packages, or database backups to GitHub. Package hashes provide integrity checks, not proof of sender identity.
- Use the same repository version for both reviewers and the administrator. Keep original extraction data, reviewer identity, and package revisions consistent.

### Developer checks

Run the regression tests inside a running Expert A application container:

```bash
docker compose -p demo-expert-a \
  -f docker-compose.expert-admin.yml \
  -f docker-compose.expert-a.yml \
  exec app python /app/visualization/test_second_pass_core.py

docker compose -p demo-expert-a \
  -f docker-compose.expert-admin.yml \
  -f docker-compose.expert-a.yml \
  exec app python /app/visualization/test_evaluation.py
```

The project is research software. Validate your installation using a test task before reviewing real papers; the full Apple Silicon Mac workflow has not yet been independently verified.
