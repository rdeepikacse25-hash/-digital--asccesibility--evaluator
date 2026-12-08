
from bs4 import BeautifulSoup
from bs4.element import Doctype, Tag


GENERIC_ALT_VALUES = {
    "image", "img", "photo", "picture",
    "image1", "image2", "photo1", "photo2",
    "graphic", "icon"
}


def is_inside_template(element):
    """Return True if element is nested inside a <template> tag."""
    return isinstance(element, Tag) and element.find_parent("template") is not None


def find_dom_elements(soup, *args, **kwargs):
    """Find matching elements while ignoring <template> contents (matching browser DOMParser)."""
    return [
        el for el in soup.find_all(*args, **kwargs)
        if not is_inside_template(el)
    ]


# ---------------------------------------------------------
# COMMON HELPERS
# ---------------------------------------------------------

def get_element_details(element):
    """Return useful HTML details for PDF reports."""

    if not isinstance(element, Tag):
        return {
            "element": "HTML element not available",
            "html_element": "HTML element not available",
            "selector": "Not available"
        }

    html_element = str(element).replace("\n", " ").strip()

    if len(html_element) > 500:
        html_element = html_element[:500] + "..."

    selector_parts = [element.name]

    if element.get("id"):
        selector_parts.append(f"#{element.get('id')}")

    classes = element.get("class", [])

    for class_name in classes[:3]:
        selector_parts.append(f".{class_name}")

    return {
        "element": html_element,
        "html_element": html_element,
        "selector": "".join(selector_parts)
    }


def add_manual_issue(
    manual_issues,
    rule,
    issue,
    element,
    recommendation
):
    """Add a manual issue using all PDF-compatible field names."""

    details = get_element_details(element)

    manual_issues.append({
        "rule": rule,
        "issue": issue,
        "description": recommendation,
        "element": details["element"],
        "html_element": details["html_element"],
        "selector": details["selector"],
        "recommendation": recommendation
    })


def add_fixed_issue(
    fixed_issues,
    rule,
    issue,
    element,
    fix
):
    """Add an automatically corrected issue using PDF-compatible fields."""

    details = get_element_details(element)

    fixed_issues.append({
        "rule": rule,
        "issue": issue,
        "description": fix,
        "fix": fix,
        "element": details["element"],
        "html_element": details["html_element"],
        "selector": details["selector"]
    })


# ---------------------------------------------------------
# ACCESSIBLE NAME HELPERS
# ---------------------------------------------------------

def has_valid_labelledby(element, soup):
    labelledby = element.get("aria-labelledby")

    if not labelledby:
        return False

    ids = labelledby.split()

    if not ids:
        return False

    for element_id in ids:
        referenced = soup.find(id=element_id)

        if not referenced:
            return False

        if referenced.get("aria-hidden") == "true":
            return False

        if not referenced.get_text(" ", strip=True):
            return False

    return True


def has_aria_label(element):
    value = element.get("aria-label")

    return isinstance(value, str) and bool(value.strip())


def has_title(element):
    value = element.get("title")

    return isinstance(value, str) and bool(value.strip())


def has_svg_title(element):
    svg = element.find("svg")

    if not svg:
        return False

    title = svg.find("title")

    return bool(title and title.get_text(" ", strip=True))


def has_image_name(element):
    for image in element.find_all("img"):
        if is_inside_template(image):
            continue
        alt = image.get("alt")

        if (
            isinstance(alt, str)
            and alt.strip()
            and alt.strip().lower() not in GENERIC_ALT_VALUES
        ):
            return True

    return False


def has_accessible_name(element, soup):
    """
    Check common accessible-name sources.

    This is a practical HTML check, not a complete implementation
    of the browser Accessible Name and Description Computation.
    """

    if element.get("aria-hidden") == "true":
        return True

    if has_aria_label(element):
        return True

    if has_valid_labelledby(element, soup):
        return True

    if has_title(element):
        return True

    if element.get_text(" ", strip=True):
        return True

    if has_image_name(element):
        return True

    if has_svg_title(element):
        return True

    # Input buttons can obtain their name from their value.
    if element.name == "input":
        input_type = element.get("type", "").lower()

        if input_type in {"button", "submit", "reset"}:
            return bool(element.get("value", "").strip())

        if input_type == "image":
            return bool(element.get("alt", "").strip())

    return False


# ---------------------------------------------------------
# IMAGE HELPERS
# ---------------------------------------------------------

def is_explicitly_decorative(image):
    if image.get("role") in ("presentation", "none"):
        return True

    if image.get("aria-hidden") == "true":
        return True

    if image.get("data-decorative") == "true":
        return True

    classes = image.get("class", [])

    return any(
        value.lower() in {"decorative", "decoration"}
        for value in classes
    )


def can_make_image_decorative(image, soup):
    """
    Do not remove an image's accessible name if it is the only
    accessible name of a parent link or button.
    """

    parent = image.find_parent(["a", "button"])

    if parent:
        other_name = (
            parent.get_text(" ", strip=True)
            or parent.get("aria-label")
            or parent.get("title")
        )

        if not other_name:
            for sibling_image in parent.find_all("img"):
                if sibling_image is image or is_inside_template(sibling_image):
                    continue

                alt = sibling_image.get("alt")

                if (
                    isinstance(alt, str)
                    and alt.strip()
                    and alt.strip().lower() not in GENERIC_ALT_VALUES
                ):
                    other_name = alt
                    break

        if not other_name and has_svg_title(parent):
            other_name = True

        if not other_name:
            return False

    return True


def is_truthy(value):
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        return value.strip().lower() in {
            "true", "yes", "1", "on"
        }

    return False


# ---------------------------------------------------------
# FORM LABEL HELPERS
# ---------------------------------------------------------

def has_associated_label(control, soup):
    control_id = control.get("id")

    if control_id:
        labels = soup.find_all("label", attrs={"for": control_id})

        if any(label.get_text(" ", strip=True) for label in labels):
            return True

    parent_label = control.find_parent("label")

    if parent_label and parent_label.get_text(" ", strip=True):
        return True

    return False


def has_form_accessible_name(control, soup):
    if has_associated_label(control, soup):
        return True

    if has_aria_label(control):
        return True

    if has_valid_labelledby(control, soup):
        return True

    # A title alone is not treated as a reliable replacement
    # for a visible or programmatic form label.
    return False


# ---------------------------------------------------------
# MAIN AUTO-FIX FUNCTION
# ---------------------------------------------------------

def auto_fix_html(
    html: str,
    page_language: str = None,
    image_alt_texts=None
):
    soup = BeautifulSoup(html, "html.parser")

    fixed_issues = []
    manual_issues = []

    image_alt_texts = image_alt_texts or []

    # -----------------------------------------------------
    # Prepare user-provided image descriptions.
    # Supports both "index" and "image_index".
    # -----------------------------------------------------

    image_inputs = {}

    for item in image_alt_texts:
        if not isinstance(item, dict):
            continue

        try:
            image_index = item.get(
                "index",
                item.get("image_index")
            )

            if image_index is None:
                continue

            image_index = int(image_index)

            if image_index < 0:
                continue

            image_inputs[image_index] = item

        except (TypeError, ValueError):
            continue

    # -----------------------------------------------------
    # 1. HTML PAGE LANGUAGE
    # -----------------------------------------------------

    html_tag = soup.find("html")
    current_lang = html_tag.get("lang") if html_tag else None
    has_lang = isinstance(current_lang, str) and bool(current_lang.strip())

    if not has_lang:
        if isinstance(page_language, str) and page_language.strip():
            clean_lang = page_language.strip()

            if html_tag:
                html_tag["lang"] = clean_lang
                target_tag = html_tag
            else:
                new_html = soup.new_tag("html", lang=clean_lang)
                top_nodes = [
                    child for child in list(soup.contents)
                    if not isinstance(child, Doctype)
                ]
                for node in top_nodes:
                    new_html.append(node.extract())
                soup.append(new_html)
                target_tag = new_html

            add_fixed_issue(
                fixed_issues,
                "html-has-lang",
                "HTML page language is missing",
                target_tag,
                f"Added lang=\"{clean_lang}\" to the HTML element."
            )

        else:
            add_manual_issue(
                manual_issues,
                "html-has-lang",
                "HTML page language is missing",
                html_tag or soup.body or soup,
                "Select the correct primary language of the page and add it to the HTML lang attribute."
            )

    # -----------------------------------------------------
    # 2. PAGE TITLE
    # -----------------------------------------------------

    title_tag = soup.find("title")
    if not title_tag or not title_tag.get_text(" ", strip=True):
        add_manual_issue(
            manual_issues,
            "document-title",
            "Page does not have a meaningful document title",
            title_tag or soup.head or html_tag or soup,
            "Add a descriptive <title> element inside the <head> section."
        )

    # -----------------------------------------------------
    # 3. MAIN LANDMARK
    # -----------------------------------------------------

    main_landmarks = find_dom_elements(soup, "main")

    role_main_landmarks = find_dom_elements(
        soup,
        attrs={"role": "main"}
    )

    if not main_landmarks and not role_main_landmarks:

        add_manual_issue(
            manual_issues,
            "landmark-one-main",
            "The page does not have a main landmark",
            soup.body or html_tag or soup,
            "Identify the primary content area and wrap it in a meaningful main element or assign role=\"main\". Ensure there is only one main landmark."
        )

    # -----------------------------------------------------
    # 4. MAIN HEADING
    # -----------------------------------------------------

    headings = find_dom_elements(
        soup,
        ["h1", "h2", "h3", "h4", "h5", "h6"]
    )

    h1_headings = find_dom_elements(soup, "h1")

    meaningful_h1 = [
        heading for heading in h1_headings
        if heading.get_text(" ", strip=True)
        or has_aria_label(heading)
        or has_valid_labelledby(heading, soup)
    ]

    if not meaningful_h1:

        reference = (
            h1_headings[0]
            if h1_headings
            else soup.body or html_tag or soup
        )

        add_manual_issue(
            manual_issues,
            "page-has-heading-one",
            "The page does not have a meaningful level-one heading",
            reference,
            "Add a meaningful h1 heading that describes the main purpose or content of the page."
        )

    # -----------------------------------------------------
    # 5. HEADING ORDER
    # -----------------------------------------------------

    levels = [
        int(heading.name[1])
        for heading in headings
    ]

    for index in range(1, len(levels)):

        previous = levels[index - 1]
        current = levels[index]

        if current > previous + 1:

            add_manual_issue(
                manual_issues,
                "heading-order",
                f"Heading hierarchy skips from h{previous} to h{current}",
                headings[index],
                f"Review the heading hierarchy. Consider using h{previous + 1} if it correctly represents the content structure. Do not change heading levels only for visual styling."
            )

    # -----------------------------------------------------
    # 6. IMAGE ALTERNATIVE TEXT
    # -----------------------------------------------------

    images = find_dom_elements(soup, "img")

    for index, image in enumerate(images):

        current_alt = image.get("alt")
        is_generic = (
            isinstance(current_alt, str)
            and current_alt.strip().lower() in GENERIC_ALT_VALUES
        )
        rule_name = "non-descriptive-alt" if is_generic else "image-alt"
        supplied = image_inputs.get(index)

        # User supplied image description or decorative choice.
        if supplied is not None:

            expected_src = supplied.get("src")
            actual_src = image.get("src") or ""

            # Check image identity before applying a description.
            if (
                expected_src is not None
                and expected_src != actual_src
            ):

                add_manual_issue(
                    manual_issues,
                    rule_name,
                    f"Image {index + 1}: image identity did not match",
                    image,
                    "The supplied description could not be applied because the image source did not match. Review the image and submit the correct description."
                )

                continue

            decorative = is_truthy(
                supplied.get("decorative", False)
            )

            alt_text = supplied.get("alt_text", "")

            if decorative:

                if not can_make_image_decorative(image, soup):

                    add_manual_issue(
                        manual_issues,
                        rule_name,
                        f"Image {index + 1}: decorative selection is unsafe",
                        image,
                        "This image appears to provide the accessible name of its parent link or button. Provide meaningful alternative text instead of marking it decorative."
                    )

                    continue

                image["alt"] = ""

                add_fixed_issue(
                    fixed_issues,
                    rule_name,
                    f"Image {index + 1}: alternative text updated",
                    image,
                    "Set alt=\"\" because the user explicitly identified this image as decorative."
                )

            elif isinstance(alt_text, str) and alt_text.strip():

                clean_alt = alt_text.strip()

                if clean_alt.lower() in GENERIC_ALT_VALUES:
                    add_manual_issue(
                        manual_issues,
                        "non-descriptive-alt",
                        f"Image {index + 1}: supplied alternative text is too generic",
                        image,
                        "Generic words such as 'image' or 'photo' do not describe the image. Provide a meaningful description or mark it as decorative."
                    )
                    continue

                image["alt"] = clean_alt

                add_fixed_issue(
                    fixed_issues,
                    rule_name,
                    f"Image {index + 1}: alternative text added",
                    image,
                    "Added the user-provided meaningful alternative text."
                )

            else:

                add_manual_issue(
                    manual_issues,
                    rule_name,
                    f"Image {index + 1}: description is missing",
                    image,
                    "Provide a concise description that communicates the image's purpose or meaningful information. If it is decorative, explicitly mark it as decorative."
                )

            continue

        # Image has no alt attribute.
        if current_alt is None:

            if (
                is_explicitly_decorative(image)
                and can_make_image_decorative(image, soup)
            ):

                image["alt"] = ""

                add_fixed_issue(
                    fixed_issues,
                    "image-alt",
                    f"Image {index + 1}: decorative alternative text added",
                    image,
                    "Added alt=\"\" because the image is explicitly marked as decorative and does not provide the only accessible name of an interactive parent."
                )

            else:

                add_manual_issue(
                    manual_issues,
                    "image-alt",
                    f"Image {index + 1}: alternative text is missing",
                    image,
                    "Inspect the image and provide meaningful alternative text. Use alt=\"\" only when the image is genuinely decorative."
                )

        # Image has generic alternative text.
        elif is_generic:

            add_manual_issue(
                manual_issues,
                "non-descriptive-alt",
                f"Image {index + 1}: generic alternative text detected",
                image,
                "Replace generic text with a meaningful description of the image's purpose or information."
            )

        # Existing non-empty alt text is retained.
        # Its actual accuracy still requires human review.

    # -----------------------------------------------------
    # 7. BUTTON ACCESSIBLE NAMES
    # -----------------------------------------------------

    for button in find_dom_elements(soup, "button"):

        if not has_accessible_name(button, soup):

            add_manual_issue(
                manual_issues,
                "button-name",
                "Button does not have an accessible name",
                button,
                "Give the button a meaningful accessible name using visible text, aria-label, aria-labelledby, or an appropriate text alternative for its content."
            )

    # -----------------------------------------------------
    # 8. LINK ACCESSIBLE NAMES
    # -----------------------------------------------------

    for link in find_dom_elements(soup, "a"):

        if not has_accessible_name(link, soup):

            add_manual_issue(
                manual_issues,
                "link-name",
                "Link does not have an accessible name",
                link,
                "Provide meaningful link text or an appropriate accessible name using aria-label, aria-labelledby, or meaningful alternative text on an image inside the link."
            )

    # -----------------------------------------------------
    # 9. FORM CONTROL LABELS
    # -----------------------------------------------------

    for control in find_dom_elements(
        soup,
        ["input", "select", "textarea"]
    ):

        control_type = control.get("type", "").lower()

        # Hidden controls are not user-facing form controls.
        if control_type == "hidden":
            continue

        # These input types have different naming requirements.
        if control.name == "input" and control_type in {
            "submit", "reset", "button", "image"
        }:

            if has_accessible_name(control, soup):
                continue

            add_manual_issue(
                manual_issues,
                "input-button-name",
                "Input button does not have an accessible name",
                control,
                "Provide an appropriate value or alternative text for this input button."
            )

            continue

        # Check visible or programmatic labels.
        if not has_form_accessible_name(control, soup):

            control_type_label = (
                f" ({control_type})"
                if control_type
                else ""
            )

            add_manual_issue(
                manual_issues,
                "label",
                f"Form control{control_type_label} does not have an accessible label",
                control,
                "Associate a meaningful label with this form control using a label element, aria-label, or aria-labelledby. A placeholder alone is not a reliable replacement for a label."
            )

    # -----------------------------------------------------
    # 10. DUPLICATE IDs
    # -----------------------------------------------------

    id_elements = {}
    for element in find_dom_elements(soup, attrs={"id": True}):
        el_id = element.get("id")
        if isinstance(el_id, str) and el_id.strip():
            id_elements.setdefault(el_id.strip(), []).append(element)

    for el_id, elements_with_id in id_elements.items():
        if len(elements_with_id) > 1:
            for dup_el in elements_with_id[1:]:
                add_manual_issue(
                    manual_issues,
                    "duplicate-id",
                    f"Duplicate HTML ID '{el_id}' found ({len(elements_with_id)} occurrences)",
                    dup_el,
                    "Ensure every HTML ID value is unique within the document."
                )

    # -----------------------------------------------------
    # 11. FINAL RESULT
    # -----------------------------------------------------

    corrected_html = str(soup) if fixed_issues else html

    return {
        "corrected_html": corrected_html,

        "fixed_issues": fixed_issues,
        "manual_issues": manual_issues,

        "total_fixed": len(fixed_issues),
        "total_manual": len(manual_issues),

        "html_changed": bool(fixed_issues) and (corrected_html != html)
    }
