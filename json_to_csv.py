#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Combine *_validated.json into ONE wide CSV:
one row per (Source_File, Material) containing composition, processing,
microstructure, and properties.

Usage:
  python json_to_csv.py \
    --input test/result_test2 \
    --output test/result_test2/one_table.csv
"""

import argparse
import json
import os
import sys
import glob
from typing import Any, Dict, List
import pandas as pd

# ---- column layout (single table) ----
COLS = [
    "Source_File",
    "Material",

    # Composition.*
    "Composition.Fe","Composition.Ni","Composition.Co","Composition.Mn","Composition.Cr",
    "Composition.Al","Composition.Ti","Composition.Cu","Composition.Si","Composition.V",
    "Composition.Nb","Composition.B","Composition.Mo","Composition.Ta","Composition.Other",

    # Processing.*
    "Processing.Zero_Processing","Processing.Homogenization",
    "Processing.Homogenization_Temperature","Processing.Homogenization_Time",
    "Processing.Rolling","Processing.Rolling_Temperature","Processing.Rolling_Percent",
    "Processing.Recrystallization","Processing.Recrystallization_Temperature","Processing.Recrystallization_Time",
    "Processing.Aging","Processing.Aging_Temperature","Processing.Aging_Time",
    "Processing.Additional_Processing",

    # Source texts (composition/processing)
    "Composition_Source_Text","Processing_Source_Text",

    # Microstructure: Matrix & Precipitates
    "Microstructure.Matrix.Type","Microstructure.Matrix.Matrix_Volume_Percentage",
    "Microstructure.First_Precipitate.Type","Microstructure.First_Precipitate.Precipitate_Size","Microstructure.First_Precipitate.Precipitate_Volume_Percentage",
    "Microstructure.Second_Precipitate.Type","Microstructure.Second_Precipitate.Precipitate_Size","Microstructure.Second_Precipitate.Precipitate_Volume_Percentage",
    "Microstructure.Third_Precipitate.Type","Microstructure.Third_Precipitate.Precipitate_Size","Microstructure.Third_Precipitate.Precipitate_Volume_Percentage",
    "Microstructure.Additional_Phases",
    "Microstructure.microstructure_phases_source_text",

    # Microstructural_Features.*
    "Microstructure.Features.Grain_Size_nm",
    "Microstructure.Features.Grain_Aspect_Ratio",
    "Microstructure.Features.Grain_Boundary_Density_per_m",
    "Microstructure.Features.Texture_Coefficient_or_Intensity",
    "Microstructure.Features.Void_Size_nm",
    "Microstructure.Features.Void_Density_or_Porosity",
    "Microstructure.Features.Void_Aspect_Ratio",
    "Microstructure.Features.Point_Defect_Density",
    "Microstructure.Features.Dislocation_Density_per_m2",
    "Microstructure.Features.Stacking_Fault_Density_per_m",
    "Microstructure.Features.Twin_Boundary_Density_per_m",
    "Microstructure.Features.Shear_Band_Volume_Fraction",
    "Microstructure.Features.Kink_Band_Volume_Fraction",
    "Microstructure.Features.Chemical_Short_Range_Order",
    "Microstructure.Features.Lattice_Distortion",
    "Microstructure.Features.microstructure_features_source_text",

    # Properties — Room temp
    "Properties.Room_Temperature.Ultimate_Tensile_Strength",
    "Properties.Room_Temperature.Ultimate_Compressive_Strength",
    "Properties.Room_Temperature.Tensile_Yield_Strength",
    "Properties.Room_Temperature.Compressive_Yield_Strength",
    "Properties.Room_Temperature.Hardness",
    "Properties.Room_Temperature.Tensile_Ductility",
    "Properties.Room_Temperature.Compressive_Ductility",
    "Properties.Room_Temperature.Additional_Properties",

    # Properties — Non-room temp
    "Properties.Non_Room_Temperature.Cryo_HT_Strength_Temperature",
    "Properties.Non_Room_Temperature.Cryo_HT_Strength",
    "Properties.Non_Room_Temperature.Cryo_HT_Ductility",
    "Properties.Non_Room_Temperature.Temperature_Dependent_Properties",
    "Properties.Non_Room_Temperature.Additional_Properties",

    # Other + Source
    "Properties.Other_Properties",
    "Properties.Properties_Source_Text",
]

# ---- helpers ----
def get(d: Dict[str, Any], path: str, default=None):
    cur = d
    for key in path.split("."):
        if isinstance(cur, list):
            try:
                cur = cur[int(key)]
                continue
            except Exception:
                return default
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur

def jdump(v: Any):
    """dump nested object/list to JSON string for a single CSV cell"""
    if isinstance(v, (dict, list, set)):
        try:
            return json.dumps(v, ensure_ascii=False)
        except Exception:
            return str(v)
    return v

def discover(input_path: str) -> List[str]:
    if os.path.isfile(input_path):
        return [input_path]
    return sorted(glob.glob(os.path.join(input_path, "*_validated.json")))

# ---- row build ----
def build_row(source_file: str, mat_id: str, mat_obj: Dict[str, Any]) -> Dict[str, Any]:
    row = {c: None for c in COLS}
    row["Source_File"] = source_file

    cp = mat_obj.get("composition_processing", {}) if isinstance(mat_obj, dict) else {}
    ph = mat_obj.get("phases", {}) if isinstance(mat_obj, dict) else {}
    pr = mat_obj.get("properties", {}) if isinstance(mat_obj, dict) else {}

    row["Material"] = get(cp, "Material") or mat_id

    # Composition.*
    for ele in ["Fe","Ni","Co","Mn","Cr","Al","Ti","Cu","Si","V","Nb","B","Mo","Ta"]:
        row[f"Composition.{ele}"] = get(cp, f"Composition.{ele}")
    row["Composition.Other"] = jdump(get(cp, "Composition.Other"))

    # Processing.*
    for key in [
        "Zero_Processing","Homogenization","Homogenization_Temperature","Homogenization_Time",
        "Rolling","Rolling_Temperature","Rolling_Percent",
        "Recrystallization","Recrystallization_Temperature","Recrystallization_Time",
        "Aging","Aging_Temperature","Aging_Time"
    ]:
        row[f"Processing.{key}"] = get(cp, f"Processing.{key}")
    row["Processing.Additional_Processing"] = jdump(get(cp, "Processing.Additional_Processing"))

    row["Composition_Source_Text"] = get(cp, "Composition_Source_Text")
    row["Processing_Source_Text"] = get(cp, "Processing_Source_Text")

    # Microstructure.*
    row["Microstructure.Matrix.Type"] = get(ph, "Matrix.Type")
    row["Microstructure.Matrix.Matrix_Volume_Percentage"] = get(ph, "Matrix.Matrix_Volume_Percentage")

    for pfx in ["First_Precipitate","Second_Precipitate","Third_Precipitate"]:
        row[f"Microstructure.{pfx}.Type"] = get(ph, f"{pfx}.Type")
        row[f"Microstructure.{pfx}.Precipitate_Size"] = get(ph, f"{pfx}.Precipitate_Size")
        row[f"Microstructure.{pfx}.Precipitate_Volume_Percentage"] = get(ph, f"{pfx}.Precipitate_Volume_Percentage")

    row["Microstructure.Additional_Phases"] = jdump(get(ph, "Additional_Phases"))
    row["Microstructure.microstructure_phases_source_text"] = get(ph, "microstructure_phases_source_text")

    # Features
    fmap = {
        "Grain_Size_nm":"Microstructural_Features.Grain_Size_nm",
        "Grain_Aspect_Ratio":"Microstructural_Features.Grain_Aspect_Ratio",
        "Grain_Boundary_Density_per_m":"Microstructural_Features.Grain_Boundary_Density_per_m",
        "Texture_Coefficient_or_Intensity":"Microstructural_Features.Texture_Coefficient_or_Intensity",
        "Void_Size_nm":"Microstructural_Features.Void_Size_nm",
        "Void_Density_or_Porosity":"Microstructural_Features.Void_Density_or_Porosity",
        "Void_Aspect_Ratio":"Microstructural_Features.Void_Aspect_Ratio",
        "Point_Defect_Density":"Microstructural_Features.Point_Defect_Density",
        "Dislocation_Density_per_m2":"Microstructural_Features.Dislocation_Density_per_m2",
        "Stacking_Fault_Density_per_m":"Microstructural_Features.Stacking_Fault_Density_per_m",
        "Twin_Boundary_Density_per_m":"Microstructural_Features.Twin_Boundary_Density_per_m",
        "Shear_Band_Volume_Fraction":"Microstructural_Features.Shear_Band_Volume_Fraction",
        "Kink_Band_Volume_Fraction":"Microstructural_Features.Kink_Band_Volume_Fraction",
        "Chemical_Short_Range_Order":"Microstructural_Features.Chemical_Short_Range_Order",
        "Lattice_Distortion":"Microstructural_Features.Lattice_Distortion",
        "microstructure_features_source_text":"Microstructural_Features.microstructure_features_source_text",
    }
    for k, path in fmap.items():
        row[f"Microstructure.Features.{k}"] = get(ph, path)

    # Properties.*
    # Room temp
    for k in ["Ultimate_Tensile_Strength","Ultimate_Compressive_Strength",
              "Tensile_Yield_Strength","Compressive_Yield_Strength",
              "Hardness","Tensile_Ductility","Compressive_Ductility"]:
        row[f"Properties.Room_Temperature.{k}"] = get(pr, f"Room_Temperature.{k}")
    row["Properties.Room_Temperature.Additional_Properties"] = jdump(get(pr, "Room_Temperature.Additional_Properties"))

    # Non-room temp
    for k in ["Cryo_HT_Strength_Temperature","Cryo_HT_Strength","Cryo_HT_Ductility"]:
        row[f"Properties.Non_Room_Temperature.{k}"] = get(pr, f"Non_Room_Temperature.{k}")
    row["Properties.Non_Room_Temperature.Temperature_Dependent_Properties"] = jdump(get(pr, "Non_Room_Temperature.Temperature_Dependent_Properties"))
    row["Properties.Non_Room_Temperature.Additional_Properties"] = jdump(get(pr, "Non_Room_Temperature.Additional_Properties"))

    row["Properties.Other_Properties"] = jdump(get(pr, "Other_Properties"))
    row["Properties.Properties_Source_Text"] = get(pr, "Properties_Source_Text")

    return row

# ---- main ----
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="Directory or a single *_validated.json")
    ap.add_argument("--output", required=True, help="Output CSV file path")
    args = ap.parse_args()

    files = discover(args.input)
    if not files:
        print(f"[ERR] no *_validated.json under {args.input}", file=sys.stderr)
        sys.exit(1)

    rows: List[Dict[str, Any]] = []
    for fp in files:
        base = os.path.basename(fp)
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[WARN] skip {base}: {e}", file=sys.stderr)
            continue

        if not isinstance(data, dict):
            print(f"[WARN] unexpected JSON root in {base} (not dict), skip.", file=sys.stderr)
            continue

        for mat_id, mat_obj in data.items():
            if not isinstance(mat_obj, dict):
                continue
            rows.append(build_row(base, mat_id, mat_obj))

    df = pd.DataFrame(rows, columns=COLS)
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"[OK] saved: {args.output} (rows={len(df)})")

if __name__ == "__main__":
    main()
