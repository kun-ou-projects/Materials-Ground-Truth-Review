
import math

from evaluation import (
    evaluate_paper,
    calculate_metrics
)


predicted = {
    "Material A": {
        "microstructure": {
            "Microstructural_Features": {
                "Grain_Size_nm": 25,
                "Void_Size_nm": 100,
                "Grain_Aspect_Ratio": "Not Reported",
                "Void_Aspect_Ratio": "Not Reported",
                "Dislocation_Density_per_m2": 1e14
            }
        }
    }
}


ground_truth = {
    "Material A": {
        "microstructure": {
            "Microstructural_Features": {
                "Grain_Size_nm": 25,
                "Void_Size_nm": 120,
                "Grain_Aspect_Ratio": 2.5,
                "Void_Aspect_Ratio": "Not Reported",
                "Dislocation_Density_per_m2": "Not Reported"
            }
        }
    }
}


rows = evaluate_paper(
    predicted,
    ground_truth
)

metrics = calculate_metrics(rows)

for row in rows:

    print(
        row["Field"],
        row["Result"]
    )

print("\nMetrics:")

for key, value in metrics.items():

    print(f"{key}: {value}")


assert metrics["TP"] == 1
assert metrics["FP"] == 2
assert metrics["FN"] == 2
assert metrics["TN"] == 1

assert math.isclose(
    metrics["Precision"],
    1 / 3
)

assert math.isclose(
    metrics["Recall"],
    1 / 3
)

assert math.isclose(
    metrics["F1"],
    1 / 3
)

assert math.isclose(
    metrics["Accuracy"],
    2 / 5
)

print("\nAll evaluation tests passed.")
