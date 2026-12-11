
# Crystal structure classification
STRUCTURE_CODES = {
    0: "None",
    1: "L1₂",
    2: "γ″ (gamma double prime)",
    3: "B2",
    4: "η (eta)",
    5: "L2₁",
    6: "σ (sigma)",
    7: "BCC",
    8: "FCC",
    9: "μ (mu)",
    10: "HCP",
    11: "Laves",
    12: "ε (epsilon)",
    13: "γ′ (gamma prime)",
    14: "D0₁₉",
    15: "A2",
    16: "δ (delta)",
    17: "Others",
    "Not Reported": "Not Reported"
}


# Plastic deformation mechanism classification
MECHANISM_CODES = {
    1: "Dislocation slip (unspecified)",
    2: "Planar slip",
    3: "Wavy slip / cross-slip",
    4: "Deformation twinning (TWIP)",
    5: "Phase transformation (TRIP)",
    6: "Stacking-fault- or partial-dislocation-mediated plasticity",
    7: "Precipitate shearing",
    8: "Orowan bypassing (dislocation looping)",
    9: "Shear banding",
    10: "Kink banding",
    11: "Grain boundary sliding",
    12: "Dislocation creep",
    13: "Diffusional creep",
    14: "Dynamic recrystallization",
    15: "Amorphization",
    16: "Others",
    None: "Not Reported"
}


# Temperature categories
TEMPERATURE_CODES = {
    1: "Cryogenic Temperature",
    2: "Low Temperature",
    3: "Room Temperature",
    4: "Elevated Temperature",
    "Not Reported": "Not Reported"
}


# Binary fields
BINARY_CODES = {
    0: "No",
    1: "Yes",
    "Not Reported": "Not Reported"
}


WORKING_CONDITIONS = {
    "hot working": "Hot Working",
    "cold working": "Cold Working",
    "Not Reported": "Not Reported"
}


FIGURE_TYPES = {
    "annotated": "Annotated in Figure",
    "read_from_plot": "Read from Plot"
}


def get_field_options(path):

    if not path:
        return None

    field = str(path[-1])

    if field in [
        "Matrix_1_Code",
        "Matrix_2_Code",
        "Matrix_3_Code",
        "Classification_Code"
    ]:
        return STRUCTURE_CODES

    if field.endswith("_Mechanism_Code"):
        return MECHANISM_CODES

    if field == "Temperature_Category":
        return TEMPERATURE_CODES

    if field in [
        "Additive_Manufacturing",
        "HIP",
        "In_Situ_Characterization"
    ]:
        return BINARY_CODES

    if field == "Working_Condition":
        return WORKING_CONDITIONS

    if (
        field == "Type"
        and "Figure_Derived_Fields" in path
    ):
        return FIGURE_TYPES

    return None
