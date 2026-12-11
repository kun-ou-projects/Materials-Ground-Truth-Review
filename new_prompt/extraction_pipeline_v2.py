try:
    import pymupdf as fitz   # newer PyMuPDF; `import fitz` is deprecated there
except ImportError:
    import fitz
import tabula
import os
import json
import base64
import io
from PIL import Image   # Pillow; already required by pdf2image
from openai import OpenAI
import re
import sys
from dotenv import load_dotenv

from cpmp_prompts_schemas import (
    composition_processing_schema,
    microstructure_schema,
    properties_schema,
    COMPOSITION_FIX_NOTE,
    MICROSTRUCTURE_FIX_NOTE,
    PROPERTIES_FIX_NOTE,
    get_composition_prompt,
    get_microstructure_prompt,
    get_properties_prompt,
)

# File paths
folder_path = "new_prompt/test_papers"
output_dir = "new_prompt/results"
failed_files_log = os.path.join(output_dir, "failed_files.txt")
log_file_path = os.path.join(output_dir, "process_log.txt")

MODEL = "gpt-6.1-sol"
# gpt-6.1-sol supports low / medium (default) / high / xhigh / max; "none" and "minimal" are not supported
REASONING_EFFORT = "high"

# Images sent to the model
ATTACH_IMAGES = True
MIN_IMAGE_SIDE = 100    # px; images whose shorter side is smaller are treated as logos/icons and skipped
MAX_IMAGE_SIDE = 2048   # px; larger images are halved until they fit
MAX_IMAGES = 50         # per paper; extra images are logged but not sent
IMAGE_DETAIL = "high"   # keep "high" so axis ticks, legends and scale bars stay readable
CAPTION_LINE = re.compile(r"^\s*(Fig\.|Figure)\s*\d+", re.MULTILINE | re.IGNORECASE)


# Logger for stdout redirection
class Logger:
    def __init__(self, filepath):
        self.console = sys.stdout
        # utf-8: prompts and outputs now contain γ′, L1₂, s⁻¹, etc.
        self.file = open(filepath, "w", encoding="utf-8")
        self.prompt_file = open(filepath.replace(".txt", "_prompts.txt"), "w", encoding="utf-8")

    def write(self, message):
        self.console.write(message)
        self.file.write(message)
        if any(keyword in message for keyword in ["Prompt:", "Response:", "Input Text:"]):
            self.prompt_file.write(message)

    def flush(self):
        self.console.flush()
        self.file.flush()
        self.prompt_file.flush()

    def close(self):
        self.file.close()
        self.prompt_file.close()


class ExtractAgent:
    def __init__(self, client):
        self.client = client

    def ensure_folder_exists(self, folder_path):
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)

    def extract_images(self, pdf_path, output_folder):
        """Extract embedded images, convert each to PNG, and record what was kept or skipped and why.

        Every kept image is saved exactly as it is sent to the model, so the files on disk
        are what the model sees.
        """
        self.ensure_folder_exists(output_folder)
        pdf = fitz.open(pdf_path)
        kept, skipped, seen = [], [], set()

        for page_num in range(len(pdf)):
            for img_index, img in enumerate(pdf[page_num].get_images(full=True)):
                xref = img[0]
                name = f"page_{page_num + 1}_img_{img_index + 1}.png"
                info = {"file": name, "page": page_num + 1}
                if xref in seen:
                    skipped.append({**info, "reason": "same image already extracted on an earlier page"})
                    continue
                seen.add(xref)
                try:
                    pix = fitz.Pixmap(pdf, xref)
                    if pix.colorspace is None:
                        skipped.append({**info, "reason": "mask without colour data"})
                        continue
                    if pix.colorspace.n not in (1, 3):          # CMYK etc. -> RGB
                        pix = fitz.Pixmap(fitz.csRGB, pix)
                    smask = img[1]
                    if smask:
                        # Transparency is stored as a separate soft mask. Without applying it, transparent
                        # areas decode as black and black curves/text on them become invisible.
                        try:
                            pix = fitz.Pixmap(pix, fitz.Pixmap(pdf, smask))
                            info["transparency_flattened"] = True
                        except Exception as e:
                            info["warning"] = f"soft mask not applied: {e}"
                    if min(pix.width, pix.height) < MIN_IMAGE_SIDE:
                        skipped.append({**info, "reason": f"too small ({pix.width}x{pix.height})"})
                        continue
                    while max(pix.width, pix.height) > MAX_IMAGE_SIDE:
                        pix.shrink(1)                            # halve both sides
                    if len(kept) >= MAX_IMAGES:
                        skipped.append({**info, "reason": f"over MAX_IMAGES={MAX_IMAGES}"})
                        continue
                    path = os.path.join(output_folder, name)
                    if pix.alpha:
                        # flatten onto white so the image looks the same as on the PDF page
                        rgba = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
                        canvas = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                        canvas.alpha_composite(rgba)
                        canvas.convert("RGB").save(path)
                    else:
                        pix.save(path)
                    kept.append({**info, "path": path, "width": pix.width, "height": pix.height})
                except Exception as e:
                    skipped.append({**info, "reason": f"could not decode: {e}"})

        # Pages with a caption-like line but no kept image usually hold vector figures that get_images() cannot see
        pages_with_images = {im["page"] for im in kept}
        missing = [i + 1 for i in range(len(pdf))
                   if CAPTION_LINE.search(pdf[i].get_text()) and (i + 1) not in pages_with_images]

        manifest = {"kept": kept, "skipped": skipped, "caption_pages_without_image": missing}
        with open(os.path.join(output_folder, "image_manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=4, ensure_ascii=False)

        print(f"Images: {len(kept)} kept, {len(skipped)} skipped "
              f"({sum(os.path.getsize(im['path']) for im in kept) / 1e6:.1f} MB)")
        if missing:
            print(f"[image check] caption on page(s) {missing} but no image extracted "
                  f"(likely vector figures, not sent to the model)")
        return kept

    def extract_tables(self, pdf_path):
        tables = []
        try:
            dfs = tabula.read_pdf(pdf_path, pages="all", multiple_tables=True)
            for i, df in enumerate(dfs):
                if not df.empty:
                    tables.append({"table_index": i, "data": df.to_dict(orient="records")})
        except Exception as e:
            print(f"Error extracting tables: {e}")
        return tables

    def extract_text(self, pdf_path):
        pdf = fitz.open(pdf_path)
        return [{"page_number": i + 1, "text": pdf[i].get_text().strip()} for i in range(len(pdf))]

    def extract_from_pdf(self, file_path):
        output_folder = os.path.join(os.path.dirname(file_path), "pdf_extract")
        self.ensure_folder_exists(output_folder)
        pdf_name = os.path.basename(file_path).replace(".pdf", "")

        result = {
            "file_name": pdf_name,
            "images": self.extract_images(file_path, os.path.join(output_folder, f"{pdf_name}_images")),
            "tables": self.extract_tables(file_path),
            "text": self.extract_text(file_path),
        }

        with open(os.path.join(output_folder, f"{pdf_name}_result.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=4, ensure_ascii=False)

        all_text = [f"Page {p['page_number']}:\n{p['text']}" for p in result["text"]]
        for table in result["tables"]:
            all_text.append(f"\nTable {table['table_index']}:\n{json.dumps(table['data'], indent=2)}")
        all_text.append("\nImages extracted (attached to the request when ATTACH_IMAGES is on):")
        all_text.extend(f"- {im['file']} (page {im['page']})" for im in result["images"])
        return "\n".join(all_text), result["images"]


class JsonFixAgent:
    def __init__(self, client):
        self.client = client

    @staticmethod
    def _parse(content):
        block = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content)
        json_str = block.group(1).strip() if block else content.strip()
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # Fallback only: strip // comments, but not the // in "https://"
            cleaned = re.sub(r'(?<!:)//[^\n"]*$', "", json_str, flags=re.MULTILINE)
            return json.loads(cleaned)

    def fix_json(self, raw_text, schema, task_note=""):
        if not isinstance(raw_text, str):
            raw_text = str(raw_text)

        system_prompt = f"""
You are a JSON fixing assistant. Convert the provided raw text into JSON that follows the schema below.

Rules:
1. Use the schema's keys and nesting exactly. Do not rename, add, or drop keys.
2. A list in the schema shows the template for ONE item. Repeat it for as many items as the text contains; use [] if there are none.
3. Preserve ALL information from the input. Never discard or summarize it.
4. Keep the string "Not Reported" exactly as written. Do not turn it into null, 0, or "".
5. Classification codes: "Not Reported" and 0 mean different things. Copy whichever the input gives; never convert one into the other.
6. Use null only for a field the input text does not mention at all, or for a mechanism code whose Name is "Not Reported".
7. Convert a value to a number only when it is a single plain number. Keep ranges, "~", "±", and values with units as strings.
8. Output JSON only, with no comments.

{task_note}

Schema:
{json.dumps(schema, indent=2, ensure_ascii=False)}
"""
        print("\nJSON Fixing Prompt:")
        print(system_prompt)
        print("\nInput Text:")
        print(raw_text)

        try:
            response = self.client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": raw_text},
                ],
                reasoning_effort=REASONING_EFFORT,
            )
            content = response.choices[0].message.content
            print("\nJSON Fixing Response:")
            print(content)

            parsed = self._parse(content)
            return [parsed] if isinstance(parsed, dict) else parsed
        except Exception as e:
            print(f"JSON fixing error: {str(e)}")
            return None


class ValidationAgent:
    def __init__(self, client):
        self.client = client

    def validate(self, full_text, article_database, image_parts=None):
        if not full_text:
            print("No full text for validation, returning original database")
            return article_database

        validation_prompt = f"""
You are a materials database validator. Review and correct the database below against the original PDF text (given in the user message).

Database:
{json.dumps(article_database, indent=2, ensure_ascii=False)}

Check and correct:
1. Each material entry corresponds to one distinct material state; data from different composition/processing states are not mixed.
2. Composition is the overall composition of the complete material in at%, not a phase, precipitate, or regional composition.
3. Microstructure: matrix and precipitate classification codes match the code list; "Not Reported" (phase exists, structure not stated) and 0 (no phase in that slot) are used correctly; precipitates are ranked by volume fraction, then size, then the authors' order.
4. Properties: each record corresponds to one testing condition x specimen geometry; property values and deformation mechanisms sit in the correct record.
5. Every value must be explicitly reported in the paper (text, tables, or the attached figures). Replace any value that is not with "Not Reported".
6. Figure-derived values: the priority is text/table > number printed in a figure > value read from a data plot; if text and figure disagree, the text wins. Every value taken from a figure must be listed in the nearest Figure_Derived_Fields with the correct Figure and Type ("annotated" or "read_from_plot"); remove entries for values that actually come from the text or tables. Values measured by the extractor from micrographs or diffraction patterns (sizes from scale bars, volume fractions by eye, self-identified phases or features) are not allowed: replace them with "Not Reported" unless the authors print or state them.

Return the corrected database in the EXACT SAME JSON structure and keys as the input.
Do not add any commentary or explanation - just return the corrected JSON.
"""
        try:
            print("\nCalling OpenAI API for validation...")
            response = self.client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": validation_prompt},
                    {"role": "user", "content": user_content(f"PDF full text:\n{full_text}", image_parts)},
                ],
                reasoning_effort=REASONING_EFFORT,
            )
            content = response.choices[0].message.content
            print("\nValidation Prompt:")
            print(validation_prompt)
            print("\nValidation Response:")
            print(content)

            try:
                return JsonFixAgent._parse(content)
            except json.JSONDecodeError:
                print("Failed to parse validator output, returning original database")
                return article_database
        except Exception as e:
            print(f"Validation error: {str(e)}")
            return article_database


def normalize_properties(items):
    """Merge JsonFixAgent output into {"Records": [...], "Properties_Mechanism_Source_Text": ...}.

    Guards against the model returning records as a bare list (which a plain
    items[0] would silently truncate to the first record).
    """
    records, sources = [], []
    for d in items:
        if not isinstance(d, dict):
            continue
        if "Records" in d:
            records.extend(d.get("Records") or [])
        elif "Testing_Conditions" in d:
            records.append(d)
        src = d.get("Properties_Mechanism_Source_Text")
        if src:
            sources.append(src if isinstance(src, str) else json.dumps(src, ensure_ascii=False))
    return {"Records": records, "Properties_Mechanism_Source_Text": "\n".join(sources)}


STEP_CATEGORIES = ["Heat_Treatment", "Hot_Cold_Working", "Severe_Plastic_Deformation",
                   "Surface_Treatment", "Other_Post_Processing"]


def _as_int(value):
    try:
        f = float(value)
        return int(f) if f.is_integer() else None
    except (TypeError, ValueError):
        return None


def build_processing_route(comp_entry):
    """Rebuild the cross-category post-processing order from Global_Step (done in code, not by the LLM).

    Returns {"Route": [...], "Route_String": "...", "Issues": [...]}.
    """
    processing = (comp_entry or {}).get("Processing") or {}
    post = processing.get("Post_Processing") or {}
    synthesis = processing.get("Synthesis") or {}

    steps = [(cat, s) for cat in STEP_CATEGORIES for s in (post.get(cat) or []) if isinstance(s, dict)]
    hip = post.get("HIP")
    if isinstance(hip, dict) and _as_int(hip.get("HIP")) == 1:
        steps.append(("HIP", hip))

    ordered, unordered = [], []
    for cat, s in steps:
        g = _as_int(s.get("Global_Step"))
        label = s.get("Type") or s.get("Deformation_Type") or s.get("Method") or cat
        item = {"Global_Step": g if g is not None else "Not Reported",
                "Category": cat, "Category_Step": s.get("Step"), "Type": label}
        (ordered if g is not None else unordered).append(item)
    ordered.sort(key=lambda x: x["Global_Step"])

    issues = []
    nums = [x["Global_Step"] for x in ordered]
    if len(set(nums)) != len(nums):
        issues.append("duplicate Global_Step values")
    elif nums and nums != list(range(1, len(nums) + 1)):
        issues.append("Global_Step values are not consecutive from 1")
    if unordered:
        issues.append(f"{len(unordered)} step(s) without a usable Global_Step")

    route = ordered + unordered
    head = synthesis.get("Synthesis_Method")
    parts = ([str(head)] if head and head != "Not Reported" else []) + [str(x["Type"]) for x in ordered]
    if unordered:
        parts.append("[unordered: " + ", ".join(str(x["Type"]) for x in unordered) + "]")
    return {"Route": route, "Route_String": " → ".join(parts), "Issues": issues}


def attach_routes(database):
    for material_id, material_data in database.items():
        if isinstance(material_data, dict):
            route = build_processing_route(material_data.get("composition_processing"))
            material_data["processing_route"] = route
            if route["Issues"]:
                print(f"[route check] {material_id}: {'; '.join(route['Issues'])}")


def _leaf_paths(obj, prefix=""):
    """All leaf paths of a nested dict/list; list items are named 'Step N' when they carry a Step."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "Figure_Derived_Fields":
                continue
            out.update(_leaf_paths(v, f"{prefix}/{k}" if prefix else k))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            step = item.get("Step") if isinstance(item, dict) else None
            label = f"Step {_as_int(step)}" if _as_int(step) is not None else str(i)
            out.update(_leaf_paths(item, f"{prefix}/{label}"))
    else:
        out[prefix] = obj
    return out


def _check_figure_fields(holder, where):
    """Resolve each Figure_Derived_Fields entry against the object that holds it."""
    report = {"where": where, "annotated": 0, "read_from_plot": 0,
              "unresolved": [], "ambiguous": [], "listed_but_not_reported": [], "bad_type": []}
    entries = holder.get("Figure_Derived_Fields") if isinstance(holder, dict) else None
    if not isinstance(entries, list):
        return report
    leaves = _leaf_paths(holder)
    for e in entries:
        if not isinstance(e, dict):
            continue
        field = str(e.get("Field") or "").strip("/ ")
        t = e.get("Type")
        if t in ("annotated", "read_from_plot"):
            report[t] += 1
        else:
            report["bad_type"].append(field)
        hits = [p for p in leaves if p == field or p.endswith("/" + field)]
        if not hits:
            report["unresolved"].append(field)
        elif len(hits) > 1:
            report["ambiguous"].append(field)
        elif leaves[hits[0]] in (None, "Not Reported", ""):
            report["listed_but_not_reported"].append(field)
    return report


def check_figure_fields(material_data):
    """Summarise figure-derived values for one material and flag entries that do not match a filled field."""
    reports = [
        _check_figure_fields(material_data.get("composition_processing"), "composition_processing"),
        _check_figure_fields(material_data.get("microstructure"), "microstructure"),
    ]
    records = ((material_data.get("properties") or {}).get("Records") or [])
    reports += [_check_figure_fields(r, f"properties/Records/{i}") for i, r in enumerate(records)]
    return reports


def attach_figure_checks(database):
    for material_id, material_data in database.items():
        if not isinstance(material_data, dict):
            continue
        reports = check_figure_fields(material_data)
        material_data["figure_check"] = reports
        n_ann = sum(r["annotated"] for r in reports)
        n_plot = sum(r["read_from_plot"] for r in reports)
        print(f"[figure check] {material_id}: {n_ann} annotated, {n_plot} read_from_plot")
        for r in reports:
            for key in ("unresolved", "ambiguous", "listed_but_not_reported", "bad_type"):
                if r[key]:
                    print(f"[figure check] {material_id} {r['where']}: {key}: {r[key]}")


def as_text(value):
    if value is None:
        return ""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def build_image_parts(images):
    """Encode images once per paper as Chat Completions content parts."""
    if not ATTACH_IMAGES or not images:
        return []
    parts = [{"type": "text", "text": (
        "The figures extracted from the PDF are attached below. Each image is preceded by its "
        "file name and page number; use the text of that page to match each image with its "
        "figure caption. Apply the same extraction rules to figures as to text."
    )}]
    for im in images:
        with open(im["path"], "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        parts.append({"type": "text", "text": f"[{im['file']} | page {im['page']}]"})
        parts.append({"type": "image_url",
                      "image_url": {"url": f"data:image/png;base64,{b64}", "detail": IMAGE_DETAIL}})
    return parts


def user_content(text, image_parts=None):
    return [{"type": "text", "text": text}, *image_parts] if image_parts else text


def chat(client, system_prompt, user_msg, image_parts=None):
    n = sum(1 for p in (image_parts or []) if p["type"] == "image_url")
    print(f"(sending {n} image(s))")
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system_prompt},
                  {"role": "user", "content": user_content(user_msg, image_parts)}],
        reasoning_effort=REASONING_EFFORT,
    )
    return response.choices[0].message.content


def process_file(file_path, client):
    extract_agent = ExtractAgent(client)
    json_fix_agent = JsonFixAgent(client)
    validation_agent = ValidationAgent(client)

    file_name = os.path.basename(file_path).replace(".pdf", "")
    article_database = {}

    # Step 1: extract full text of pdf
    print(f"Extracting full text from {file_name}...")
    full_text, images = extract_agent.extract_from_pdf(file_path)
    image_parts = build_image_parts(images)
    if not full_text:
        print("Failed to extract content, skipping file.")
        return None
    print("\nExtraction Result:")
    print(full_text)

    # Step 2: composition & processing
    print("Extracting composition and processing...")
    composition_prompt = get_composition_prompt(full_text)
    print("\nComposition & Processing Prompt:")
    print(composition_prompt.replace(full_text, "[FULL_TEXT_TRUNCATED]"))

    composition_raw_text = chat(client, composition_prompt,
                                "Please extract the composition and processing details from full text.",
                                image_parts)
    print("\nComposition & Processing Response:")
    print(composition_raw_text)

    structured_data = json_fix_agent.fix_json(
        composition_raw_text, composition_processing_schema, task_note=COMPOSITION_FIX_NOTE)

    if structured_data:
        for entry in structured_data:
            base_id = str(entry.get("Material") or f"{file_name}_Sample")
            material_id, k = base_id, 2
            while material_id in article_database:  # avoid silently overwriting same-name materials
                material_id, k = f"{base_id}_{k}", k + 1
            article_database[material_id] = {"composition_processing": entry}

    attach_routes(article_database)

    for material_id, material_data in article_database.items():
        comp = material_data.get("composition_processing", {}) or {}
        comp_src = as_text(comp.get("Composition_Source_Text"))
        proc_src = as_text(comp.get("Processing_Source_Text"))

        # Step 3: microstructure
        print(f"Extracting microstructure for {material_id}...")
        micro_prompt = get_microstructure_prompt(
            material_id,
            json.dumps(material_data, indent=4, ensure_ascii=False),
            comp_src, proc_src, full_text,
        )
        print(f"\nMicrostructure Prompt for {material_id}:")
        print(micro_prompt.replace(full_text, "[FULL_TEXT_TRUNCATED]"))

        micro_raw_text = chat(client, micro_prompt, "Please extract the microstructure details from full text.",
                              image_parts)
        print("\nMicrostructure Response:")
        print(micro_raw_text)

        micro_data = json_fix_agent.fix_json(micro_raw_text, microstructure_schema,
                                             task_note=MICROSTRUCTURE_FIX_NOTE)
        if micro_data:
            material_data["microstructure"] = micro_data[0]

        # Step 4: properties & deformation mechanisms
        print(f"Extracting properties for {material_id}...")
        micro_obj = material_data.get("microstructure", {}) or {}
        props_prompt = get_properties_prompt(
            material_id,
            json.dumps(material_data, indent=4, ensure_ascii=False),
            comp_src, proc_src,
            as_text(micro_obj.get("Microstructure_Source_Text")),
            full_text,
        )
        print(f"\nProperties Prompt for {material_id}:")
        print(props_prompt.replace(full_text, "[FULL_TEXT_TRUNCATED]"))

        props_raw_text = chat(client, props_prompt,
                              "Please extract the mechanical properties and plastic deformation mechanisms from full text.",
                              image_parts)
        print("\nProperties Response:")
        print(props_raw_text)

        props_data = json_fix_agent.fix_json(props_raw_text, properties_schema,
                                             task_note=PROPERTIES_FIX_NOTE)
        if props_data:
            material_data["properties"] = normalize_properties(props_data)

    attach_figure_checks(article_database)

    # Step 5: save data
    extracted_path = os.path.join(output_dir, f"{file_name}_extracted.json")
    with open(extracted_path, "w", encoding="utf-8") as f:
        json.dump(article_database, f, indent=4, ensure_ascii=False)
    print(f"Saved extracted data to {extracted_path}")

    # Step 6: validate (reuses the full text from Step 1)
    print(f"Validating {file_name}...")
    validated_database = validation_agent.validate(full_text, article_database, image_parts)
    if isinstance(validated_database, dict):
        attach_routes(validated_database)  # recompute in case the validator changed any step
        attach_figure_checks(validated_database)
    validated_path = os.path.join(output_dir, f"{file_name}_validated.json")
    with open(validated_path, "w", encoding="utf-8") as f:
        json.dump(validated_database, f, indent=4, ensure_ascii=False)
    print(f"Saved validated data to {validated_path}")


def main():
    load_dotenv()
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    os.makedirs(output_dir, exist_ok=True)

    logger = Logger(log_file_path)
    sys.stdout = logger
    failed_files = []

    for filename in os.listdir(folder_path):
        if filename.endswith(".pdf"):
            print(f"\nProcessing {filename}")
            try:
                process_file(os.path.join(folder_path, filename), client)
            except Exception as e:
                print(f"Failed to process {filename}: {str(e)}")
                failed_files.append(filename)

    with open(failed_files_log, "w", encoding="utf-8") as f:
        f.write("\n".join(failed_files))

    print("\nProcessing completed.")
    sys.stdout = logger.console
    logger.close()


if __name__ == "__main__":
    main()
