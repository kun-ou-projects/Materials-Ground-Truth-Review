
from pymongo import MongoClient
from config import MONGODB_URI, DATABASE_NAME


client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=5000
)

db = client[DATABASE_NAME]


# Original papers
collection = db["papers"]

collection.create_index(
    "paper_id",
    unique=True
)


# Independent expert reviews
expert_reviews = db["expert_reviews"]

expert_reviews.create_index(
    [
        ("paper_id", 1),
        ("reviewer_id", 1)
    ],
    unique=True
)


# Final adjudicated ground truth
final_ground_truth = db["final_ground_truth"]

final_ground_truth.create_index(
    "paper_id",
    unique=True
)

# LLM extraction evaluation results
evaluation_results = db["evaluation_results"]

evaluation_results.create_index(
    [
        ("paper_id", 1),
        ("evaluation_key", 1)
    ],
    unique=True
)
