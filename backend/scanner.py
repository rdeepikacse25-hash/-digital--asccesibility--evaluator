
import requests
from bs4 import BeautifulSoup


RECOMMENDATIONS = {

    "Missing alternative text": {
        "why": "Screen readers cannot understand the purpose of an image when no alternative text is provided.",
        "recommendation": "Add meaningful alternative text using the alt attribute. If the image is decorative, use alt=\"\".",
        "example": '<img src="logo.png" alt="Government of India logo">'
    },

    "Non-descriptive alt text": {
        "why": "Generic alternative text such as image does not explain what an image represents.",
        "recommendation": "Replace generic alternative text with a short and meaningful description.",
        "example": '<img src="minister.jpg" alt="Minister addressing the public">'
    },

    "Missing page title": {
        "why": "A meaningful page title helps users understand which webpage they are viewing.",
        "recommendation": "Add a descriptive title inside the HTML head section.",
        "example": "<title>Government Services - India</title>"
    },

    "Missing language attribute": {
        "why": "Screen readers use the page language to pronounce and interpret content correctly.",
        "recommendation": "Add the appropriate language to the HTML element.",
        "example": '<html lang="en">'
    },

    "Button has no accessible name": {
        "why": "Users of assistive technologies need to understand what a button does.",
        "recommendation": "Give the button meaningful text or an accessible label.",
        "example": '<button aria-label="Pause carousel">Pause</button>'
    },

    "Form control missing accessible label": {
        "why": "Users need to know what information should be entered into a form field.",
        "recommendation": "Associate every form control with a meaningful label.",
        "example": '<label for="email">Email address</label>'
    },

    "Link has no accessible name": {
        "why": "A link without an accessible name does not clearly communicate its purpose.",
        "recommendation": "Provide meaningful link text or an accessible label.",
        "example": '<a href="/services">View government services</a>'
    },

    "Heading level skipped": {
        "why": "Unexpected heading levels can make the page structure harder to understand.",
        "recommendation": "Use headings in a logical hierarchy such as H1, H2, H3.",
        "example": "<h1>Main heading</h1><h2>Section heading</h2>"
    },

    "Empty heading": {
        "why": "An empty heading does not provide useful structural information.",
        "recommendation": "Add meaningful heading text or remove the unnecessary heading.",
        "example": "<h2>Services</h2>"
    },

    "Iframe has no accessible name": {
        "why": "Users may not understand the purpose of an embedded iframe.",
        "recommendation": "Provide a descriptive title for the iframe.",
        "example": '<iframe title="Location map"></iframe>'
    },

    "Table has no header cells": {
        "why": "Screen readers rely on table headers to understand relationships between rows and columns.",
        "recommendation": "Use th elements for appropriate table headers.",
        "example": "<th>Name</th><th>Department</th>"
    },

    "Positive tabindex detected": {
        "why": "Positive tabindex values can create an unexpected keyboard navigation order.",
        "recommendation": "Prefer the natural document order and avoid positive tabindex values.",
        "example": '<button tabindex="0">Submit</button>'
    }
}


GENERIC_ALT_VALUES = {
    "image",
    "img",
    "photo",
    "picture",
    "image1",
    "image2",
    "photo1",
    "photo2",
    "graphic",
    "icon"
}


def create_issue(issue_type, severity, element, wcag, category):

    info = RECOMMENDATIONS.get(
        issue_type,
        {
            "why": "This may create an accessibility barrier for some users.",
            "recommendation": "Review this element and improve its accessibility.",
            "example": ""
        }
    )

    return {
        "type": issue_type,
        "severity": severity,
        "element": element,
        "wcag": wcag,
        "category": category,
        "why": info["why"],
        "recommendation": info["recommendation"],
        "example": info["example"],
        "affected_count": 1
    }


def calculate_custom_score(issues):

    severity_rank = {
        "critical": 4,
        "serious": 3,
        "moderate": 2,
        "minor": 1
    }

    # Count each rule only once.
    unique_rules = {}

    for issue in issues:

        rule = issue["type"]
        severity = issue["severity"]

        if (
            rule not in unique_rules
            or severity_rank[severity] > severity_rank[unique_rules[rule]]
        ):
            unique_rules[rule] = severity

    counts = {
        "critical": 0,
        "serious": 0,
        "moderate": 0,
        "minor": 0
    }

    for severity in unique_rules.values():
        counts[severity] += 1

    score = (
        100
        - counts["critical"] * 10
        - counts["serious"] * 5
        - counts["moderate"] * 2
        - counts["minor"] * 1
    )

    score = max(0, min(100, score))

    if score >= 90:
        status = "Good"
    elif score >= 75:
        status = "Needs Improvement"
    elif score >= 50:
        status = "Poor"
    else:
        status = "Critical"

    return score, status, counts, len(unique_rules)


def scan_website(url):

    issues = []
    structural_warnings = []

    try:

        response = requests.get(
            url,
            timeout=15,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 "
                    "(KHTML, like Gecko) "
                    "Chrome/120 Safari/537.36"
                )
            }
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

    except requests.RequestException as e:

        return {
            "url": url,
            "scan_success": False,
            "total_issues": 0,
            "total_rules": 0,
            "affected_elements": 0,
            "severity_counts": {
                "critical": 0,
                "serious": 0,
                "moderate": 0,
                "minor": 0
            },
            "score": None,
            "status": "Scan Incomplete",
            "issues": [],
            "structural_warnings": [],
            "structural_warning_count": 0,
            "error": str(e)
        }

    except Exception as e:

        return {
            "url": url,
            "scan_success": False,
            "total_issues": 0,
            "total_rules": 0,
            "affected_elements": 0,
            "severity_counts": {
                "critical": 0,
                "serious": 0,
                "moderate": 0,
                "minor": 0
            },
            "score": None,
            "status": "Scan Incomplete",
            "issues": [],
            "structural_warnings": [],
            "structural_warning_count": 0,
            "error": str(e)
        }

    # -------------------------------------------------
    # 1. IMAGE ALTERNATIVE TEXT
    # -------------------------------------------------

    for img in soup.find_all("img"):

        alt = img.get("alt")

        if alt is None:

            issues.append(
                create_issue(
                    "Missing alternative text",
                    "critical",
                    f"Image: {img.get('src', 'Unknown')}",
                    "1.1.1",
                    "Perceivable"
                )
            )

        else:

            alt_clean = alt.strip().lower()

            # Empty alt is allowed for decorative images.
            if alt_clean == "":
                continue

            if alt_clean in GENERIC_ALT_VALUES:

                issues.append(
                    create_issue(
                        "Non-descriptive alt text",
                        "moderate",
                        f"Image: {img.get('src', 'Unknown')}",
                        "1.1.1",
                        "Perceivable"
                    )
                )

    # -------------------------------------------------
    # 2. PAGE TITLE
    # -------------------------------------------------

    page_title = soup.find("title")

    if not page_title or not page_title.get_text(strip=True):

        issues.append(
            create_issue(
                "Missing page title",
                "serious",
                "<title>",
                "2.4.2",
                "Operable"
            )
        )

    # -------------------------------------------------
    # 3. LANGUAGE ATTRIBUTE
    # -------------------------------------------------

    html = soup.find("html")
    lang = html.get("lang") if html else None

    if not html or not (isinstance(lang, str) and lang.strip()):

        issues.append(
            create_issue(
                "Missing language attribute",
                "serious",
                "<html>",
                "3.1.1",
                "Understandable"
            )
        )

    # -------------------------------------------------
    # 4. BUTTON ACCESSIBLE NAME
    # -------------------------------------------------

    for button in soup.find_all("button"):

        button_text = button.get_text(
            " ",
            strip=True
        )

        aria_label = (button.get("aria-label") or "").strip()
        aria_labelledby = (button.get("aria-labelledby") or "").strip()
        title = (button.get("title") or "").strip()

        # An image with meaningful non-empty alt text can provide a name.
        image_name = any(
            isinstance(img.get("alt"), str)
            and img.get("alt").strip()
            and img.get("alt").strip().lower() not in GENERIC_ALT_VALUES
            for img in button.find_all("img")
        )

        has_name = (
            bool(button_text)
            or bool(aria_label)
            or bool(aria_labelledby)
            or bool(title)
            or image_name
        )

        if not has_name:

            issues.append(
                create_issue(
                    "Button has no accessible name",
                    "serious",
                    str(button)[:300],
                    "4.1.2",
                    "Robust"
                )
            )

    # -------------------------------------------------
    # 5. FORM CONTROL LABELS
    # -------------------------------------------------

    for control in soup.find_all(
        ["input", "select", "textarea"]
    ):

        input_type = control.get("type", "").lower()

        if input_type in [
            "hidden",
            "submit",
            "button",
            "reset",
            "image"
        ]:
            continue

        control_id = control.get("id")

        aria_label = (control.get("aria-label") or "").strip()
        aria_labelledby = (control.get("aria-labelledby") or "").strip()

        label_found = False

        # Check label using for attribute.
        if control_id:

            label = soup.find(
                "label",
                attrs={"for": control_id}
            )

            if label and label.get_text(strip=True):
                label_found = True

        # Check whether control is inside a label.
        if not label_found:

            parent_label = control.find_parent("label")

            if (
                parent_label
                and parent_label.get_text(strip=True)
            ):
                label_found = True

        if (
            not label_found
            and not aria_label
            and not aria_labelledby
        ):

            issues.append(
                create_issue(
                    "Form control missing accessible label",
                    "serious",
                    str(control)[:300],
                    "1.3.1",
                    "Perceivable"
                )
            )

    # -------------------------------------------------
    # 6. LINK ACCESSIBLE NAME
    # -------------------------------------------------

    for link in soup.find_all("a"):

        link_text = link.get_text(
            " ",
            strip=True
        )

        aria_label = (link.get("aria-label") or "").strip()
        aria_labelledby = (link.get("aria-labelledby") or "").strip()
        title = (link.get("title") or "").strip()

        image_has_name = any(
            isinstance(img.get("alt"), str)
            and img.get("alt").strip()
            and img.get("alt").strip().lower() not in GENERIC_ALT_VALUES
            for img in link.find_all("img")
        )

        has_name = (
            bool(link_text)
            or bool(aria_label)
            or bool(aria_labelledby)
            or bool(title)
            or image_has_name
        )

        if not has_name:

            issues.append(
                create_issue(
                    "Link has no accessible name",
                    "serious",
                    str(link)[:300],
                    "2.4.4",
                    "Operable"
                )
            )

    # -------------------------------------------------
    # 7. HEADING HIERARCHY
    # -------------------------------------------------

    headings = soup.find_all(
        ["h1", "h2", "h3", "h4", "h5", "h6"]
    )

    previous_level = None

    for heading in headings:

        heading_text = heading.get_text(
            " ",
            strip=True
        )

        if not heading_text:

            issues.append(
                create_issue(
                    "Empty heading",
                    "minor",
                    str(heading)[:200],
                    "1.3.1",
                    "Perceivable"
                )
            )

        level = int(heading.name[1])

        if (
            previous_level is not None
            and level > previous_level + 1
        ):

            issues.append(
                create_issue(
                    "Heading level skipped",
                    "moderate",
                    str(heading)[:200],
                    "1.3.1",
                    "Perceivable"
                )
            )

        previous_level = level

    # -------------------------------------------------
    # 8. IFRAMES
    # -------------------------------------------------

    for iframe in soup.find_all("iframe"):

        iframe_title = iframe.get("title")
        aria_label = iframe.get("aria-label")
        aria_labelledby = iframe.get("aria-labelledby")

        if not (
            iframe_title
            or aria_label
            or aria_labelledby
        ):

            issues.append(
                create_issue(
                    "Iframe has no accessible name",
                    "serious",
                    str(iframe)[:300],
                    "4.1.2",
                    "Robust"
                )
            )

    # -------------------------------------------------
    # 9. TABLE HEADERS
    # -------------------------------------------------

    for table in soup.find_all("table"):

        headers = table.find_all("th")

        if not headers:

            issues.append(
                create_issue(
                    "Table has no header cells",
                    "moderate",
                    str(table)[:300],
                    "1.3.1",
                    "Perceivable"
                )
            )

    # -------------------------------------------------
    # 10. POSITIVE TABINDEX
    # -------------------------------------------------

    for element in soup.find_all(
        attrs={"tabindex": True}
    ):

        tabindex = element.get("tabindex")

        try:

            if int(tabindex) > 0:

                issues.append(
                    create_issue(
                        "Positive tabindex detected",
                        "serious",
                        str(element)[:300],
                        "2.4.3",
                        "Operable"
                    )
                )

        except (ValueError, TypeError):

            pass

    # -------------------------------------------------
    # 11. DUPLICATE IDs
    # -------------------------------------------------

    id_counts = {}

    for element in soup.find_all(attrs={"id": True}):

        element_id = element.get("id")

        if isinstance(element_id, str) and element_id.strip():
            clean_id = element_id.strip()

            id_counts[clean_id] = (
                id_counts.get(clean_id, 0) + 1
            )

    for element_id, count in id_counts.items():

        if count > 1:

            structural_warnings.append({
                "type": "Duplicate IDs",
                "severity": "warning",
                "element": f'id="{element_id}" appears {count} times',
                "category": "Structural HTML heuristic",
                "recommendation": (
                    "Ensure every id value is unique within the webpage."
                )
            })

    # -------------------------------------------------
    # 12. CALCULATE SCORE AND COUNTS
    # -------------------------------------------------

    score, status, severity_counts, total_rules = (
        calculate_custom_score(issues)
    )

    affected_elements = sum(
        issue.get("affected_count", 1)
        for issue in issues
    )

    # -------------------------------------------------
    # 13. FINAL RESPONSE
    # -------------------------------------------------

    return {

        "url": url,

        "scan_success": True,

        "total_issues": total_rules,

        "total_rules": total_rules,

        "affected_elements": affected_elements,

        "score": score,

        "status": status,

        "severity_counts": severity_counts,

        "issues": issues,

        "structural_warnings": structural_warnings,

        "structural_warning_count": len(
            structural_warnings
        )

    }
