
import json

from config import GROUND_TRUTH_DIR
from database import final_ground_truth


GROUND_TRUTH_DIR.mkdir(
    parents=True,
    exist_ok=True
)

count = 0

for paper in final_ground_truth.find({}):

    filename = (
        paper["paper_id"]
        + "_ground_truth.json"
    )

    output_path = (
        GROUND_TRUTH_DIR / filename
    )

    if output_path.exists():

        print(
            f"[Skipped existing] {filename}"
        )

        continue

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            paper["ground_truth"],
            f,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    count += 1

    print(f"[Exported] {filename}")


print(f"\nTotal exported: {count}")

print(
    f"Output directory: {GROUND_TRUTH_DIR}"
)
