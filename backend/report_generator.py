
import base64
from io import BytesIO
from xml.sax.saxutils import escape
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    Image
)


def generate_accessibility_pdf(scan_data):
    """
    Generate a PDF accessibility report from scan results.
    Returns the PDF as bytes.
    """

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=12
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        spaceBefore=12,
        spaceAfter=7
    )

    body_style = styles["BodyText"]

    small_style = ParagraphStyle(
        "SmallText",
        parent=body_style,
        fontSize=8,
        leading=11,
        wordWrap="CJK"
    )

    story = []

    def safe_text(value):
        if value is None or value == "":
            return "Not available"

        if isinstance(value, (dict, list)):
            value = str(value)

        return escape(str(value))

    def add_paragraph(label, value):
        story.append(
            Paragraph(
                f"<b>{safe_text(label)}:</b> {safe_text(value)}",
                body_style
            )
        )
        story.append(Spacer(1, 5))

    # --------------------------------------------------
    # 1. REPORT TITLE
    # --------------------------------------------------

    story.append(
        Paragraph("Website Accessibility Report", title_style)
    )

    story.append(
        Paragraph(
            f"Generated on: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
            body_style
        )
    )

    story.append(Spacer(1, 15))

    # --------------------------------------------------
    # 2. WEBSITE DETAILS
    # --------------------------------------------------

    story.append(
        Paragraph("1. Website Details", heading_style)
    )

    add_paragraph(
        "Website URL",
        scan_data.get("url", "Not available")
    )

    add_paragraph(
        "Scoring source",
        scan_data.get("scoring_source", "Not available")
    )

    # --------------------------------------------------
    # 3. ACCESSIBILITY SCORE
    # --------------------------------------------------

    story.append(
        Paragraph("2. Accessibility Score", heading_style)
    )

    score = scan_data.get("accessibility_score")
    if score is None:
        score = scan_data.get("score")

    issues = scan_data.get("issues", []) or []

    score_status = (
        scan_data.get("score_status")
        or scan_data.get("status")
    )
    if not score_status:
        if isinstance(score, (int, float)):
            score_status = (
                "Good" if score >= 90 else
                "Needs Improvement" if score >= 75 else
                "Poor" if score >= 50 else
                "Critical"
            )
        else:
            score_status = "Not available"

    total_issues = scan_data.get("total_issues")
    if total_issues is None:
        total_issues = len(issues)

    add_paragraph(
        "Accessibility score",
        score if score is not None else "Not available"
    )
    add_paragraph("Score status", score_status)
    add_paragraph("Total issues", total_issues)

    affected_elements = scan_data.get("affected_elements")
    if affected_elements is not None:
        add_paragraph("Affected elements", affected_elements)

    # --------------------------------------------------
    # 4. SEVERITY BREAKDOWN
    # --------------------------------------------------

    story.append(
        Paragraph("3. Severity Breakdown", heading_style)
    )

    severity_counts = scan_data.get("severity_counts", {}) or {}
    if not severity_counts and issues:
        severity_counts = {"critical": 0, "serious": 0, "moderate": 0, "minor": 0}
        for issue in issues:
            if isinstance(issue, dict):
                sev = str(issue.get("severity") or issue.get("impact") or "moderate").lower()
                if sev in severity_counts:
                    severity_counts[sev] += 1

    severity_data = [
        ["Severity", "Number of issues"],
        ["Critical", severity_counts.get("critical", 0)],
        ["Serious", severity_counts.get("serious", 0)],
        ["Moderate", severity_counts.get("moderate", 0)],
        ["Minor", severity_counts.get("minor", 0)]
    ]

    severity_table = Table(
        severity_data,
        colWidths=[75 * mm, 75 * mm]
    )

    severity_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("ALIGN", (1, 1), (1, -1), "CENTER")
    ]))

    story.append(severity_table)

    # --------------------------------------------------
    # 5. WCAG SUMMARY
    # --------------------------------------------------

    story.append(
        Paragraph("4. WCAG Screening Summary", heading_style)
    )

    wcag_summary = scan_data.get(
        "wcag_summary",
        scan_data.get("wcag_compliance")
    )

    if isinstance(wcag_summary, list) and wcag_summary:

        for item in wcag_summary:
            story.append(
                Paragraph(
                    f"- {safe_text(item)}",
                    body_style
                )
            )
            story.append(Spacer(1, 4))

    elif wcag_summary:
        add_paragraph("WCAG summary", wcag_summary)

    else:
        wcag_refs = []
        for issue in issues:
            if not isinstance(issue, dict):
                continue
            wcag_val = issue.get("wcag") or issue.get("wcag_criteria")
            if wcag_val and str(wcag_val) not in wcag_refs:
                wcag_refs.append(str(wcag_val))
            for tag in issue.get("tags", []) or []:
                tag_str = str(tag)
                if tag_str.lower().startswith("wcag") and tag_str not in wcag_refs:
                    wcag_refs.append(tag_str)

        if issues:
            add_paragraph(
                "Indicative screening result",
                f"{len(issues)} unique rule(s) flagged across automated checks"
            )
            if wcag_refs:
                add_paragraph(
                    "Related WCAG references/tags",
                    ", ".join(wcag_refs[:12])
                )
        else:
            add_paragraph(
                "Indicative screening result",
                "No accessibility issues detected by automated rules"
            )

        story.append(
            Paragraph(
                "<i>Note: Scores and summaries are indicative automated "
                "screening results based on project-specific heuristics and "
                "do not represent official WCAG compliance certification.</i>",
                small_style
            )
        )
        story.append(Spacer(1, 5))

    # --------------------------------------------------
    # 6. DETAILED ACCESSIBILITY ISSUES
    # --------------------------------------------------

    story.append(
        Paragraph(
            "5. Detailed Accessibility Issues",
            heading_style
        )
    )

    issues = scan_data.get("issues", []) or []

    if not issues:

        story.append(
            Paragraph(
                "No accessibility issues were reported.",
                body_style
            )
        )

    else:

        for index, issue in enumerate(issues, start=1):

            if not isinstance(issue, dict):
                issue = {"description": str(issue)}

            issue_title = (
                issue.get("type")
                or issue.get("rule")
                or issue.get("id")
                or issue.get("description")
                or f"Issue {index}"
            )

            story.append(
                Paragraph(
                    f"<b>{index}. {safe_text(issue_title)}</b>",
                    body_style
                )
            )

            story.append(
                Paragraph(
                    f"<b>Severity:</b> "
                    f"{safe_text(issue.get('severity') or issue.get('impact'))}",
                    small_style
                )
            )

            description = (
                issue.get("description")
                or issue.get("message")
                or issue.get("help")
                or "Not available"
            )

            story.append(
                Paragraph(
                    f"<b>Description:</b> {safe_text(description)}",
                    small_style
                )
            )

            # WCAG information
            wcag_value = (
                issue.get("wcag")
                or issue.get("wcag_criteria")
            )

            if not wcag_value:

                tags = issue.get("tags", [])

                if isinstance(tags, list):

                    wcag_tags = [
                        str(tag)
                        for tag in tags
                        if str(tag).lower().startswith("wcag")
                    ]

                    if wcag_tags:
                        wcag_value = ", ".join(wcag_tags)

            story.append(
                Paragraph(
                    f"<b>WCAG:</b> {safe_text(wcag_value)}",
                    small_style
                )
            )

            # ------------------------------------------
            # AFFECTED ELEMENT DETAILS
            # ------------------------------------------

            nodes = issue.get("nodes", [])

            if isinstance(nodes, list) and nodes:

                story.append(
                    Paragraph(
                        f"<b>Affected elements:</b> {len(nodes)}",
                        small_style
                    )
                )

                # Display maximum 3 elements per issue.
                for node_index, node in enumerate(nodes[:3], start=1):

                    if not isinstance(node, dict):
                        continue

                    story.append(
                        Paragraph(
                            f"<b>Affected element {node_index}</b>",
                            small_style
                        )
                    )

                    # CSS selector
                    target = node.get("target", [])

                    if isinstance(target, list):
                        target = ", ".join(
                            str(value) for value in target
                        )

                    if target:

                        story.append(
                            Paragraph(
                                f"<b>CSS selector:</b> {safe_text(target)}",
                                small_style
                            )
                        )

                    # HTML snippet
                    html_element = node.get("html")

                    if html_element:

                        html_element = str(html_element)

                        if len(html_element) > 400:
                            html_element = html_element[:400] + "..."

                        story.append(
                            Paragraph(
                                f"<b>HTML snippet:</b> "
                                f"{safe_text(html_element)}",
                                small_style
                            )
                        )

                    # Axe failure explanation
                    failure_summary = node.get("failureSummary")

                    if failure_summary:

                        failure_summary = str(failure_summary)

                        if len(failure_summary) > 600:
                            failure_summary = (
                                failure_summary[:600] + "..."
                            )

                        story.append(
                            Paragraph(
                                f"<b>Why this element failed:</b> "
                                f"{safe_text(failure_summary)}",
                                small_style
                            )
                        )

                    story.append(Spacer(1, 5))

                if len(nodes) > 3:

                    story.append(
                        Paragraph(
                            f"<i>{len(nodes) - 3} additional "
                            f"affected elements not displayed.</i>",
                            small_style
                        )
                    )

            else:

                # Fallback for custom scanner and HTML snapshot issues.
                issue_count = issue.get(
                    "affected_count",
                    issue.get("count", 1)
                )
                story.append(
                    Paragraph(
                        f"<b>Affected elements:</b> {safe_text(issue_count)}",
                        small_style
                    )
                )

                custom_elements = issue.get("custom_elements") or []
                if isinstance(custom_elements, list) and custom_elements:
                    for el_idx, el_text in enumerate(custom_elements[:3], start=1):
                        story.append(
                            Paragraph(
                                f"<b>Element {el_idx}:</b> {safe_text(el_text)}",
                                small_style
                            )
                        )
                    if len(custom_elements) > 3:
                        story.append(
                            Paragraph(
                                f"<i>{len(custom_elements) - 3} additional "
                                f"affected elements not displayed.</i>",
                                small_style
                            )
                        )
                else:
                    affected_element = (
                        issue.get("element")
                        or issue.get("selector")
                    )

                    if affected_element:
                        story.append(
                            Paragraph(
                                f"<b>Affected element:</b> "
                                f"{safe_text(affected_element)}",
                                small_style
                            )
                        )

            # ------------------------------------------
            # SUGGESTED FIX
            # ------------------------------------------

            suggestion = (
                issue.get("suggestion")
                or issue.get("recommendation")
                or issue.get("fix")
                or "Review the affected element and follow the relevant WCAG guidance."
            )

            story.append(
                Paragraph(
                    f"<b>Suggested fix:</b> {safe_text(suggestion)}",
                    small_style
                )
            )

            story.append(Spacer(1, 10))

    structural_warnings = scan_data.get("structural_warnings", []) or []
    if structural_warnings:
        story.append(
            Paragraph("6. Structural HTML Warnings", heading_style)
        )
        for idx, warning in enumerate(structural_warnings, start=1):
            if not isinstance(warning, dict):
                warning = {"element": str(warning)}
            story.append(
                Paragraph(
                    f"<b>{idx}. {safe_text(warning.get('type', 'Structural warning'))}:</b> "
                    f"{safe_text(warning.get('element', ''))}",
                    small_style
                )
            )
            if warning.get("recommendation"):
                story.append(
                    Paragraph(
                        f"<b>Recommendation:</b> {safe_text(warning.get('recommendation'))}",
                        small_style
                    )
                )
            story.append(Spacer(1, 5))

    # --------------------------------------------------
    # 7. GENERATE PDF
    # --------------------------------------------------

    document.build(story)

    pdf_bytes = buffer.getvalue()

    buffer.close()

    return pdf_bytes


def generate_auto_fix_pdf(auto_fix_data):
    """Generate a detailed PDF report for HTML auto-fix results."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle(
        "AutoFixTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#2563eb"),
        spaceAfter=12
    )

    heading_style = ParagraphStyle(
        "AutoFixHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        spaceBefore=12,
        spaceAfter=7
    )

    body_style = styles["BodyText"]

    detail_style = ParagraphStyle(
        "AutoFixDetail",
        parent=body_style,
        fontSize=9,
        leading=13,
        wordWrap="CJK"
    )

    def safe_text(value):
        if value is None or value == "":
            return "Not available"
        return escape(str(value))

    def get_score(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def add_detail(label, value):
        story.append(
            Paragraph(
                f"<b>{safe_text(label)}:</b> {safe_text(value)}",
                body_style
            )
        )
        story.append(Spacer(1, 5))

    # --------------------------------------------------
    # 1. REPORT HEADER
    # --------------------------------------------------

    story.append(
        Paragraph("Accessibility Auto-Fix Report", title_style)
    )

    story.append(
        Paragraph(
            f"Generated on: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
            body_style
        )
    )

    story.append(Spacer(1, 12))

    story.append(Paragraph("1. Website Details", heading_style))

    display_target = (
        auto_fix_data.get("url")
        or (
            f"HTML Upload: {auto_fix_data.get('filename')}"
            if auto_fix_data.get("filename")
            else "Not available"
        )
    )
    add_detail("Website URL", display_target)

    original_ok = auto_fix_data.get("original_scan_success")
    if original_ok is None and auto_fix_data.get("success") is True:
        original_ok = True
    add_detail(
        "Original scan successful",
        original_ok if original_ok is not None else "Not available"
    )

    corrected_ok = auto_fix_data.get("corrected_scan_success")
    if corrected_ok is None and auto_fix_data.get("success") is True:
        corrected_ok = True
    add_detail(
        "Corrected scan successful",
        corrected_ok if corrected_ok is not None else "Not available"
    )

    # --------------------------------------------------
    # 2. ACCESSIBILITY SCORE COMPARISON
    # --------------------------------------------------

    story.append(
        Paragraph("2. Accessibility Score Comparison", heading_style)
    )

    original_score = auto_fix_data.get("original_score")
    corrected_score = auto_fix_data.get("corrected_score")

    original_numeric = get_score(original_score)
    corrected_numeric = get_score(corrected_score)

    if original_numeric is not None and corrected_numeric is not None:
        improvement = corrected_numeric - original_numeric
        improvement_text = f"{improvement:+g}"
    else:
        improvement_text = "Not available"

    score_data = [
        ["Original Score", "Corrected Score", "Improvement"],
        [
            str(original_score if original_score is not None else "N/A"),
            str(corrected_score if corrected_score is not None else "N/A"),
            improvement_text
        ]
    ]

    score_table = Table(
        score_data,
        colWidths=[55 * mm] * 3
    )

    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER")
    ]))

    story.append(score_table)

    story.append(Spacer(1, 5))

    add_detail(
        "Original score status",
        auto_fix_data.get("original_score_status", "Not available")
    )

    add_detail(
        "Corrected score status",
        auto_fix_data.get("corrected_score_status", "Not available")
    )

    # --------------------------------------------------
    # 3. ISSUES BY SEVERITY
    # --------------------------------------------------

    story.append(
        Paragraph("3. Issues Detected by Severity", heading_style)
    )

    original_counts = auto_fix_data.get(
        "original_severity_counts", {}
    ) or {}

    corrected_counts = auto_fix_data.get(
        "corrected_severity_counts", {}
    ) or {}

    severity_data = [
        ["Severity", "Original", "Corrected"]
    ]

    for severity in ["critical", "serious", "moderate", "minor"]:
        severity_data.append([
            severity.capitalize(),
            str(original_counts.get(severity, 0)),
            str(corrected_counts.get(severity, 0))
        ])

    original_total = sum(
        int(original_counts.get(s, 0) or 0)
        for s in ["critical", "serious", "moderate", "minor"]
    )

    corrected_total = sum(
        int(corrected_counts.get(s, 0) or 0)
        for s in ["critical", "serious", "moderate", "minor"]
    )

    severity_data.append([
        "Total",
        str(original_total),
        str(corrected_total)
    ])

    severity_table = Table(
        severity_data,
        colWidths=[60 * mm] * 3
    )

    severity_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e2e8f0")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("ALIGN", (1, 1), (-1, -1), "CENTER")
    ]))

    story.append(severity_table)

    story.append(Spacer(1, 5))

    story.append(
        Paragraph(
            "<i>Note: Severity totals represent scanner-classified "
            "issues. Manual attention items are listed separately "
            "because they may include additional items requiring "
            "human review.</i>",
            detail_style
        )
    )

    # --------------------------------------------------
    # 4. AUTOMATICALLY FIXED ISSUES
    # --------------------------------------------------

    story.append(
        Paragraph("4. Automatically Fixed Issues", heading_style)
    )

    fixed_issues = auto_fix_data.get("fixed_issues", []) or []

    if fixed_issues:
        for index, item in enumerate(fixed_issues, start=1):

            if not isinstance(item, dict):
                item = {"description": str(item)}

            rule = (
                item.get("rule")
                or item.get("issue")
                or item.get("type")
                or f"Correction {index}"
            )

            description = (
                item.get("description")
                or item.get("fix")
                or item.get("recommendation")
                or "Correction details were not provided."
            )

            story.append(
                Paragraph(
                    f"<b>{index}. {safe_text(rule)}</b>",
                    body_style
                )
            )

            story.append(
                Paragraph(
                    f"<b>Correction applied:</b> {safe_text(description)}",
                    detail_style
                )
            )

            fixed_element = (
                item.get("element")
                or item.get("html_element")
                or item.get("selector")
            )
            if fixed_element:
                story.append(
                    Paragraph(
                        f"<b>Affected HTML element:</b> {safe_text(fixed_element)}",
                        detail_style
                    )
                )

            story.append(Spacer(1, 8))

    else:
        story.append(
            Paragraph(
                "No automatic corrections were recorded.",
                body_style
            )
        )

    add_detail(
        "Total automatically fixed",
        len(fixed_issues)
    )

    # --------------------------------------------------
    # 5. ISSUES REQUIRING MANUAL ATTENTION
    # --------------------------------------------------

    story.append(
        Paragraph("5. Issues Requiring Manual Attention", heading_style)
    )

    manual_issues = auto_fix_data.get("manual_issues", []) or []

    if manual_issues:
        for index, item in enumerate(manual_issues, start=1):

            if not isinstance(item, dict):
                item = {"description": str(item)}

            rule = (
                item.get("rule")
                or item.get("issue")
                or item.get("type")
                or f"Manual issue {index}"
            )

            description = (
                item.get("description")
                or item.get("recommendation")
                or item.get("fix")
                or "Manual inspection is required."
            )

            element = (
                item.get("element")
                or item.get("html_element")
                or item.get("affected_element")
                or item.get("selector")
            )

            story.append(
                Paragraph(
                    f"<b>{index}. {safe_text(rule)}</b>",
                    body_style
                )
            )

            story.append(
                Paragraph(
                    f"<b>Details:</b> {safe_text(description)}",
                    detail_style
                )
            )

            if element:
                story.append(
                    Paragraph(
                        f"<b>Affected HTML element:</b> {safe_text(element)}",
                        detail_style
                    )
                )
            else:
                story.append(
                    Paragraph(
                        "<b>Affected HTML element:</b> "
                        "Not identified by the current auto-fixer.",
                        detail_style
                    )
                )

            story.append(Spacer(1, 9))

    else:
        story.append(
            Paragraph(
                "No manual issues were recorded.",
                body_style
            )
        )

    # Always calculate this from the actual displayed list.
    add_detail(
        "Total requiring manual attention",
        len(manual_issues)
    )

    # --------------------------------------------------
    # 6. SCAN LIMITATIONS / ERRORS
    # --------------------------------------------------

    original_error = auto_fix_data.get("original_scan_error")
    corrected_error = auto_fix_data.get("corrected_scan_error")

    if original_error or corrected_error:
        story.append(
            Paragraph("6. Scan Information", heading_style)
        )

        if original_error:
            add_detail("Original scan error", original_error)

        if corrected_error:
            add_detail("Corrected scan error", corrected_error)

    # --------------------------------------------------
    # 7. BEFORE AND AFTER SCREENSHOTS
    # --------------------------------------------------

    story.append(
        Paragraph("7. Before and After Screenshots", heading_style)
    )

    for heading, key, err_key in [
        ("Original Website Screenshot", "before_screenshot", "before_screenshot_error"),
        ("Corrected Website Screenshot", "after_screenshot", "after_screenshot_error")
    ]:

        screenshot = auto_fix_data.get(key)

        if screenshot:
            story.append(Spacer(1, 8))
            story.append(
                Paragraph(heading, styles["Heading3"])
            )

            try:
                # Support both raw base64 and data URL formats.
                if isinstance(screenshot, str) and "," in screenshot:
                    screenshot = screenshot.split(",", 1)[1]

                image_bytes = base64.b64decode(screenshot)
                image_buffer = BytesIO(image_bytes)

                img = Image(image_buffer)
                img._restrictSize(170 * mm, 100 * mm)

                story.append(img)

            except Exception:
                story.append(
                    Paragraph(
                        "Screenshot could not be added to this report.",
                        body_style
                    )
                )

        else:
            err_msg = auto_fix_data.get(err_key)
            story.append(
                Paragraph(
                    f"{heading}: {safe_text(err_msg) if err_msg else 'Not available.'}",
                    detail_style
                )
            )

    # --------------------------------------------------
    # 8. SCORING NOTE
    # --------------------------------------------------

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("8. Scoring Note", heading_style)
    )

    scoring_note = auto_fix_data.get(
        "scoring_note",
        "Scores are based on the project's accessibility scanning "
        "and scoring method. They are indicative results and do not "
        "represent official WCAG certification."
    )

    story.append(
        Paragraph(safe_text(scoring_note), detail_style)
    )

    # Generate PDF
    document.build(story)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes
