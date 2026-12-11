# Materials Ground Truth Review Platform

A Streamlit and MongoDB application for expert validation of structured materials-science data extracted from research papers. It supports paper-level task assignment, field-by-field review against PDFs, independent expert submissions, adjudication into a final ground-truth dataset, and evaluation of LLM extraction quality.

> **Status:** Research software. The application expects a project-specific extraction schema and local MongoDB configuration. Reviewers should validate the setup using non-sensitive test data before working with real papers.

## Features

| Module | Purpose | Access |
| --- | --- | --- |
| Expert Review | Inspect original JSON next to source PDFs; verify, correct, or flag individual fields; save drafts and submit reviewed data. | Expert / Admin |
| Review Administration | Assign papers to reviewers, monitor completion and workload. | Admin |
| Ground Truth Adjudication | Align material samples and testing records across independent reviews, resolve field-level disagreements, and finalize ground truth. | Admin |
| Review Exchange | Export reviewer-specific task ZIPs, import tasks into a local instance, export completed review JSON, and import results centrally. | Expert / Admin (actions vary by role) |
| Paper Evaluation | Compare original LLM extraction with finalized ground truth; inspect field-level results and category/numeric metrics. | Admin |
| Dataset Evaluation | Dataset-level evaluation page (requires `dataset_evaluation_app.py`). | Admin |

The interface also includes PDF evidence navigation, keyword search and highlighting, schema/data-quality validation, progress tracking, and review histories. The expert submission workflow requires all tracked fields to be reviewed and validation errors to be resolved.

## Review workflow

1. **Prepare data:** Place extraction JSON files and matching source PDFs in the locations configured by the project, then import the papers.
2. **Assign reviews:** An administrator assigns one or more experts to each paper.
3. **Review independently:** Each expert compares extracted values against the publication, records field statuses, and saves drafts. An expert submits only after the required fields have been reviewed.
4. **Collect results:** Experts working on separate local installations export their completed review packages for the administrator to import.
5. **Adjudicate:** The administrator aligns materials/testing records, resolves disagreements where necessary, validates the result, and saves final ground truth.
6. **Evaluate extraction:** The administrator compares original model output with the finalized ground truth and exports evaluation results.

For a single-reviewer paper, finalization can proceed from that expert's submitted data after administrator confirmation. For multiple reviewers, suggested alignments are not automatic ground-truth decisions: they require confirmation.

## Requirements

- Python with support for the installed Streamlit release
- MongoDB (running locally or reachable from the application)
- Python packages listed in `visualization/requirements.txt`
- The project-specific schema module `new_prompt/cpmp_prompts_schemas.py`
- PDF files and extraction JSON files supplied separately

The provided dependency file lists `streamlit[auth,pdf]`, `pymongo`, `pandas`, `plotly`, `jsonschema`, and `pymupdf`.

## Repository layout

```text
updated_microstructure_xu/
├── visualization/
│   ├── main_app.py               # Streamlit multipage entry point
│   ├── app.py                    # Expert review interface
│   ├── admin_app.py              # Review assignment and monitoring
│   ├── adjudication_app.py       # Ground truth adjudication
│   ├── exchange_app.py           # Task/review exchange interface
│   ├── evaluation_app.py         # Paper-level evaluation
│   ├── dataset_evaluation_app.py # Dataset-level evaluation
│   ├── config.py                 # Project data paths
│   ├── database.py               # MongoDB collections and connection
│   ├── data_manager.py           # Saving/submitting review data
│   ├── editor.py                 # Field editing and progress tracking
│   ├── evaluation.py             # Evaluation and metrics logic
│   ├── auth.py                   # Local and Google authentication
│   ├── review_exchange.py        # Portable review package logic
│   ├── reviewer_config.py        # Reviewer IDs and display names
│   ├── schema_adapter.py         # Extraction schema adapter
│   ├── validator.py              # Schema and domain validation
│   ├── import_data.py            # Import initial papers
│   ├── export_data.py            # Export finalized ground truth
│   └── requirements.txt
├── new_prompt/
│   └── cpmp_prompts_schemas.py    # Required extraction schema definitions
└── README.md
```

The tree lists **required/expected paths**, not a guarantee that every file is in a particular copy of this repository. Other helpers in `visualization/` support alignment, field options, PDF display, testing, and review history. Data directories are intentionally omitted from this diagram.

## Local installation (WSL / Linux)

From the project root:

```bash
cd /home/etica/Project/updated_microstructure_xu

# Activate your existing Python environment, e.g.:
conda activate py312

pip install -r visualization/requirements.txt
```

Start MongoDB using your existing local installation or Docker configuration. Check the MongoDB URI, database name, PDF directories, and JSON directory in `visualization/database.py` and `visualization/config.py` before importing data. The application must be able to access the paths from the environment where Streamlit is running.

If your input files are configured and MongoDB is accessible:

```bash
python visualization/import_data.py
```

Launch the application in local administrator mode:

```bash
AUTH_MODE=local \
LOCAL_ROLE=admin \
LOCAL_REVIEWER_ID=admin \
LOCAL_USER_NAME="Project Administrator" \
streamlit run visualization/main_app.py
```

Launch as a local expert (in a separate application instance or after stopping the first one):

```bash
AUTH_MODE=local \
LOCAL_ROLE=expert \
LOCAL_REVIEWER_ID=expert_a \
LOCAL_USER_NAME="Expert A" \
streamlit run visualization/main_app.py
```

Streamlit normally opens at `http://localhost:8501`. If that port is occupied, stop the other instance or explicitly choose a different port with `--server.port 8502`.

**Important:** `AUTH_MODE=local` identifies a user through environment variables; it is intended for a trusted local environment, not as secure authentication for a publicly exposed server.

## Authentication and roles

The application supports two modes:

- **Local mode:** Set `AUTH_MODE=local`, `LOCAL_ROLE`, `LOCAL_REVIEWER_ID`, and optionally `LOCAL_USER_NAME` before launching Streamlit.
- **Google sign-in mode:** Set `AUTH_MODE=google` and configure Streamlit authentication and authorized accounts in a private `.streamlit/secrets.toml` file. See Streamlit's OpenID Connect authentication documentation for client credentials, redirect URI, and metadata settings. The application's `auth.py` also expects an `[access]` mapping containing authorized account entries with `email`, `role`, `name`, and `reviewer_id` (for experts).

The project defines reviewer IDs `admin`, `expert_a`, `expert_b`, and `expert_c` in `reviewer_config.py`. Change that configuration to match the intended research team.

Never commit Google OAuth secrets, session cookie secrets, private email allowlists, or other credentials.

## Working across multiple computers

The **Review Exchange** page supports an offline-style file-transfer workflow without requiring every expert to access the administrator's MongoDB instance:

1. The administrator assigns papers and exports a reviewer-specific `*_tasks.zip` package.
2. The expert runs their own local instance using the matching `LOCAL_REVIEWER_ID` and imports the ZIP.
3. The expert reviews the papers, saves progress, and submits completed reviews.
4. The expert exports a `*_reviews.json` file and sends it to the administrator using an approved secure sharing channel.
5. The administrator selects the expected reviewer and imports the review JSON.

Task packages contain original extraction data and embedded PDF content; handle them according to your institution's data-sharing and copyright requirements. Package checks include reviewer identity and hashes of source/review data, but do not replace secure transport or access control.

## Evaluation

After the administrator finalizes a paper's ground truth, the **Paper Evaluation** page supports:

- Manual confirmation of material and testing-record alignment between model output and reference data.
- Configurable relative numerical tolerance (default: exact numerical comparison).
- Overall Precision, Recall, F1 score, Accuracy, and an alternative accuracy excluding jointly absent fields.
- TP, FP, FN, and TN counts; field-level results and categorized extraction metrics.
- Numeric error summaries by field, and CSV export of evaluation details/category metrics.
- Persisted evaluation results keyed to source data, alignment decisions, settings, and evaluation version.

The evaluation configuration defines excluded auxiliary fields/sections and treats `Not Reported` as the missing-value marker. Interpret metrics using the definitions implemented in `evaluation.py`, rather than assuming they represent general-purpose classification performance.

## Data export and tests

Export finalized ground-truth JSON files to the configured ground-truth directory:

```bash
python visualization/export_data.py
```

Run the included evaluation smoke test (once all required modules are present):

```bash
python visualization/test_evaluation.py
```

## Privacy and reproducibility

Before publishing the repository:

- Keep `.streamlit/secrets.toml`, `.env` files, database volumes/backups, and credentials outside Git.
- Do not publish licensed research PDFs, confidential extracted data, individual review packages, or identifiable reviewer histories unless sharing is authorized.
- Use the repository `.gitignore` and review `git status` before committing.
- Include the extraction schema module needed by `schema_adapter.py`; the interface cannot validate papers without that dependency.
- Document any institution-specific MongoDB, Docker, directory, or deployment settings separately if collaborators need to reproduce the environment.

## Research scope

This application is designed for structured materials-science extraction records, including composition, processing, microstructure, test conditions, mechanical properties, and provenance. It can be adapted to other schemas, but that requires updating the schema adapter, field widgets, validators, and evaluation configuration.

## License

No license is specified here. Add a `LICENSE` file if you intend to grant reuse or redistribution rights. Without an explicit license, standard copyright restrictions apply.
