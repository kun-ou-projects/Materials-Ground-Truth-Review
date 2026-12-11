
import os
from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent


# Original extracted JSON
JSON_DIR = PROJECT_ROOT / "new_prompt" / "results"


# Original PDF directories
PDF_DIRS = [
    PROJECT_ROOT / "new_prompt" / "test_papers",
    PROJECT_ROOT / "papers"
]


# Ground truth output
GROUND_TRUTH_DIR = PROJECT_ROOT / "ground_truth"


# MongoDB configuration
MONGODB_URI = os.getenv(
    "MONGODB_URI",
    "mongodb://localhost:27017/"
)

DATABASE_NAME = os.getenv(
    "DATABASE_NAME",
    "materials_review"
)
