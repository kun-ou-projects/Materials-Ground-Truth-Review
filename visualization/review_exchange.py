
import json
import hashlib
import base64
import os

from pathlib import Path
from datetime import datetime, timezone

from database import (
    collection as papers,
    expert_reviews,
    final_ground_truth
)

from config import PROJECT_ROOT

from reviewer_config import REVIEWERS

from validator import validate_paper


EXCHANGE_VERSION = "1.0"

EXCHANGE_DIR = PROJECT_ROOT / "review_exchange"

EXCHANGE_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def now():

    return datetime.now(timezone.utc)


def data_hash(data):

    return hashlib.sha256(
        json.dumps(
            data,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def json_bytes(data):

    return json.dumps(
        data,
        ensure_ascii=False,
        indent=2,
        allow_nan=False,
        default=str
    ).encode("utf-8")


def check_reviewer(reviewer_id):

    if reviewer_id not in REVIEWERS:

        raise ValueError(
            f"Unknown reviewer: {reviewer_id}"
        )


def check_package(package, package_type):

    if package.get("version") != EXCHANGE_VERSION:

        raise ValueError(
            "Unsupported package version."
        )

    if package.get("type") != package_type:

        raise ValueError(
            "Invalid package type."
        )

    check_reviewer(package["reviewer_id"])

    if not isinstance(package.get("papers"), list):

        raise ValueError(
            "Invalid papers list."
        )


def check_local_reviewer(reviewer_id):

    if os.getenv("AUTH_MODE") == "local":

        if (
            os.getenv("LOCAL_ROLE") == "expert"
            and reviewer_id != os.getenv(
                "LOCAL_REVIEWER_ID"
            )
        ):

            raise PermissionError(
                "Package belongs to another reviewer."
            )


def check_admin():

    if (
        os.getenv("AUTH_MODE") == "local"
        and os.getenv("LOCAL_ROLE") != "admin"
    ):

        raise PermissionError(
            "Administrator permission required."
        )


def export_tasks(reviewer_id):

    check_admin()
    check_reviewer(reviewer_id)

    items = []

    query = {
        "assigned_reviewers": reviewer_id
    }

    for paper in papers.find(query):

        paper_id = paper["paper_id"]

        if final_ground_truth.find_one(
            {"paper_id": paper_id}
        ):

            continue

        pdf_path = Path(
            paper["pdf_path"]
        )

        if not pdf_path.is_file():

            raise FileNotFoundError(
                f"PDF not found: {paper_id}"
            )

        pdf_data = pdf_path.read_bytes()

        original = paper["original_data"]

        items.append({
            "paper_id": paper_id,

            "original_data": original,

            "original_hash": data_hash(
                original
            ),

            "pdf_base64": base64.b64encode(
                pdf_data
            ).decode("ascii"),

            "pdf_hash": hashlib.sha256(
                pdf_data
            ).hexdigest()
        })

    if not items:

        raise ValueError(
            "No assigned unfinished papers."
        )

    package = {
        "version": EXCHANGE_VERSION,
        "type": "review_tasks",
        "reviewer_id": reviewer_id,
        "created_at": now().isoformat(),
        "papers": items
    }

    return package


def import_tasks(package):

    check_package(
        package,
        "review_tasks"
    )

    reviewer_id = package["reviewer_id"]

    check_local_reviewer(reviewer_id)

    imported = []
    skipped = []

    for item in package["papers"]:

        paper_id = item["paper_id"]

        original = item["original_data"]

        if data_hash(original) != item["original_hash"]:

            raise ValueError(
                f"JSON hash mismatch: {paper_id}"
            )

        pdf_data = base64.b64decode(
            item["pdf_base64"],
            validate=True
        )

        if hashlib.sha256(
            pdf_data
        ).hexdigest() != item["pdf_hash"]:

            raise ValueError(
                f"PDF hash mismatch: {paper_id}"
            )

        existing = papers.find_one({
            "paper_id": paper_id
        })

        if existing is not None:

            if data_hash(
                existing["original_data"]
            ) != item["original_hash"]:

                raise ValueError(
                    f"Conflicting original data: "
                    f"{paper_id}"
                )

            if reviewer_id not in existing.get(
                "assigned_reviewers", []
            ):

                raise ValueError(
                    f"Conflicting assignment: "
                    f"{paper_id}"
                )

            skipped.append(paper_id)

            continue

        # Safe local filename, independent
        # of the source computer's path.

        safe_name = hashlib.sha256(
            paper_id.encode("utf-8")
        ).hexdigest()

        pdf_dir = PROJECT_ROOT / "papers"

        json_dir = (
            PROJECT_ROOT
            / "new_prompt"
            / "results"
        )

        pdf_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        json_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        pdf_path = pdf_dir / f"{safe_name}.pdf"

        json_path = (
            json_dir
            / f"{safe_name}_validated.json"
        )

        pdf_path.write_bytes(pdf_data)

        json_path.write_bytes(
            json_bytes(original)
        )

        document = {
            "paper_id": paper_id,

            "pdf_path": str(pdf_path),

            "json_path": str(json_path),

            "original_data": original,

            "assigned_reviewers": [
                reviewer_id
            ],

            "required_reviews": 1,

            "status": "pending",

            "revision": 0,

            "draft_data": None,

            "ground_truth": None,

            "field_statuses": {},

            "history": [],

            "created_at": now()
        }

        papers.update_one(
            {"paper_id": paper_id},

            {"$setOnInsert": document},

            upsert=True
        )

        imported.append(paper_id)

    return {
        "imported": imported,
        "skipped": skipped
    }


def export_reviews(reviewer_id):

    check_reviewer(reviewer_id)

    check_local_reviewer(reviewer_id)

    items = []

    query = {
        "reviewer_id": reviewer_id,
        "status": "reviewed"
    }

    for review in expert_reviews.find(query):

        paper_id = review["paper_id"]

        paper = papers.find_one({
            "paper_id": paper_id
        })

        if paper is None:

            continue

        if reviewer_id not in paper.get(
            "assigned_reviewers", []
        ):

            continue

        reviewed_data = review.get(
            "ground_truth"
        )

        if reviewed_data is None:

            continue

        items.append({
            "paper_id": paper_id,

            "original_hash": data_hash(
                paper["original_data"]
            ),

            "reviewed_data": reviewed_data,

            "reviewed_hash": data_hash(
                reviewed_data
            ),

            "field_statuses": review.get(
                "field_statuses", {}
            ),

            "history": review.get(
                "history", []
            ),

            "revision": review.get(
                "revision", 0
            )
        })

    if not items:

        raise ValueError(
            "No submitted reviews available."
        )

    return {
        "version": EXCHANGE_VERSION,

        "type": "expert_reviews",

        "reviewer_id": reviewer_id,

        "exported_at": now().isoformat(),

        "papers": items
    }


def import_reviews(
    package,
    imported_by,
    expected_reviewer
):

    check_admin()

    check_package(
        package,
        "expert_reviews"
    )

    reviewer_id = package["reviewer_id"]

    if reviewer_id != expected_reviewer:

        raise ValueError(
            "Reviewer identity mismatch."
        )

    imported = []
    skipped = []
    rejected = []

    for item in package["papers"]:

        paper_id = item["paper_id"]

        paper = papers.find_one({
            "paper_id": paper_id
        })

        if paper is None:

            rejected.append({
                "paper_id": paper_id,
                "reason": "Unknown paper"
            })

            continue

        if reviewer_id not in paper.get(
            "assigned_reviewers", []
        ):

            rejected.append({
                "paper_id": paper_id,
                "reason": "Reviewer not assigned"
            })

            continue

        if final_ground_truth.find_one(
            {"paper_id": paper_id}
        ):

            rejected.append({
                "paper_id": paper_id,
                "reason": "Already finalized"
            })

            continue

        if data_hash(
            paper["original_data"]
        ) != item["original_hash"]:

            rejected.append({
                "paper_id": paper_id,
                "reason": "Original data mismatch"
            })

            continue

        reviewed_data = item["reviewed_data"]

        if data_hash(
            reviewed_data
        ) != item["reviewed_hash"]:

            rejected.append({
                "paper_id": paper_id,
                "reason": "Reviewed data hash mismatch"
            })

            continue

        issues = validate_paper(reviewed_data)

        errors = [
            issue for issue in issues

            if str(
                issue.get("Level", "")
            ).lower() == "error"
        ]

        if errors:

            rejected.append({
                "paper_id": paper_id,
                "reason": "Schema validation failed",
                "errors": errors
            })

            continue

        key = {
            "paper_id": paper_id,
            "reviewer_id": reviewer_id
        }

        existing = expert_reviews.find_one(key)

        if existing is not None:

            if (
                existing.get("status") == "reviewed"

                and existing.get("ground_truth")
                is not None

                and data_hash(
                    existing["ground_truth"]
                ) == item["reviewed_hash"]
            ):

                skipped.append(paper_id)

                continue

            if existing.get("status") != "pending":

                rejected.append({
                    "paper_id": paper_id,

                    "reason": (
                        "Existing review will "
                        "not be overwritten"
                    )
                })

                continue

        document = {
            **key,

            "pdf_path": paper["pdf_path"],

            "json_path": paper["json_path"],

            "original_data": paper["original_data"],

            "draft_data": reviewed_data,

            "ground_truth": reviewed_data,

            "field_statuses": item.get(
                "field_statuses", {}
            ),

            "history": item.get(
                "history", []
            ),

            "status": "reviewed",

            "reviewer": f"local:{reviewer_id}",

            "source_revision": item.get(
                "revision", 0
            ),

            "imported_by": imported_by,

            "imported_at": now(),

            "updated_at": now(),

            "exchange_version": EXCHANGE_VERSION
        }

        if existing is None:

            result = expert_reviews.update_one(
                key,

                {
                    "$setOnInsert": {
                        **document,
                        "revision": 1,
                        "created_at": now()
                    }
                },

                upsert=True
            )

            saved = (
                result.upserted_id is not None
            )

        else:

            result = expert_reviews.update_one(
                {
                    **key,

                    "revision": existing["revision"],

                    "status": "pending"
                },

                {
                    "$set": document,
                    "$inc": {"revision": 1}
                }
            )

            saved = (
                result.modified_count == 1
            )

        if saved:

            imported.append(paper_id)

        else:

            rejected.append({
                "paper_id": paper_id,
                "reason": "Concurrent update"
            })

    return {
        "imported": imported,
        "skipped": skipped,
        "rejected": rejected
    }
