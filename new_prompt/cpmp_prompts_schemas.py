"""
Prompts and JSON schemas for the CPMP extraction pipeline (v2).

Schemas are passed to JsonFixAgent as a *shape hint* (json.dumps(schema)).
Conventions:
  - A list in a schema holds the template for ONE item; the model repeats it as needed.
  - "Not Reported"  = the paper does not report the value (kept as a literal string).
  - 0 (code)        = no phase occupies that slot (structure codes only).
  - null            = the extraction output did not contain the field at all.
"""

# ---------------------------------------------------------------------------
# Shared type hints
# ---------------------------------------------------------------------------
NUM = 'number, or string (value with unit / range / "Not Reported"), or null'
TXT = 'string or "Not Reported" or null'
BOOL01 = '1 or 0 or "Not Reported"'
STEP = "integer, chronological order within this category (earliest = 1)"
GLOBAL_STEP = ('integer, position in the overall post-processing sequence across ALL '
               'categories (earliest = 1), or "Not Reported" if the order is unclear')
STRUCT_CODE = 'integer 0-17 (crystal structure code), or "Not Reported"'
MECH_CODE = 'integer 1-16, or null when the Name is "Not Reported"'


def _figure_fields(example_path):
    """List of values taken from figures. Values from text/tables are NOT listed."""
    return [{
        "Field": ("path of the field this value fills, relative to the object holding this list, "
                  "'/' between levels, 'Step N' for a processing-step item, e.g. "
                  f"'{example_path}'"),
        "Figure": 'figure label as given in the paper, e.g. "Fig. 3a"',
        "Type": '"annotated" (number printed in the figure) or "read_from_plot" (read off a curve/bar/axis)',
    }]

ELEMENTS = ["B", "Al", "Si", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Nb",
            "Mo", "Tc", "Ru", "Rh", "Hf", "Ta", "W", "Re", "Os", "Ir", "Zr"]


# ---------------------------------------------------------------------------
# 1. Composition & Processing schema
# ---------------------------------------------------------------------------
composition_processing_schema = {
    "Material": "string (unique name for this material / state)",
    "Composition_at%": {
        **{el: NUM for el in ELEMENTS},
        "Others": {
            "Elements": 'object or null, element -> at%, e.g. {"C": 0.5, "N": 0.1}',
            "Total": NUM,
        },
    },
    "Processing": {
        "Synthesis": {
            "Additive_Manufacturing": BOOL01,
            "Synthesis_Method": TXT,
            "Atmosphere": TXT,
            "Number_of_Remelts": NUM,
            "Holding_Time_min": NUM,
            "Holding_Temperature": NUM,
            "Melting_Thermal_Parameters": TXT,
            "Powder_Size_um": NUM,
            "AM_Power_W": NUM,
            "AM_Scan_Speed_mm_per_s": NUM,
            "AM_Layer_Thickness_um": NUM,
            "AM_Hatch_Spacing_mm": NUM,
            "AM_Powder_Particle_Size_um": NUM,
            "Other_Synthesis_Details": TXT,
        },
        "Post_Processing": {
            "Heat_Treatment": [{
                "Step": STEP,
                "Global_Step": GLOBAL_STEP,
                "Type": TXT,
                "Temperature_C": NUM,
                "Holding_Time_hr": NUM,
                "Cooling_Method": TXT,
                "Heating_Rate_C_per_s": NUM,
                "Cooling_Rate_C_per_s": NUM,
            }],
            "Hot_Cold_Working": [{
                "Step": STEP,
                "Global_Step": GLOBAL_STEP,
                "Working_Condition": '"hot working" or "cold working" or "Not Reported"',
                "Deformation_Type": TXT,
                "Temperature_C": NUM,
                "Holding_Time_hr": NUM,
                "Total_Reduction_or_Strain": NUM,
                "Cooling_Rate_C_per_s": NUM,
                "Strain_Rate_per_s": NUM,
                "Number_of_Passes": NUM,
                "Reduction_or_Strain_per_Pass": NUM,
            }],
            "Severe_Plastic_Deformation": [{
                "Step": STEP,
                "Global_Step": GLOBAL_STEP,
                "Type": TXT,
                "Cumulative_Strain_%": NUM,
                "Temperature_C": NUM,
                "Strain_Rate_per_s": NUM,
                "Number_of_Passes": NUM,
                "Applied_Pressure_MPa": NUM,
            }],
            "Surface_Treatment": [{
                "Step": STEP,
                "Global_Step": GLOBAL_STEP,
                "Type": TXT,
                "Temperature_or_Energy_Input": NUM,
                "Time_hr": NUM,
                "Process_Intensity": TXT,
                "Speed_mm_per_s": NUM,
                "Atmosphere": TXT,
                "Pressure_MPa": NUM,
            }],
            "HIP": {
                "HIP": BOOL01,
                "Global_Step": GLOBAL_STEP,
                "Temperature_C": NUM,
                "Pressure_MPa": NUM,
                "Holding_Time_hr": NUM,
                "Heating_Rate_C_per_s": NUM,
                "Cooling_Rate_C_per_s": NUM,
            },
            "Other_Post_Processing": [{
                "Step": STEP,
                "Global_Step": GLOBAL_STEP,
                "Method": TXT,
                "Parameters": "object, parameter name -> value with unit",
            }],
        },
    },
    "Figure_Derived_Fields": _figure_fields("Processing/Post_Processing/Heat_Treatment/Step 2/Temperature_C"),
    "Composition_Source_Text": "string",
    "Processing_Source_Text": "string",
}


# ---------------------------------------------------------------------------
# 2. Microstructure schema
# ---------------------------------------------------------------------------
def _precipitate():
    return {
        "Precipitate_Name": TXT,
        "Classification_Code": STRUCT_CODE,
        "Precipitate_Size_nm": NUM,
        "Precipitate_Volume_Percentage": NUM,
        "Precipitate_Chemical_Composition_at%": 'string in element-subscript notation, e.g. "Cu10Ni20Fe30", or "Not Reported"',
        "Morphology": TXT,
    }


microstructure_schema = {
    "Matrix": {
        "Matrix_1_Name": TXT, "Matrix_1_Code": STRUCT_CODE,
        "Matrix_2_Name": TXT, "Matrix_2_Code": STRUCT_CODE,
        "Matrix_3_Name": TXT, "Matrix_3_Code": STRUCT_CODE,
    },
    "First_Precipitate": _precipitate(),
    "Second_Precipitate": _precipitate(),
    "Third_Precipitate": _precipitate(),
    "Microstructural_Features": {
        "Grain_Size_nm": NUM,
        "Grain_Aspect_Ratio": NUM,
        "Grain_Boundary_Density_per_m": NUM,
        "Texture_Coefficient_or_Intensity": NUM,
        "Void_Size_nm": NUM,
        "Void_Density_or_Porosity": NUM,
        "Void_Aspect_Ratio": NUM,
        "Point_Defect_Density": NUM,
        "Dislocation_Density_per_m2": NUM,
        "Stacking_Fault_Density_per_m": NUM,
        "Twin_Boundary_Density_per_m": NUM,
        "Twin_Volume_Fraction": NUM,
        "Shear_Band_Volume_Fraction": NUM,
        "Kink_Band_Volume_Fraction": NUM,
        "Chemical_Short_Range_Order": NUM,
        "Lattice_Distortion": NUM,
    },
    "Figure_Derived_Fields": _figure_fields("Second_Precipitate/Precipitate_Size_nm"),
    "Microstructure_Source_Text": "string",
}


# ---------------------------------------------------------------------------
# 3. Properties & Mechanism schema (one material -> many records)
# ---------------------------------------------------------------------------
def _mechanism(rank):
    return {f"{rank}_Mechanism_Name": TXT, f"{rank}_Mechanism_Code": MECH_CODE}


properties_schema = {
    "Records": [{
        "Testing_Conditions": {
            "Temperature_Category": 'integer 1-4 (1 cryogenic, 2 low, 3 room, 4 elevated), or "Not Reported"',
            "Testing_Temperature_C": NUM,
            "Loading_Mode": TXT,
            "Strain_Rate_per_s": NUM,
            "Testing_Standard": TXT,
        },
        "Specimen_Geometry": {
            "Gauge_Length_mm": NUM,
            "Gauge_Diameter_mm": NUM,
            "Gauge_Width_mm": NUM,
            "Gauge_Thickness_mm": NUM,
            "Total_Specimen_Length_mm": NUM,
            "Compression_Indentation_Specimen_Diameter_mm": NUM,
            "Compression_Specimen_Height_mm": NUM,
            "Height_to_Diameter_Aspect_Ratio": NUM,
            "Other_Specimen_Dimensions": TXT,
        },
        "Mechanical_Properties": {
            "Strength": {
                "Ultimate_Tensile_Strength_MPa": NUM,
                "Ultimate_Compressive_Strength_MPa": NUM,
                "Ultimate_Shear_Strength_MPa": NUM,
                "Ultimate_Torsional_Strength_MPa": NUM,
                "Tensile_Yield_Strength_MPa": NUM,
                "Compressive_Yield_Strength_MPa": NUM,
                "Shear_Yield_Strength_MPa": NUM,
                "Torsional_Yield_Strength_MPa": NUM,
                "Hardness_HV": NUM,
            },
            "Ductility": {
                "Tensile_Ductility_%": NUM,
                "Compressive_Ductility_%": NUM,
                "Shear_Ductility_%": NUM,
                "Torsional_Ductility_%": NUM,
                "Elongation_%": NUM,
                "Reduction_in_Area_%": NUM,
                "Strain_Hardening_Exponent": NUM,
                "Strain_Rate_Sensitivity_Exponent": NUM,
            },
            "Elasticity": {
                "Youngs_Modulus_GPa": NUM,
                "Shear_Modulus_GPa": NUM,
                "Bulk_Modulus_GPa": NUM,
                "Torsional_Modulus_GPa": NUM,
                "Poissons_Ratio": NUM,
                "Elastic_Constants": 'object (e.g. {"C11": "245 GPa"}), or "Not Reported"',
                "Elastic_Limit_MPa": NUM,
            },
            "Fracture": {
                "Fracture_Toughness_MPa_m0.5": NUM,
                "Critical_Stress_Intensity_Factor_MPa_m0.5": NUM,
                "J_Integral_Fracture_Toughness_J_per_m2": NUM,
                "Crack_Growth_Resistance_J_per_m2": NUM,
                "Impact_Toughness": NUM,
                "Work_of_Fracture_J_per_m2": NUM,
            },
            "Fatigue": {
                "Fatigue_Life_cycles": NUM,
                "Fatigue_Strength_MPa": NUM,
                "Fatigue_Limit_MPa": NUM,
                "Fatigue_Crack_Growth_Rate_m_per_cycle": NUM,
                "Fatigue_Threshold_SIF_MPa_m0.5": NUM,
                "Paris_Law_Exponent": NUM,
                "Coffin_Manson_Fatigue_Ductility_Coefficient": NUM,
            },
            "Creep": {
                "Creep_Rate_per_s": NUM,
                "Creep_Rupture_Life_hr": NUM,
                "Creep_Rupture_Strength_MPa": NUM,
                "Creep_Strain_at_Rupture_%": NUM,
                "Creep_Exponent": NUM,
            },
        },
        "Plastic_Deformation_Mechanism": {
            **_mechanism("Primary"),
            **_mechanism("Secondary"),
            **_mechanism("Tertiary"),
            "Mechanism_Activation_Sequence": TXT,
            "Characterization_Methods": TXT,
            "In_Situ_Characterization": BOOL01,
        },
        "Figure_Derived_Fields": _figure_fields("Mechanical_Properties/Strength/Tensile_Yield_Strength_MPa"),
    }],
    "Properties_Mechanism_Source_Text": "string",
}


# ---------------------------------------------------------------------------
# Task notes appended to the JsonFixAgent prompt for each stage
# ---------------------------------------------------------------------------
_FIG_NOTE = (
    " In Figure_Derived_Fields, write each Field as the path of the schema key it refers to, "
    "relative to the object that holds the list, with '/' between levels and 'Step N' for "
    "processing-step items (e.g. 'Strength/Tensile_Yield_Strength_MPa'). Use [] if the input "
    "lists no figure-derived values."
)
COMPOSITION_FIX_NOTE = (
    "Return a JSON ARRAY with one object per material (each distinct composition / "
    "processing state is a separate material). For composition, drop the 'at%' unit "
    "and give plain numbers where possible."
) + _FIG_NOTE
MICROSTRUCTURE_FIX_NOTE = (
    "The input describes ONE material. Return ONE JSON object (not an array)."
) + _FIG_NOTE
PROPERTIES_FIX_NOTE = (
    "The input describes ONE material. Return ONE JSON object (not an array). Put every "
    "testing-condition x specimen-geometry record into the 'Records' array; never split "
    "records into separate top-level objects."
) + _FIG_NOTE


# ---------------------------------------------------------------------------
# Figure data rules (shared by all three prompts)
# ---------------------------------------------------------------------------
def figure_rules(list_location):
    return f"""# Figure Data Rules

Values may come from the text, tables, or the attached figures. Use this priority:

1. A value stated explicitly in the text or a table.
2. A value printed in a figure (e.g., a bar label, an annotation such as "UTS = 1.2 GPa", or an inset table). Use this when the text gives no value, or only an approximate one (e.g., "~1 GPa").
3. A value read from a plotted curve, bar, or point against the axes of a data plot (e.g., a stress–strain curve or a hardness profile). Use this only when neither 1 nor 2 is available.

If the text and a figure disagree, use the text.

Restrictions:

- Read values (rule 3) only from data plots with axes. Do not measure anything from micrographs or other images: do not estimate sizes from a scale bar, do not estimate volume fractions by eye, and do not identify phases, twins, stacking faults, or other features yourself from micrographs or diffraction patterns. From such images, use only the numbers, labels, and identifications the authors print on the figure or state in its caption.
- Read a curve only if the legend or caption makes clear that it belongs to this material and this condition. Otherwise mark the value "Not Reported".
- Taking a value under rule 2 or rule 3 is allowed and does not count as inferring or estimating. All other rules against inferring, estimating, or calculating values still apply.
- Report a value read from a figure with its unit.

Record every value that comes from a figure (rule 2 or rule 3) in a **Figure_Derived_Fields** list ({list_location}). For each such value give:

- Field: the field the value fills
- Figure: the figure label as given in the paper (e.g., "Fig. 3a")
- Type: "annotated" for rule 2, "read_from_plot" for rule 3

Do not list values taken from the text or tables."""


# ---------------------------------------------------------------------------
# Prompt 1: Composition & Processing
# ---------------------------------------------------------------------------
def get_composition_prompt(full_text):
    return f"""You are an expert in materials science. Extract only the **overall composition** (at%) and processing of the complete materials from the extracted full text and figures. Only extract information explicitly reported in the paper (text and figures). Do not infer or estimate any values. If a value is not explicitly reported, mark it as "Not Reported".

{figure_rules("one list for this material, covering composition and processing")}

---

# Instructions

## Overall Composition

When extracting overall composition:

- Focus on the current authors' contributions, avoiding content from prior works.
- Extract the composition of the entire material while **excluding** any local phase, precipitate, matrix, or regional compositions, such as dendrites, inter-dendrites, or precipitates.
- Treat any difference in **Composition**, **Processing**, **Microstructure**, **Testing conditions**, or **Specimen geometry** as defining a new material.
- The composition should be reported in atomic percent (at%) and should include the following elements, if available:
  B, Al, Si, Ti, V, Cr, Mn, Fe, Co, Ni, Cu, Nb, Mo, Tc, Ru, Rh, Hf, Ta, W, Re, Os, Ir, Zr.
- If any of these elements appear in the composition, they must be explicitly listed rather than grouped under "Others".
- For elements not listed above, include them under "Others" with their total at% values.
- If there is no experimentally measured composition for the complete material, provide the **intended composition** or **ideal composition** reported in the paper that serves as the **CALPHAD input** composition.
- Report composition only in **atomic percent (at.%)**. If the data are reported in weight percent, convert them to atomic percent.

---

# Processing

Processing consists of two parts:

1. **Synthesis** — how the material was first made.
2. **Post-processing** — what was done to it afterward.

Extract both separately.

Keep units when extracting.

---

## Synthesis

Extract the following synthesis information:

- Additive manufacturing (AM)? (Yes=1, No=0)
- Specific Synthesis Method (e.g., Arc Melting, Induction Melting, Powder Metallurgy, Mechanical Alloying, Spark Plasma Sintering (SPS), Hot Isostatic Pressing (HIP), cold isostatic pressing, Laser Powder Bed Fusion, Directed Energy Deposition)
- Melting/Sintering Atmosphere (e.g., vacuum, Ar, N2, chamber pressure)
- Number of Remelts (for arc/induction melting)
- Holding time (min, for arc/induction/furnace melting)
- Holding temperature (for arc/induction/furnace melting)
- Thermal parameters in arc/induction/furnace melting (e.g., cooling rate)
- Powder size (μm, for mechanical alloying, powder metallurgy, HIP, SPS)
- AM Laser/Beam Power (W) (if applicable)
- AM Scan Speed (mm/s) (if applicable)
- AM Layer Thickness (μm) (if applicable)
- AM Hatch Spacing (mm) (if applicable)
- Powder Particle Size (μm) (for powder-based AM, if reported)
- Other Synthesis Details (any additional synthesis parameter explicitly reported)

---

## Post-processing

Post-processing consists of five independent categories that may co-occur in any combination and order:

1. Heat treatment
2. Hot/cold working
3. Severe plastic deformation
4. Surface treatment
5. Hot isostatic pressing (HIP)

Within each category, number the steps by the chronological order in which they were applied, with the earliest step = 1.

In addition, give every post-processing step (in all categories, including HIP and Other Post-processing Methods) a **Global_Step**: its position in the overall chronological sequence of post-processing across all categories, with the earliest step = 1. Global_Step values must be unique within a material.

Example: homogenization → cold rolling → annealing gives
- Heat Treatment Step 1 (homogenization): Global_Step = 1
- Hot or Cold Working Step 1 (cold rolling): Global_Step = 2
- Heat Treatment Step 2 (annealing): Global_Step = 3

If a sequence of steps is repeated (e.g., cold rolling and annealing repeated three times), record each repetition as a separate step with its own Step and Global_Step. If the paper does not make the relative order of a step clear, set its Global_Step to "Not Reported".

---

### 1. Heat Treatment

For each heat treatment the material undergoes (in the order applied), extract:

- Type (e.g., homogenization, solution treatment, aging, annealing)
- Temperature (°C; for room temperature, set as 20)
- Holding time (hr)
- Cooling/Quenching method (e.g., water quench, furnace cool, air cool)
- Heating rate (°C/s)
- Cooling rate (°C/s)

Return one entry per treatment, as many as actually occur. If none, return empty.

### 2. Hot or Cold Working

For each hot or cold working the material undergoes (in the order applied), extract:

- Working condition (i.e., hot working or cold working)
- Deformation type (e.g., forging, rolling, extrusion, pressing, drawing, swaging)
- Temperature (°C; for room temperature, set as 20)
- Holding time (hr)
- Total reduction ratio or strain (unitless)
- Cooling rate (°C/s; applicable to hot working only)
- Strain rate (/s)
- Number of passes (unitless)
- Reduction ratio or strain per pass (unitless)

Return one entry per step, as many as actually occur. If none, return empty.

### 3. Severe Plastic Deformation (SPD)

For each SPD step the material undergoes (in the order applied), extract:

- Type (e.g., equal channel angular pressing, high pressure torsion, friction stir processing, accumulative roll bonding, multi-directional forging)
- Cumulative strain (or equivalent plastic strain, %)
- Temperature (°C)
- Strain rate (/s)
- Number of passes (or deformation cycles, unitless)
- Applied pressure (or load, MPa)

Return one entry per step, as many as actually occur. If none, return empty.

### 4. Surface Treatment

For each surface treatment the material undergoes (in the order applied), extract:

- Type (e.g., shot peening, laser surface treatment, carburizing, nitriding, PVD/CVD coating, thermal spray, polishing, grinding)
- Temperature or energy input (°C or J)
- Time (hr)
- Process intensity (e.g., laser power, Almen intensity, voltage)
- Speed (e.g., scan speed, traverse speed, feed rate, in mm/s)
- Atmosphere or gas composition
- Pressure (MPa, if applicable)

Return one entry per treatment, as many as actually occur. If none, return empty.

---

### 5. Hot Isostatic Pressing (HIP)

- Hot isostatic pressing (HIP)? (Yes=1, No=0)
- Global_Step (overall post-processing order, see above)
- HIP Temperature (°C, for room temperature, set as 20)
- HIP pressure (MPa)
- HIP holding time (hr)
- HIP heating rate (°C/s)
- HIP cooling rate (°C/s)

---

### 6. Other Post-processing Methods

"Other" means any post-processing step that does not belong to categories 1–5 above (Heat Treatment; Hot or Cold Working; Severe Plastic Deformation; Surface Treatment; Hot Isostatic Pressing). Do not report a step here if it already belongs to one of those categories — for example, annealing / aging / tempering belong to Heat Treatment (category 1); rolling / forging / extrusion belong to Hot or Cold Working (category 2); HIP belongs to category 5.

Examples of steps that qualify as "other" include cold isostatic pressing (CIP) and cryogenic treatment. For each such method, extract it separately using the same format as the categories above, including the method name and all available processing parameters.

---

# Source Text

Provide the relevant source text as:

- Composition_Source_Text
- Processing_Source_Text

---

# Full Text

{full_text}
"""


# ---------------------------------------------------------------------------
# Prompt 2: Microstructure
# ---------------------------------------------------------------------------
def get_microstructure_prompt(material_name, existing_info, composition_source_text,
                              processing_source_text, full_text):
    return f"""You are an expert in materials science. Extract the **Microstructure** section describing the microstructural features for each material.

Only extract information explicitly reported in the paper (text and figures). Do not infer or estimate any values. If a value is not explicitly reported, mark it as "Not Reported".

{figure_rules("one list for this material, covering matrix, precipitates, and the other microstructural features")}

---

# Material Information

- **Material Name:**
  {material_name}

- **Existing Data:**
  {existing_info}

- **Source Text for Composition & Processing:**
  {composition_source_text}
  {processing_source_text}

---

# Instructions

Based on the information above, extract the microstructural features for **'{material_name}'** under each processing condition.

Provide the relevant source text as:

- Microstructure_Source_Text

Only extract information explicitly reported in the paper.

Do not infer phase identities, precipitate compositions, volume fractions, crystal structures, or other microstructural features that are not directly stated.

If a value is not reported, mark it as **"Not Reported"**.

---

# Crystal Structure Classification Codes

Use the following numerical codes for crystal structures or lattice types of both matrix and precipitates.

Use exactly as listed:

- None = 0
- L1₂ = 1
- γ″ (gamma double prime) = 2
- B2 = 3
- η (eta) = 4
- L2₁ = 5
- σ (sigma) = 6
- BCC = 7
- FCC = 8
- μ (mu) = 9
- HCP = 10
- Laves = 11
- ε (epsilon) = 12
- γ′ (gamma prime) = 13
- D0₁₉ = 14
- A2 = 15
- δ (delta) = 16
- Others = 17

## Notes

- The classification code represents the crystal structure or lattice type.
- Always extract the matrix or precipitate type name separately from the classification code.
- Distinguish three cases for Classification_Code:
   - Not Reported: the phase exists, but the authors do not state its crystal structure.
   - 0 (None): no phase occupies this slot (e.g., fewer than three matrix phases, or fewer than three precipitate types, are reported).
   - 17 (Others): the phase exists and its structure is known, but is not in the code list above; write the actual structure name in the corresponding *_Name field.

---

# Matrix Extraction

Matrices must be extracted separately from secondary phases, twins, or precipitates.

A matrix is defined as a continuous phase or combination of continuous phases that forms the structural framework of the material and surrounds dispersed secondary phases or other microstructural features.

Extract:

- Matrix_1_Code
- Matrix_2_Code
- Matrix_3_Code

If fewer than three matrix phases are reported, use:

- None (code = 0)

for the remaining entries associated with the non-reported matrix phase(s).

## Examples

**FCC matrix:**

- Matrix_1_Code = 8

**FCC + BCC duplex matrix:**

- Matrix_1_Code = 8
- Matrix_2_Code = 7

**FCC matrix containing γ′ precipitates:**

- Matrix_1_Code = 8

γ′ must be recorded under precipitates, not matrix phases, unless the matrix itself is of γ′ phase.

---

# Precipitate Identification Rules

A precipitate type refers to a distinct precipitate phase reported in the material.

Different precipitate types may be distinguished by:

- chemical composition
- size
- crystal structure
- morphology

A precipitate should be treated as a separate precipitate type if the authors describe it as a distinct precipitate type, even when multiple precipitates may share the same chemical composition, crystal structure, size, or morphology.

## Examples

γ′ (Ni3Al, L12) and γ′ (Co3Ti, L12) → treat as two precipitate types.

B2 precipitate within a BCC matrix → only the B2 precipitate is counted as a precipitate type.

If the authors describe precipitates that share composition and crystal structure but differ clearly in size population (e.g., ~100 nm vs ~20 nm) or morphology (e.g., continuous network vs lamellae) → treat them as separate precipitate types.

The crystal structure / lattice type should be extracted separately using the classification code.

---

# Precipitate Ranking Rules

After identifying all precipitate types:

1. **First Precipitate:** highest volume fraction
2. **Second Precipitate:** second-highest volume fraction
3. **Third Precipitate:** third-highest volume fraction

If volume fraction data are unavailable, rank precipitates by average precipitate size from largest to smallest.

If both volume fraction and size are unavailable, preserve the order used by the authors.

---

# Extract the Following Information

For all three precipitate blocks below, use the following formats consistently:

- **Precipitate_Chemical_Composition (at%):** report in element-subscript notation, e.g., Cu10Ni20Fe30. If not reported, mark **"Not Reported"**.
- **Classification_Code:** use the numeric crystal structure classification code from the Crystal Structure Classification Codes.
- **Precipitate_Size:** report in nm.
- **Precipitate_Volume_Percentage:** report in %.

---

## First Precipitate

- Classification_Code
- Precipitate_Size (nm)
- Precipitate_Volume_Percentage (%)
- Precipitate_Chemical_Composition (at%)
- Morphology (e.g., continuous network, lamellae, cell)

---

## Second Precipitate

- Classification_Code
- Precipitate_Size (nm)
- Precipitate_Volume_Percentage (%)
- Precipitate_Chemical_Composition (at%)
- Morphology (e.g., continuous network, lamellae, cell)

---

## Third Precipitate

- Classification_Code
- Precipitate_Size (nm)
- Precipitate_Volume_Percentage (%)
- Precipitate_Chemical_Composition (at%)
- Morphology (e.g., continuous network, lamellae, cell)

---

# Other Quantitative Microstructural Features

Extract the following parameters for the matrix or the entire material.

Keep units exactly as reported.

- Grain size (nm)
- Grain aspect ratio (unitless)
- Grain boundary density (1/m)
- Texture coefficient or texture intensity (unitless)
- Void size (nm)
- Void density or porosity (unitless)
- Void aspect ratio (unitless)
- Point defect density (unitless)
- Dislocation density (1/m²)
- Stacking fault density (1/m)
- Twin boundary density (1/m)
- Twin volume fraction (unitless)
- Shear band volume fraction (unitless)
- Kink band volume fraction (unitless)
- Chemical short-range order (unitless)
- Lattice distortion (unitless)

# Source Text

Provide the relevant source text as:

- Microstructure_Source_Text

---

# PDF Full Text

{full_text}
"""


# ---------------------------------------------------------------------------
# Prompt 3: Properties & Plastic Deformation Mechanism
# ---------------------------------------------------------------------------
def get_properties_prompt(material_name, existing_info, composition_source_text,
                          processing_source_text, microstructure_source_text, full_text):
    return f"""You are an expert in materials science. Based on the given full text and figures, extract all relevant mechanical properties and plastic deformation mechanisms. Only extract information explicitly reported in the paper (text and figures). Do not infer or estimate any values. If a value is not explicitly reported, mark it as "Not Reported".

{figure_rules("one list inside each testing-condition record, covering that record's testing conditions, specimen geometry, properties, and mechanisms")}

---

# Material Information

- **Material Name:** {material_name}
- **Existing Data:** {existing_info}
- **Source Text for Composition & Processing:**
  {composition_source_text}
  {processing_source_text}
- **Source Text for Microstructure:**
  {microstructure_source_text}

# Instructions

Only extract information explicitly reported in the paper (text and figures). Do not infer or estimate any values. If a value is not explicitly reported, mark it as **"Not Reported"**.

Keep the unit indicated for each field.

Treat tests that differ in temperature, loading mode, or strain rate, as **separate testing conditions**, and record each independently.

For each record, extract **both** the mechanical properties **and** the deformation mechanism(s) operating under it. Do **NOT** infer or estimate either one: report a mechanical property only if the authors state its value, and report a plastic deformation mechanism only if the authors explicitly report or explicitly evidence it. Do not infer a property or a mechanism from composition, processing, microstructure, testing condition, specimen geometry, or another property/mechanism unless the authors state it. (Property-specific and mechanism-specific reminders are repeated in Sections 3 and 4 below.)

---

# Temperature Categories

Classify each reported testing temperature into one category, using these codes:

- Cryogenic temperature = 1 (at or below 123 K)
- Low temperature = 2 (below room temperature but above 123 K)
- Room temperature = 3 (approximately 20–25 °C)
- Elevated temperature = 4 (above room temperature)

Do not combine mechanical property or plastic deformation mechanism results measured at different temperatures, even within the same temperature category.

---

# Testing Condition Record

Produce one complete record per (testing condition × specimen geometry) combination, in the fixed order below.

## 1. Testing Conditions

- Temperature category (use the code from the Temperature Categories section)
- Testing Temperature (°C)
- Loading Mode (e.g., Tension, Compression, Shear, Torsion, Indentation, Creep, Fatigue)
- Strain Rate (s⁻¹)
- Testing Standard (e.g., ASTM, ISO, GB, JIS)

## 2. Specimen Geometry

Extract each dimension if reported; keep units. Do not calculate a dimension unless all inputs it requires are themselves explicitly reported (e.g., compute aspect ratio only if both height and diameter are given).

- Gauge Length (mm)
- Gauge Diameter (mm) (round/cylindrical tensile specimens)
- Gauge Width (mm) (flat/dog-bone tensile specimens)
- Gauge Thickness (mm) (flat/dog-bone tensile specimens)
- Total Specimen Length (mm)
- Compression/Indentation Specimen Diameter (mm)
- Compression Specimen Height (mm)
- Height-to-Diameter Aspect Ratio (unitless) (compression specimens)
- Other Specimen Dimensions (e.g., film thickness, wire diameter, foil thickness)

## 3. Mechanical Properties

Extract the mechanical properties reported for this record (this combination of testing condition and specimen geometry). Each property field takes at most one value per record; if a property is not reported for this record, mark it "Not Reported". Do not carry over or combine values measured under a different testing condition or specimen geometry. Only extract mechanical properties explicitly reported in the paper (text, tables, and figures). Do NOT infer or estimate a mechanical property from composition, processing, microstructure, testing condition, specimen geometry, or another property; report only values the authors state.

### Strength

- Ultimate Tensile Strength (MPa)
- Ultimate Compressive Strength (MPa)
- Ultimate Shear Strength (MPa)
- Ultimate Torsional Strength (MPa)
- Tensile Yield Strength (MPa)
- Compressive Yield Strength (MPa)
- Shear Yield Strength (MPa)
- Torsional Yield Strength (MPa)
- Hardness (Vickers Hardness, HV)

### Ductility

- Tensile Ductility or strain at fracture (%)
- Compressive Ductility (%)
- Shear Ductility (%)
- Torsional Ductility (%)
- Elongation (%)
- Reduction in area (%)
- Strain hardening exponent (unitless)
- Strain rate sensitivity exponent (unitless)

### Elasticity

- Young's modulus (GPa)
- Shear modulus (GPa)
- Bulk modulus (GPa)
- Torsional modulus (GPa)
- Poisson's ratio (unitless)
- Elastic constants (C11, C12, C44, etc.)
- Elastic limit (MPa)

### Fracture

- Fracture toughness (MPa·m^1/2)
- Critical stress intensity factor (MPa·m^1/2)
- J-integral fracture toughness (J/m²)
- Crack growth resistance (J/m²)
- Impact toughness (J or J/m²)
- Work of fracture (J/m²)

### Fatigue

- Fatigue life (number of cycles)
- Fatigue strength (MPa)
- Fatigue limit (MPa)
- Fatigue crack growth rate (m/cycle)
- Fatigue threshold stress intensity factor (MPa·m^1/2)
- Paris law exponent (unitless)
- Coffin-Manson fatigue ductility coefficient (unitless)

### Creep

- Creep rate (/s)
- Creep life or rupture life (hr)
- Creep rupture strength (MPa)
- Creep strain at rupture (%)
- Creep exponent (unitless)

## 4. Plastic Deformation Mechanism

Extract the plastic deformation mechanism(s) reported for each combination of testing condition and specimen geometry — how the material accommodates plastic strain during this test. Only extract plastic deformation mechanisms the authors explicitly report or explicitly evidence (a figure counts as evidence only when the authors label the mechanism or feature in the figure or its caption); do NOT infer a mechanism from composition, processing, microstructure, testing condition, specimen geometry, or a mechanical property unless the authors state it operates.

Within a single record, plastic deformation mechanisms may relate in two ways, and both must be captured: (a) Co-occurrence — several mechanisms operate simultaneously (including at the same strain). (b) Evolution / succession — the active set of mechanisms changes with strain or time; some mechanisms may activate and later cease while others emerge (e.g., slip and stacking faults early, then deformation twinning, then TRIP near fracture; earlier mechanisms may disappear as later ones appear). Extract all reported plastic deformation mechanisms across the whole test, not only those dominant at one instant. (Unlike a mechanical property, which takes at most one value per record, a single record may list multiple plastic deformation mechanisms.)

### Classification Codes

Use exactly as listed:

- Dislocation slip (unspecified) = 1
- Planar slip = 2
- Wavy slip / cross-slip = 3
- Deformation twinning (or TWIP) = 4
- Phase transformation (or TRIP) = 5
- Stacking-fault- or partial-dislocation-mediated plasticity = 6
- Precipitate shearing = 7
- Orowan bypassing (dislocation looping) = 8
- Shear banding = 9
- Kink banding = 10
- Grain boundary sliding = 11
- Dislocation creep (glide-, climb-controlled, or Harper-Dorn) = 12
- Diffusional creep (Coble or Nabarro–Herring) = 13
- Dynamic recrystallization = 14
- Amorphization = 15
- Others = 16 (a mechanism is reported, but is not in this list)

**Notes**

- Always extract the mechanism name as reported by the authors separately from the code, even when the code is 16.
- Distinguish two cases:
  - **Not Reported:** no mechanism is reported for this testing condition — set the mechanism Name to "Not Reported" and leave the code empty.
  - **16 (Others):** a mechanism is reported but is not in the list — use Code = 16 and write the mechanism name in the Name field.
- "Not Reported" means the authors did not report a mechanism; it does **not** mean the material has no deformation mechanism.

### Ranking Rules

- **Primary:** the dominant mechanism the authors identify as controlling plasticity.
- **Secondary / Tertiary:** additional or co-operative mechanisms, in decreasing order of importance as stated by the authors. If the authors do not rank them, preserve the order presented.
- If the dominant mechanism changes over the course of the test, rank by overall prominence across the whole test as stated by the authors, and rely on Mechanism_Activation_Sequence to convey the stage-by-stage evolution. Do not infer dominance the authors do not state.

### Mechanisms

- Primary_Mechanism_Name / Primary_Mechanism_Code
- Secondary_Mechanism_Name / Secondary_Mechanism_Code
- Tertiary_Mechanism_Name / Tertiary_Mechanism_Code
- Mechanism_Activation_Sequence (free text): describe how the active mechanisms change over strain/time, including both activation and cessation. State the strain or stage at which each mechanism becomes active and, if reported, when it ceases. e.g., "dislocation slip from yield; deformation twinning activates ~10% strain; slip diminishes while TRIP dominates near fracture."

If no Secondary or Tertiary mechanism is reported, set its Name to "Not Reported" and leave its code empty.

### Evidence

- Characterization Method(s) used to identify the mechanism (e.g., TEM, EBSD, XRD, in-situ neutron diffraction, slip-trace analysis, strain-hardening-rate analysis, fractography)
- In-situ characterization? (Yes = 1, No = 0)

---

# Extract One Record per Testing Condition

Produce one complete record (Testing Conditions → Specimen Geometry → Mechanical Properties → Plastic Deformation Mechanism) for every distinct combination of testing condition and specimen geometry, following the record definition given in the Instructions section above.

---

# Source Text

Provide the relevant source text as:

- Properties_Mechanism_Source_Text

---

# Full Text

{full_text}
"""
