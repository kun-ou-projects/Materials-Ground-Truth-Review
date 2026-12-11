
import copy

from datetime import datetime, timezone

from database import collection as papers
from database import expert_reviews
from assignment_manager import (
    initialize_assignments
)


def initialize_reviews(reviewer_id):

    initialize_assignments()

    for paper in papers.find(
        {"assigned_reviewers": reviewer_id},
        {
            "paper_id": 1,
            "pdf_path": 1,
            "json_path": 1,
            "original_data": 1
        }
    ):

        document = {
            "paper_id": paper["paper_id"],
            "reviewer_id": reviewer_id,

            "pdf_path": paper.get("pdf_path"),
            "json_path": paper.get("json_path"),

            "original_data": copy.deepcopy(
                paper["original_data"]
            ),

            "draft_data": None,
            "ground_truth": None,

            "field_statuses": {},

            "status": "pending",
            "reviewer": reviewer_id,

            "revision": 0,
            "history": [],

            "created_at": datetime.now(
                timezone.utc
            )
        }

        expert_reviews.update_one(
            {
                "paper_id": paper["paper_id"],
                "reviewer_id": reviewer_id
            },
            {
                "$setOnInsert": document
            },
            upsert=True
        )


class ReviewerCollection:

    def __init__(self, reviewer_id):

        if not reviewer_id.strip():
            raise ValueError(
                "Reviewer ID cannot be empty."
            )

        self.reviewer_id = reviewer_id.strip()

    def scoped_query(self, query=None):

        assigned_ids = [
            paper["paper_id"]

            for paper in papers.find(
                {
                    "assigned_reviewers": self.reviewer_id
                },
                {
                    "paper_id": 1,
                    "_id": 0
                }
            )
        ]

        return {
            "$and": [
                query or {},
                {
                    "reviewer_id": self.reviewer_id
                },
                {
                    "paper_id": {
                        "$in": assigned_ids
                    }
                }
            ]
        }

    def find(self, query=None, projection=None):

        return expert_reviews.find(
            self.scoped_query(query),
            projection
        )

    def find_one(self, query=None, projection=None):

        return expert_reviews.find_one(
            self.scoped_query(query),
            projection
        )

    def count_documents(self, query=None):

        return expert_reviews.count_documents(
            self.scoped_query(query)
        )

    def update_one(self, query, update):

        paper_id = query.get("paper_id")

        if not paper_id:

            raise ValueError(
                "Paper ID is required for updates."
            )

        from database import final_ground_truth

        if final_ground_truth.find_one(
            {"paper_id": paper_id},
            {"_id": 1}
        ) is not None:

            raise PermissionError(
                "This paper has already been finalized."
            )

        assignment = papers.find_one(
            {
                "paper_id": paper_id,
                "assigned_reviewers": self.reviewer_id
            },
            {"_id": 1}
        )

        if assignment is None:

            raise PermissionError(
                "This paper is not assigned "
                "to the current reviewer."
            )

        return expert_reviews.update_one(
            self.scoped_query(query),
            update
        )

