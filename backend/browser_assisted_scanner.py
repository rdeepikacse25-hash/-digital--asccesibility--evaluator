
from bs4 import BeautifulSoup
from collections import Counter
import re

from auto_fixer import (
    GENERIC_ALT_VALUES,
    find_dom_elements,
    has_accessible_name,
    has_aria_label,
    has_form_accessible_name,
    has_valid_labelledby,
)


def analyze_html_file(html_content: str, filename: str):
    soup = BeautifulSoup(html_content, "html.parser")

    issues = []

    def add_issue(rule_id, impact, description, recommendation, count=1):
        issues.append({
            "id": rule_id,
            "impact": impact,
            "description": description,
            "recommendation": recommendation,
            "count": count
        })

    # 1. HTML language
    html_tag = soup.find("html")
    html_lang = html_tag.get("lang") if html_tag else None

    if not html_tag or not (isinstance(html_lang, str) and html_lang.strip()):
        add_issue(
            "html-has-lang",
            "serious",
            "The HTML element does not specify a page language.",
            "Add an appropriate lang attribute, such as lang='en'."
        )

    # 2. Page title
    title = soup.find("title")

    if not title or not title.get_text(" ", strip=True):
        add_issue(
            "document-title",
            "serious",
            "The page does not have a meaningful document title.",
            "Add a descriptive title inside the head element."
        )

    # 3. Images need alternative text (missing vs generic)
    images = find_dom_elements(soup, "img")
    missing_alt = [
        img for img in images
        if img.get("alt") is None
    ]

    if missing_alt:
        add_issue(
            "image-alt",
            "critical",
            "Some images do not have an alt attribute.",
            "Add descriptive alt text to informative images. Use alt='' for decorative images.",
            len(missing_alt)
        )

    generic_alt = [
        img for img in images
        if isinstance(img.get("alt"), str)
        and img.get("alt").strip().lower() in GENERIC_ALT_VALUES
    ]

    if generic_alt:
        add_issue(
            "non-descriptive-alt",
            "moderate",
            "Some images use generic alternative text such as 'image' or 'photo'.",
            "Replace generic alt values with a concise, meaningful description of the image.",
            len(generic_alt)
        )

    # 4. Buttons need accessible names
    unnamed_buttons = [
        button for button in find_dom_elements(soup, "button")
        if not has_accessible_name(button, soup)
    ]

    if unnamed_buttons:
        add_issue(
            "button-name",
            "serious",
            "Some buttons do not have an accessible name.",
            "Add visible text, aria-label, or aria-labelledby.",
            len(unnamed_buttons)
        )

    # 5. Links need accessible names
    unnamed_links = [
        link for link in find_dom_elements(soup, "a")
        if not has_accessible_name(link, soup)
    ]

    if unnamed_links:
        add_issue(
            "link-name",
            "serious",
            "Some links do not have an accessible name.",
            "Add descriptive link text or an appropriate accessible name.",
            len(unnamed_links)
        )

    # 6. Form controls & input buttons need accessible labels/names
    unnamed_input_buttons = []
    unlabeled_controls = []

    for control in find_dom_elements(soup, ["input", "select", "textarea"]):
        control_type = control.get("type", "").lower()

        if control_type == "hidden":
            continue

        if control.name == "input" and control_type in {
            "submit", "reset", "button", "image"
        }:
            if not has_accessible_name(control, soup):
                unnamed_input_buttons.append(control)
            continue

        if not has_form_accessible_name(control, soup):
            unlabeled_controls.append(control)

    if unnamed_input_buttons:
        add_issue(
            "input-button-name",
            "serious",
            "Some input buttons do not have an accessible name.",
            "Provide a meaningful value, alt, or aria-label for each input button.",
            len(unnamed_input_buttons)
        )

    if unlabeled_controls:
        add_issue(
            "label",
            "serious",
            "Some form controls do not have an associated label.",
            "Associate each form control with a label or accessible name.",
            len(unlabeled_controls)
        )

    # 7. Main landmark
    if (
        not find_dom_elements(soup, "main")
        and not find_dom_elements(soup, attrs={"role": "main"})
    ):
        add_issue(
            "landmark-one-main",
            "moderate",
            "The page does not contain a main landmark.",
            "Wrap the primary page content in a main element."
        )

    # 8. Main heading (must be meaningful)
    h1_headings = find_dom_elements(soup, "h1")
    meaningful_h1 = [
        heading for heading in h1_headings
        if heading.get_text(" ", strip=True)
        or has_aria_label(heading)
        or has_valid_labelledby(heading, soup)
    ]

    if not meaningful_h1:
        add_issue(
            "page-has-heading-one",
            "moderate",
            "The page does not contain a meaningful H1 heading.",
            "Add a descriptive level-one heading for the main page content."
        )

    # 9. Heading order
    heading_levels = [
        int(tag.name[1])
        for tag in find_dom_elements(soup, re.compile(r"^h[1-6]$"))
    ]

    skipped_headings = 0

    for previous, current in zip(heading_levels, heading_levels[1:]):
        if current > previous + 1:
            skipped_headings += 1

    if skipped_headings:
        add_issue(
            "heading-order",
            "moderate",
            "The heading structure skips one or more heading levels.",
            "Use headings in a logical order without skipping levels.",
            skipped_headings
        )

    # 10. Duplicate IDs (ignore empty/whitespace IDs)
    ids = [
        tag.get("id").strip()
        for tag in find_dom_elements(soup, attrs={"id": True})
        if isinstance(tag.get("id"), str) and tag.get("id").strip()
    ]

    duplicates = sum(
        count - 1
        for count in Counter(ids).values()
        if count > 1
    )

    if duplicates:
        add_issue(
            "duplicate-id",
            "moderate",
            "The page contains duplicate HTML IDs.",
            "Ensure every ID value is unique within the page.",
            duplicates
        )

    # Project-specific indicative score, not an official WCAG score
    # Each unique accessibility rule is counted once.

    severity_counts = {
        "critical": 0,
        "serious": 0,
        "moderate": 0,
        "minor": 0,
    }

    for issue in issues:
        impact = issue["impact"]

        if impact in severity_counts:
            severity_counts[impact] += 1

    penalties = {
        "critical": 10,
        "serious": 5,
        "moderate": 2,
        "minor": 1
    }

    total_penalty = sum(
        penalties[severity] * count
        for severity, count in severity_counts.items()
    )

    score = max(0, 100 - total_penalty)

    return {
        "filename": filename,
        "scan_mode": "HTML snapshot",
        "scan_status": "completed",
        "score": score,
        "score_status": (
            "Good" if score >= 90 else
            "Needs Improvement" if score >= 75 else
            "Poor" if score >= 50 else
            "Critical"
        ),
        "total_issues": len(issues),
        "affected_elements": sum(i["count"] for i in issues),
        "severity_counts": severity_counts,
        "issues": issues,
        "limitations": [
            "This scan analyzes the uploaded HTML snapshot only.",
            "JavaScript-generated content may not be included.",
            "Colour contrast and keyboard behaviour are not fully tested.",
            "This is not a complete WCAG conformance audit."
        ]
    }
