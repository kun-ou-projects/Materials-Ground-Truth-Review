
import re
from pathlib import Path

import pymupdf
import streamlit as st


# =====================================
# 1. Extract page numbers from evidence
# =====================================

def extract_page_numbers(text):

    if not isinstance(text, str):
        return []

    pages = set()

    pattern = (
        r"\b(?:pages?|pp?\.?)\s*"
        r"(\d+)"
        r"(?:\s*[-–—]\s*(\d+))?"
    )

    for match in re.finditer(
        pattern,
        text,
        re.IGNORECASE
    ):

        start = int(match.group(1))

        end = (
            int(match.group(2))
            if match.group(2)
            else start
        )

        if 0 <= end - start <= 100:
            pages.update(range(start, end + 1))

    return sorted(pages)


# =====================================
# 2. Collect source evidence
# =====================================

def collect_evidence(data, path=()):

    evidence = []

    if isinstance(data, dict):

        for key, value in data.items():

            current_path = path + (key,)

            if (
                key.endswith("Source_Text")
                and isinstance(value, str)
                and value.strip()
                and value != "Not Reported"
            ):

                evidence.append({
                    "label": " / ".join(
                        map(str, current_path)
                    ),
                    "text": value,
                    "pages": extract_page_numbers(value),
                    "type": "Source Text"
                })

            elif (
                key == "Figure_Derived_Fields"
                and isinstance(value, list)
            ):

                for item in value:

                    if not isinstance(item, dict):
                        continue

                    evidence.append({
                        "label": item.get(
                            "Field",
                            "Unknown Field"
                        ),
                        "text": str(
                            item.get("Figure", "")
                        ),
                        "pages": [],
                        "type": item.get(
                            "Type",
                            "Figure"
                        )
                    })

            else:

                evidence.extend(
                    collect_evidence(
                        value,
                        current_path
                    )
                )

    elif isinstance(data, list):

        for index, item in enumerate(data):

            evidence.extend(
                collect_evidence(
                    item,
                    path + (index,)
                )
            )

    return evidence


# =====================================
# 3. Search PDF text
# =====================================

@st.cache_data(show_spinner=False)
def search_pdf(pdf_bytes, query):

    results = []

    if not query.strip():
        return results

    with pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    ) as doc:

        for index, page in enumerate(doc):

            matches = page.search_for(query)

            if matches:

                results.append({
                    "page": index + 1,
                    "matches": len(matches)
                })

    return results


# =====================================
# 4. Render page with highlights
# =====================================

@st.cache_data(
    show_spinner=False,
    max_entries=64
)
def render_page(
    pdf_bytes,
    page_number,
    zoom=1.5,
    highlight=""
):

    with pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    ) as doc:

        page = doc[page_number - 1]

        if highlight.strip():

            matches = page.search_for(
                highlight,
                quads=True
            )

            if matches:

                annotation = page.add_highlight_annot(
                    matches
                )

                annotation.set_colors(
                    stroke=(1, 1, 0)
                )

                annotation.update()

                page = doc.reload_page(page)

        matrix = pymupdf.Matrix(
            zoom,
            zoom
        )

        pixmap = page.get_pixmap(
            matrix=matrix,
            alpha=False
        )

        return pixmap.tobytes("png")


# =====================================
# 5. Streamlit PDF viewer
# =====================================

def show_pdf_viewer(
    pdf_path,
    paper_key,
    evidence
):

    if (
        not pdf_path
        or not Path(pdf_path).is_file()
    ):

        st.warning("Matching PDF not found.")
        return

    pdf_bytes = Path(pdf_path).read_bytes()

    with pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    ) as doc:

        total_pages = len(doc)

    if total_pages == 0:
        st.warning("The PDF contains no pages.")
        return

    page_key = f"pdf_page_{paper_key}"
    search_key = f"pdf_search_{paper_key}"
    highlight_key = f"pdf_highlight_{paper_key}"

    if page_key not in st.session_state:
        st.session_state[page_key] = 1

    if highlight_key not in st.session_state:
        st.session_state[highlight_key] = ""

    def go_to_page(page_number):

        st.session_state[page_key] = max(
            1,
            min(page_number, total_pages)
        )

    def set_search_query(query):

        st.session_state[search_key] = query

    # ---------------------------------
    # PDF display mode
    # ---------------------------------

    mode = st.radio(
        "PDF View Mode",
        ["Evidence Viewer", "Full PDF"],
        horizontal=True,
        key=f"pdf_mode_{paper_key}"
    )

    if mode == "Full PDF":

        st.pdf(
            pdf_bytes,
            height=950
        )

        return

    # ---------------------------------
    # Evidence navigation
    # ---------------------------------

    with st.expander(
        "Evidence Navigation",
        expanded=True
    ):

        offset = st.number_input(
            "PDF Page Offset",
            min_value=-total_pages,
            max_value=total_pages,
            value=0,
            step=1,
            key=f"pdf_offset_{paper_key}",
            help=(
                "PDF page index minus the page number "
                "reported in the evidence."
            )
        )

        if not evidence:

            st.info(
                "No source evidence found "
                "for the selected section."
            )

        for index, item in enumerate(evidence):

            st.markdown(
                f"**{item['label']}**"
            )

            st.caption(item["type"])

            st.write(item["text"])

            for reported_page in item["pages"]:

                pdf_page = reported_page + offset

                if 1 <= pdf_page <= total_pages:

                    st.button(
                        f"Go to reported page {reported_page}",
                        key=(
                            f"evidence_{paper_key}_"
                            f"{index}_{reported_page}"
                        ),
                        on_click=go_to_page,
                        args=(pdf_page,)
                    )

                else:

                    st.caption(
                        f"Reported page {reported_page} "
                        "is outside the PDF page range."
                    )

            if item["type"] != "Source Text":

                if item["text"].strip():

                    st.button(
                        f"Search {item['text']}",
                        key=(
                            f"figure_search_"
                            f"{paper_key}_{index}"
                        ),
                        on_click=set_search_query,
                        args=(item["text"],)
                    )

            st.divider()

    # ---------------------------------
    # PDF keyword search
    # ---------------------------------

    query = st.text_input(
        "Search PDF",
        placeholder=(
            "e.g. Table 4, mechanical alloying"
        ),
        key=search_key
    )

    if query.strip():

        results = search_pdf(
            pdf_bytes,
            query.strip()
        )

        if results:

            st.caption(
                f"Found matches on "
                f"{len(results)} pages."
            )

            for result in results:

                def jump_to_match(
                    target_page,
                    search_text
                ):

                    go_to_page(target_page)

                    st.session_state[
                        highlight_key
                    ] = search_text

                st.button(
                    f"Page {result['page']} "
                    f"({result['matches']} matches)",
                    key=(
                        f"match_{paper_key}_"
                        f"{result['page']}"
                    ),
                    on_click=jump_to_match,
                    args=(
                        result["page"],
                        query.strip()
                    )
                )

        else:

            st.warning(
                "No exact text match found."
            )

    # ---------------------------------
    # Page controls
    # ---------------------------------

    c1, c2, c3 = st.columns([1, 2, 1])

    with c1:

        st.button(
            "Previous",
            key=f"prev_{paper_key}",
            on_click=go_to_page,
            args=(
                st.session_state[page_key] - 1,
            ),
            disabled=(
                st.session_state[page_key] <= 1
            )
        )

    with c2:

        page_number = st.number_input(
            "Page",
            min_value=1,
            max_value=total_pages,
            step=1,
            key=page_key
        )

    with c3:

        st.button(
            "Next",
            key=f"next_{paper_key}",
            on_click=go_to_page,
            args=(
                st.session_state[page_key] + 1,
            ),
            disabled=(
                st.session_state[page_key]
                >= total_pages
            )
        )

    zoom = st.slider(
        "PDF Zoom",
        min_value=1.0,
        max_value=3.0,
        value=1.5,
        step=0.25,
        key=f"zoom_{paper_key}"
    )

    def clear_highlight():

        st.session_state[highlight_key] = ""

    if st.session_state[highlight_key]:

        st.button(
            "Clear Highlight",
            key=f"clear_highlight_{paper_key}",
            on_click=clear_highlight
        )

    # ---------------------------------
    # Display rendered PDF page
    # ---------------------------------

    image = render_page(
        pdf_bytes,
        page_number,
        zoom,
        st.session_state[highlight_key]
    )

    st.image(
        image,
        width=int(500 * zoom)
    )

    st.caption(
        f"PDF Page {page_number} / {total_pages}"
    )
