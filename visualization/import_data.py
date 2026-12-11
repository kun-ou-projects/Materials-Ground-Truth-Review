import json
from datetime import datetime, timezone

from config import JSON_DIR, PDF_DIRS
from database import collection


def find_pdf(paper_id):
    for folder in PDF_DIRS:
        if folder.exists():
            for pdf in folder.rglob("*.pdf"):
                if pdf.stem.casefold() == paper_id.casefold():
                    return str(pdf.resolve())

    return None


json_files = sorted(JSON_DIR.glob("*_validated.json"))

print(f"Found {len(json_files)} JSON files.")

for file in json_files:

    paper_id = file.stem.removesuffix("_validated")

    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)

    pdf_path = find_pdf(paper_id)

    document = {
        "paper_id": paper_id,
        "json_path": str(file.resolve()),
        "pdf_path": pdf_path,
        "original_data": data,
        "draft_data": None,
        "ground_truth": None,
        "status": "pending",
        "reviewer": None,
        "revision": 0,
        "history": [],
        "created_at": datetime.now(timezone.utc)
    }

    result = collection.update_one(
        {"paper_id": paper_id},
        {"$setOnInsert": document},
        upsert=True
    )

    if result.upserted_id:
        print(f"[Imported] {paper_id}")
    else:
        print(f"[Skipped] {paper_id}")

    if pdf_path is None:
        print("  Warning: Matching PDF not found.")

print("Import completed.")
print(f"Total papers: {collection.count_documents({})}")