
from datetime import datetime, timezone

from database import (
    collection as papers,
    expert_reviews,
    final_ground_truth
)

from reviewer_config import (
    REVIEWERS,
    DEFAULT_REVIEWER
)


def initialize_assignments():

    papers.update_many(
        {
            "assigned_reviewers": {
                "$exists": False
            }
        },
        {
            "$set": {
                "assigned_reviewers": [
                    DEFAULT_REVIEWER
                ],
                "required_reviews": 1,
                "assignment_updated_at": datetime.now(
                    timezone.utc
                )
            }
        }
    )


def get_assigned_papers(reviewer_id):

    return list(
        papers.find({
            "assigned_reviewers": reviewer_id
        }).sort("paper_id", 1)
    )


def save_assignment(
    paper_id,
    reviewer_ids
):

    reviewer_ids = list(
        dict.fromkeys(reviewer_ids)
    )

    invalid_reviewers = [
        reviewer_id
        for reviewer_id in reviewer_ids
        if reviewer_id not in REVIEWERS
    ]

    if invalid_reviewers:
        raise ValueError(
            f"Unknown reviewers: {invalid_reviewers}"
        )

    if final_ground_truth.find_one({
        "paper_id": paper_id
    }):

        raise ValueError(
            "Cannot change assignments after "
            "final Ground Truth has been saved."
        )

    result = papers.update_one(
        {"paper_id": paper_id},
        {
            "$set": {
                "assigned_reviewers": reviewer_ids,
                "required_reviews": len(reviewer_ids),
                "assignment_updated_at": datetime.now(
                    timezone.utc
                )
            }
        }
    )

    if result.matched_count == 0:
        raise ValueError("Paper not found.")


def get_assignment_progress(paper_id):

    paper = papers.find_one({
        "paper_id": paper_id
    })

    if paper is None:
        raise ValueError("Paper not found.")

    assigned = paper.get(
        "assigned_reviewers", []
    )

    reviews = list(
        expert_reviews.find({
            "paper_id": paper_id,
            "reviewer_id": {
                "$in": assigned
            }
        })
    )

    completed = [
        r["reviewer_id"]
        for r in reviews
        if (
            r.get("status") == "reviewed"
            and r.get("ground_truth") is not None
        )
    ]

    required = len(assigned)

    final_exists = (
        final_ground_truth.find_one(
            {"paper_id": paper_id},
            {"_id": 1}
        ) is not None
    )

    if final_exists:
        status = "Finalized"

    elif required == 0:
        status = "Unassigned"

    elif len(completed) == required:
        status = "Ready for Finalization"

    elif any(
        r.get("status") in [
            "in_progress",
            "reviewed"
        ]
        for r in reviews
    ):
        status = "In Progress"

    else:
        status = "Pending"

    return {
        "assigned": assigned,
        "completed": completed,
        "required": required,
        "status": status
    }
