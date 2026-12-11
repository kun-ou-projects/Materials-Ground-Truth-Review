"""Single scientific-field allowlist for review and evaluation."""

FIELD_PATHS = (('composition_processing', 'Composition_at%', 'B'),
 ('composition_processing', 'Composition_at%', 'Al'),
 ('composition_processing', 'Composition_at%', 'Si'),
 ('composition_processing', 'Composition_at%', 'Ti'),
 ('composition_processing', 'Composition_at%', 'V'),
 ('composition_processing', 'Composition_at%', 'Cr'),
 ('composition_processing', 'Composition_at%', 'Mn'),
 ('composition_processing', 'Composition_at%', 'Fe'),
 ('composition_processing', 'Composition_at%', 'Co'),
 ('composition_processing', 'Composition_at%', 'Ni'),
 ('composition_processing', 'Composition_at%', 'Cu'),
 ('composition_processing', 'Composition_at%', 'Nb'),
 ('composition_processing', 'Composition_at%', 'Mo'),
 ('composition_processing', 'Composition_at%', 'Tc'),
 ('composition_processing', 'Composition_at%', 'Ru'),
 ('composition_processing', 'Composition_at%', 'Rh'),
 ('composition_processing', 'Composition_at%', 'Hf'),
 ('composition_processing', 'Composition_at%', 'Ta'),
 ('composition_processing', 'Composition_at%', 'W'),
 ('composition_processing', 'Composition_at%', 'Re'),
 ('composition_processing', 'Composition_at%', 'Os'),
 ('composition_processing', 'Composition_at%', 'Ir'),
 ('composition_processing', 'Composition_at%', 'Zr'),
 ('composition_processing', 'Composition_at%', 'Others', 'Elements'),
 ('composition_processing', 'Composition_at%', 'Others', 'Total'),
 ('composition_processing', 'Processing', 'Synthesis', 'Additive_Manufacturing'),
 ('composition_processing', 'Processing', 'Synthesis', 'Synthesis_Method'),
 ('composition_processing', 'Processing', 'Synthesis', 'Atmosphere'),
 ('composition_processing', 'Processing', 'Synthesis', 'Number_of_Remelts'),
 ('composition_processing', 'Processing', 'Synthesis', 'Holding_Time_min'),
 ('composition_processing', 'Processing', 'Synthesis', 'Holding_Temperature'),
 ('composition_processing', 'Processing', 'Synthesis', 'Melting_Thermal_Parameters'),
 ('composition_processing', 'Processing', 'Synthesis', 'Powder_Size_um'),
 ('composition_processing', 'Processing', 'Synthesis', 'AM_Power_W'),
 ('composition_processing', 'Processing', 'Synthesis', 'AM_Scan_Speed_mm_per_s'),
 ('composition_processing', 'Processing', 'Synthesis', 'AM_Layer_Thickness_um'),
 ('composition_processing', 'Processing', 'Synthesis', 'AM_Hatch_Spacing_mm'),
 ('composition_processing', 'Processing', 'Synthesis', 'AM_Powder_Particle_Size_um'),
 ('composition_processing', 'Processing', 'Post_Processing', 'Heat_Treatment'),
 ('composition_processing', 'Processing', 'Post_Processing', 'Hot_Cold_Working'),
 ('composition_processing', 'Processing', 'Post_Processing', 'Severe_Plastic_Deformation'),
 ('composition_processing', 'Processing', 'Post_Processing', 'Surface_Treatment'),
 ('composition_processing', 'Processing', 'Post_Processing', 'HIP', 'HIP'),
 ('composition_processing', 'Processing', 'Post_Processing', 'HIP', 'Global_Step'),
 ('composition_processing', 'Processing', 'Post_Processing', 'HIP', 'Temperature_C'),
 ('composition_processing', 'Processing', 'Post_Processing', 'HIP', 'Pressure_MPa'),
 ('composition_processing', 'Processing', 'Post_Processing', 'HIP', 'Holding_Time_hr'),
 ('composition_processing', 'Processing', 'Post_Processing', 'HIP', 'Heating_Rate_C_per_s'),
 ('composition_processing', 'Processing', 'Post_Processing', 'HIP', 'Cooling_Rate_C_per_s'),
 ('microstructure', 'Matrix', 'Matrix_1_Name'),
 ('microstructure', 'Matrix', 'Matrix_1_Code'),
 ('microstructure', 'Matrix', 'Matrix_2_Name'),
 ('microstructure', 'Matrix', 'Matrix_2_Code'),
 ('microstructure', 'Matrix', 'Matrix_3_Name'),
 ('microstructure', 'Matrix', 'Matrix_3_Code'),
 ('microstructure', 'First_Precipitate', 'Precipitate_Name'),
 ('microstructure', 'First_Precipitate', 'Classification_Code'),
 ('microstructure', 'First_Precipitate', 'Precipitate_Size_nm'),
 ('microstructure', 'First_Precipitate', 'Precipitate_Volume_Percentage'),
 ('microstructure', 'First_Precipitate', 'Precipitate_Chemical_Composition_at%'),
 ('microstructure', 'First_Precipitate', 'Morphology'),
 ('microstructure', 'Second_Precipitate', 'Precipitate_Name'),
 ('microstructure', 'Second_Precipitate', 'Classification_Code'),
 ('microstructure', 'Second_Precipitate', 'Precipitate_Size_nm'),
 ('microstructure', 'Second_Precipitate', 'Precipitate_Volume_Percentage'),
 ('microstructure', 'Second_Precipitate', 'Precipitate_Chemical_Composition_at%'),
 ('microstructure', 'Second_Precipitate', 'Morphology'),
 ('microstructure', 'Third_Precipitate', 'Precipitate_Name'),
 ('microstructure', 'Third_Precipitate', 'Classification_Code'),
 ('microstructure', 'Third_Precipitate', 'Precipitate_Size_nm'),
 ('microstructure', 'Third_Precipitate', 'Precipitate_Volume_Percentage'),
 ('microstructure', 'Third_Precipitate', 'Precipitate_Chemical_Composition_at%'),
 ('microstructure', 'Third_Precipitate', 'Morphology'),
 ('microstructure', 'Microstructural_Features', 'Grain_Size_nm'),
 ('microstructure', 'Microstructural_Features', 'Grain_Aspect_Ratio'),
 ('microstructure', 'Microstructural_Features', 'Grain_Boundary_Density_per_m'),
 ('microstructure', 'Microstructural_Features', 'Texture_Coefficient_or_Intensity'),
 ('microstructure', 'Microstructural_Features', 'Void_Size_nm'),
 ('microstructure', 'Microstructural_Features', 'Void_Density_or_Porosity'),
 ('microstructure', 'Microstructural_Features', 'Void_Aspect_Ratio'),
 ('microstructure', 'Microstructural_Features', 'Point_Defect_Density'),
 ('microstructure', 'Microstructural_Features', 'Dislocation_Density_per_m2'),
 ('microstructure', 'Microstructural_Features', 'Stacking_Fault_Density_per_m'),
 ('microstructure', 'Microstructural_Features', 'Twin_Boundary_Density_per_m'),
 ('microstructure', 'Microstructural_Features', 'Twin_Volume_Fraction'),
 ('microstructure', 'Microstructural_Features', 'Shear_Band_Volume_Fraction'),
 ('microstructure', 'Microstructural_Features', 'Kink_Band_Volume_Fraction'),
 ('microstructure', 'Microstructural_Features', 'Chemical_Short_Range_Order'),
 ('microstructure', 'Microstructural_Features', 'Lattice_Distortion'),
 ('properties', 'Records', '*', 'Testing_Conditions', 'Temperature_Category'),
 ('properties', 'Records', '*', 'Testing_Conditions', 'Testing_Temperature_C'),
 ('properties', 'Records', '*', 'Testing_Conditions', 'Loading_Mode'),
 ('properties', 'Records', '*', 'Testing_Conditions', 'Strain_Rate_per_s'),
 ('properties', 'Records', '*', 'Testing_Conditions', 'Testing_Standard'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Gauge_Length_mm'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Gauge_Diameter_mm'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Gauge_Width_mm'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Gauge_Thickness_mm'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Total_Specimen_Length_mm'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Compression_Indentation_Specimen_Diameter_mm'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Compression_Specimen_Height_mm'),
 ('properties', 'Records', '*', 'Specimen_Geometry', 'Height_to_Diameter_Aspect_Ratio'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Ultimate_Tensile_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Ultimate_Compressive_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Ultimate_Shear_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Ultimate_Torsional_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Tensile_Yield_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Compressive_Yield_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Shear_Yield_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Torsional_Yield_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Strength', 'Hardness_HV'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Tensile_Ductility_%'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Compressive_Ductility_%'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Shear_Ductility_%'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Torsional_Ductility_%'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Elongation_%'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Reduction_in_Area_%'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Strain_Hardening_Exponent'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Ductility', 'Strain_Rate_Sensitivity_Exponent'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Elasticity', 'Youngs_Modulus_GPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Elasticity', 'Shear_Modulus_GPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Elasticity', 'Bulk_Modulus_GPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Elasticity', 'Torsional_Modulus_GPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Elasticity', 'Poissons_Ratio'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Elasticity', 'Elastic_Constants'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Elasticity', 'Elastic_Limit_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fracture', 'Fracture_Toughness_MPa_m0.5'),
 ('properties',
  'Records',
  '*',
  'Mechanical_Properties',
  'Fracture',
  'Critical_Stress_Intensity_Factor_MPa_m0.5'),
 ('properties',
  'Records',
  '*',
  'Mechanical_Properties',
  'Fracture',
  'J_Integral_Fracture_Toughness_J_per_m2'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fracture', 'Crack_Growth_Resistance_J_per_m2'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fracture', 'Impact_Toughness'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fracture', 'Work_of_Fracture_J_per_m2'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fatigue', 'Fatigue_Life_cycles'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fatigue', 'Fatigue_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fatigue', 'Fatigue_Limit_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fatigue', 'Fatigue_Threshold_SIF_MPa_m0.5'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fatigue', 'Fatigue_Crack_Growth_Rate_m_per_cycle'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Fatigue', 'Paris_Law_Exponent'),
 ('properties',
  'Records',
  '*',
  'Mechanical_Properties',
  'Fatigue',
  'Coffin_Manson_Fatigue_Ductility_Coefficient'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Creep', 'Creep_Rate_per_s'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Creep', 'Creep_Rupture_Life_hr'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Creep', 'Creep_Rupture_Strength_MPa'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Creep', 'Creep_Strain_at_Rupture_%'),
 ('properties', 'Records', '*', 'Mechanical_Properties', 'Creep', 'Creep_Exponent'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Primary_Mechanism_Name'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Primary_Mechanism_Code'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Secondary_Mechanism_Name'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Secondary_Mechanism_Code'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Tertiary_Mechanism_Name'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Tertiary_Mechanism_Code'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Mechanism_Activation_Sequence'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'Characterization_Methods'),
 ('properties', 'Records', '*', 'Plastic_Deformation_Mechanism', 'In_Situ_Characterization'))

SECTIONS = {"composition_processing", "microstructure", "properties"}
POST_ARRAYS = {"Heat_Treatment", "Hot_Cold_Working", "Severe_Plastic_Deformation", "Surface_Treatment"}
AUXILIARY = {"Material", "Figure_Derived_Fields", "figure_check", "processing_route", "Step", "Global_Step"}

def auxiliary(part):
    return isinstance(part, str) and (part in AUXILIARY or "source" in part.casefold() or "figure" in part.casefold() or "evidence" in part.casefold())

def in_scope(path):
    # path is absolute, including material identity; Records may use aligned string IDs.
    if len(path) < 2 or path[1] not in SECTIONS:
        return False
    rel = tuple(path[1:])
    if any(auxiliary(p) for p in rel) and rel != ("composition_processing", "Processing", "Post_Processing", "HIP", "Global_Step"):
        return False
    for pattern in FIELD_PATHS:
        if len(rel) >= len(pattern) and all(a == b or a == "*" for a,b in zip(pattern,rel)):
            return True
    # Empty testing-record list is reviewed as a structural absence, not a numeric field.
    return rel == ("properties", "Records")

def scoped_rows(data, prefix=()):
    # Keep empty containers reviewable; descend into populated scientific objects.
    rows=[]
    def walk(value, path):
        if isinstance(value, dict) and value:
            for k,v in value.items(): walk(v,path+(k,))
        elif isinstance(value,list) and value:
            for i,v in enumerate(value): walk(v,path+(i,))
        elif in_scope(prefix+path):
            rows.append({"path":path,"field":" / ".join(map(str,path)),"value":value})
    walk(data,())
    return rows


def related_to_scope(path):
    """A scientific leaf or an ancestor required to reach a scientific leaf."""
    if len(path) < 2:
        return True
    rel = tuple(path[1:])
    if in_scope(path):
        return True
    return any(len(rel) < len(p) and all(a == b or a == "*" for a,b in zip(p,rel)) for p in FIELD_PATHS)


def scoped_material_schema(schema, path=("__material__",)):
    """Require only scientific paths. Accept untouched auxiliary keys without validating them."""
    import copy
    result = copy.deepcopy(schema)
    if "properties" in result:
        allowed = {k: scoped_material_schema(v, path+(k,)) for k,v in result["properties"].items() if related_to_scope(path+(k,))}
        result["properties"] = allowed
        result["required"] = [k for k in result.get("required", []) if k in allowed]
        result["additionalProperties"] = True
    if isinstance(result.get("items"), dict):
        result["items"] = scoped_material_schema(result["items"], path+("*",))
    for operator in ("anyOf", "allOf", "oneOf"):
        if operator in result:
            result[operator] = [scoped_material_schema(item,path) for item in result[operator]]
    return result
