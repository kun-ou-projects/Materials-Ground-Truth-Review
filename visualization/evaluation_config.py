
# Evaluation protocol version
EVALUATION_VERSION = "2.0-scientific-scope"

# Exclude auxiliary fields from core extraction metrics
EXCLUDED_FIELDS = {
    "Material",
    "Figure_Derived_Fields",
    "Step",
    "Global_Step"
}

EXCLUDED_SECTIONS = {
    "processing_route",
    "figure_check"
}

# Missing-value marker defined by CPMP
NOT_REPORTED = "Not Reported"

# Default: strict numerical comparison
DEFAULT_RELATIVE_TOLERANCE = 0.0
DEFAULT_ABSOLUTE_TOLERANCE = 0.0

# Evaluation categories
EVALUATION_CATEGORIES = [
    "Composition",
    "Synthesis",
    "Post-Processing",
    "Matrix",
    "Precipitates",
    "Microstructural Features",
    "Testing Conditions",
    "Specimen Geometry",
    "Strength",
    "Ductility",
    "Elasticity",
    "Fracture",
    "Fatigue",
    "Creep",
    "Plastic Deformation Mechanism",
    "Other"
]
