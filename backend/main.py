
try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass
from axe_scanner import get_live_issue_preview
from pydantic import BaseModel
from typing import Any, Dict, Optional, List
from io import BytesIO
from urllib.parse import urlparse
from html import escape as html_escape
from bs4 import BeautifulSoup

import base64
import re
import requests

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from playwright.sync_api import sync_playwright

from scanner import scan_website
from axe_scanner import run_axe_scan, run_axe_scan_html

from report_generator import (
    generate_accessibility_pdf,
    generate_auto_fix_pdf
)

from auto_fixer import auto_fix_html
from browser_assisted_scanner import analyze_html_file

from database import (
    initialize_database,
    save_scan,
    get_all_scans,
    get_scan_by_id,
    delete_scan,
    clear_all_scans,
)


app = FastAPI(
    title="Digital Accessibility Evaluator",
    description="WCAG-based website accessibility analysis",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "https://digital-asccesibility-evaluator-nnv2nps71-coderock1.vercel.app",
         "https://digital-asccesibility-evaluator-h3i6qnqgt-coderock1.vercel.app"
    ],
        allow_origin_regex=r"https://digital-asccesibility-evaluator-[a-z0-9-]+-coderock1\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class ScanRequest(BaseModel):
    url: str


class ImageAltTextInput(BaseModel):
    image_index: int
    src: str = ""
    alt_text: str = ""
    decorative: bool = False

class LiveIssuePreviewRequest(BaseModel):
    url: str
    rule_id: str
    node_index: int = 0

class HTMLAutoFixRequest(BaseModel):
    html_content: str
    filename: str = "uploaded.html"
    page_language: Optional[str] = None
    image_alt_texts: Optional[List[ImageAltTextInput]] = None


# --------------------------------------------------
# URL VALIDATION
# --------------------------------------------------

def validate_url(value: str) -> str:

    if not value or not value.strip():
        raise HTTPException(
            status_code=400,
            detail="Please enter a website URL."
        )

    url = value.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)

    if (
        parsed.scheme not in ("http", "https")
        or not parsed.netloc
        or not parsed.hostname
        or "." not in parsed.hostname
        or parsed.hostname.startswith(".")
        or parsed.hostname.endswith(".")
    ):
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid HTTP or HTTPS website URL."
        )

    return url


# --------------------------------------------------
# STARTUP
# --------------------------------------------------

@app.on_event("startup")
def startup_event():
    initialize_database()


# --------------------------------------------------
# COMMON HELPER FUNCTIONS
# --------------------------------------------------

def scan_succeeded(result: Any) -> bool:

    if not isinstance(result, dict):
        return False

    if result.get("scan_success") is False:
        return False

    if result.get("error"):
        return False

    return True


def get_issue_severity(issue: Dict[str, Any]) -> str:

    severity = str(
        issue.get("impact")
        or issue.get("severity")
        or "moderate"
    ).lower()

    allowed = [
        "critical",
        "serious",
        "moderate",
        "minor"
    ]

    if severity not in allowed:
        return "moderate"

    return severity


def normalize_issues(issues):

    normalized = []

    for issue in issues or []:

        if not isinstance(issue, dict):
            continue

        item = dict(issue)

        nodes = item.get("nodes", [])

        if isinstance(nodes, list) and nodes:
            item["affected_count"] = len(nodes)
        else:
            try:
                item["affected_count"] = max(
                    1,
                    int(
                        item.get(
                            "affected_count",
                            item.get("count", 1)
                        ) or 1
                    )
                )
            except (ValueError, TypeError):
                item["affected_count"] = 1

        item["severity"] = get_issue_severity(item)

        item["rule_id"] = (
            item.get("id")
            or item.get("rule_id")
            or item.get("type")
            or "unknown-rule"
        )

        # --------------------------------------------------
        # LIVE ISSUE NAVIGATION SUPPORT
        # --------------------------------------------------

        source = item.get("_scanner_source", "")

        # Only genuine axe-core violations with DOM nodes
        # can be located using the axe live preview endpoint.

        is_axe_issue = (
            source == "axe-core"
            and bool(item.get("id"))
            and isinstance(nodes, list)
            and len(nodes) > 0
        )

        item["live_preview_supported"] = is_axe_issue

        item["live_preview_rule_id"] = (
            str(item["id"])
            if is_axe_issue
            else None
        )

        normalized.append(item)

    return normalized



def normalize_html_issues(issues):

    normalized = []

    for issue in issues or []:

        if not isinstance(issue, dict):
            continue

        item = dict(issue)

        rule_id = (
            item.get("id")
            or item.get("rule")
            or item.get("rule_id")
            or "unknown-rule"
        )

        impact = (
            item.get("impact")
            or item.get("severity")
            or "moderate"
        )

        count = item.get(
            "count",
            item.get("affected_count", 1)
        )

        try:
            count = max(1, int(count))
        except (ValueError, TypeError):
            count = 1

        item["id"] = rule_id
        item["rule_id"] = rule_id
        item["impact"] = impact
        item["severity"] = get_issue_severity(item)
        item["count"] = count
        item["affected_count"] = count

        item["description"] = (
            item.get("description")
            or item.get("message")
            or item.get("help")
            or "Accessibility issue detected."
        )

        item["recommendation"] = (
            item.get("recommendation")
            or item.get("help")
            or "Review and correct this accessibility issue."
        )

        normalized.append(item)

    return normalized


def get_unique_rules(issues):
    # Map equivalent custom-scanner labels to axe-core / canonical rule IDs.
    rule_aliases = {
        "missing alternative text": "image-alt",
        "non-descriptive alt text": "non-descriptive-alt",
        "missing page title": "document-title",
        "missing language attribute": "html-has-lang",
        "button has no accessible name": "button-name",
        "form control missing accessible label": "label",
        "link has no accessible name": "link-name",
        "heading level skipped": "heading-order",
        "empty heading": "empty-heading",
        "iframe has no accessible name": "frame-title",
        "table has no header cells": "table-has-no-headers",
        "positive tabindex detected": "tabindex",
    }

    severity_rank = {
        "critical": 4,
        "serious": 3,
        "moderate": 2,
        "minor": 1
    }

    unique = {}

    for issue in issues or []:
        if not isinstance(issue, dict):
            continue

        item = dict(issue)

        original_id = str(
            item.get("id")
            or item.get("rule_id")
            or item.get("type")
            or "unknown-rule"
        )

        canonical_id = rule_aliases.get(
            original_id.strip().lower(),
            original_id.strip().lower()
        )

        item["rule_id"] = canonical_id
        if not item.get("id"):
            item["id"] = canonical_id

        item_count = 1
        nodes_val = item.get("nodes")
        if isinstance(nodes_val, list) and nodes_val:
            item_count = len(nodes_val)
        else:
            try:
                item_count = max(
                    1,
                    int(item.get("affected_count", item.get("count", 1)) or 1)
                )
            except (ValueError, TypeError):
                item_count = 1

        if canonical_id not in unique:
            existing_custom_elements = list(item.get("custom_elements") or [])
            existing_custom_recs = list(item.get("custom_recommendations") or [])

            if item.get("_scanner_source") == "custom":
                if item.get("element") and item["element"] not in existing_custom_elements:
                    existing_custom_elements.append(item["element"])

                if (
                    item.get("recommendation")
                    and item["recommendation"] not in existing_custom_recs
                ):
                    existing_custom_recs.append(item["recommendation"])

            item["custom_elements"] = existing_custom_elements
            item["custom_recommendations"] = existing_custom_recs
            item["affected_count"] = item_count
            item["_custom_count"] = (
                item_count if item.get("_scanner_source") == "custom" else 0
            )

            unique[canonical_id] = item
            continue

        existing = unique[canonical_id]

        # Preserve custom scanner details for the PDF report.
        if item.get("_scanner_source") == "custom":
            if item.get("element"):
                existing.setdefault("custom_elements", [])
                if item["element"] not in existing["custom_elements"]:
                    existing["custom_elements"].append(item["element"])

            if item.get("recommendation"):
                existing.setdefault("custom_recommendations", [])
                if item["recommendation"] not in existing["custom_recommendations"]:
                    existing["custom_recommendations"].append(
                        item["recommendation"]
                    )

            existing["_custom_count"] = existing.get("_custom_count", 0) + item_count

        # Preserve axe nodes from all matching findings.
        existing_nodes = existing.get("nodes", [])
        new_nodes = item.get("nodes", [])

        if isinstance(new_nodes, list):
            if not isinstance(existing_nodes, list):
                existing_nodes = []

            for node in new_nodes:
                if node not in existing_nodes:
                    existing_nodes.append(node)

            existing["nodes"] = existing_nodes

        # Keep the higher severity for scoring.
        current_severity = existing.get("severity", "moderate")
        new_severity = item.get("severity", "moderate")

        if severity_rank.get(new_severity, 2) > severity_rank.get(
            current_severity, 2
        ):
            existing["severity"] = new_severity
            existing["impact"] = item.get("impact", new_severity)

        # Prefer axe data as the main issue when it has node details.
        if (
            item.get("_scanner_source") == "axe-core"
            and item.get("nodes")
            and existing.get("_scanner_source") != "axe-core"
        ):
            merged_nodes = list(existing.get("nodes") or [])
            for node in item.get("nodes", []):
                if node not in merged_nodes:
                    merged_nodes.append(node)

            item["custom_elements"] = existing.get("custom_elements", [])
            item["custom_recommendations"] = existing.get(
                "custom_recommendations", []
            )
            item["_custom_count"] = existing.get("_custom_count", 0)
            item["nodes"] = merged_nodes
            item["affected_count"] = len(merged_nodes)
            if severity_rank.get(current_severity, 2) > severity_rank.get(
                new_severity, 2
            ):
                item["severity"] = current_severity
                item["impact"] = existing.get("impact", current_severity)
            unique[canonical_id] = item
        else:
            if isinstance(existing.get("nodes"), list) and existing["nodes"]:
                existing["affected_count"] = len(existing["nodes"])
            elif existing.get("_custom_count", 0) > 0:
                existing["affected_count"] = existing["_custom_count"]

    results = []
    for entry in unique.values():
        entry.pop("_custom_count", None)
        results.append(entry)

    return results



def get_severity_counts(issues):

    counts = {
        "critical": 0,
        "serious": 0,
        "moderate": 0,
        "minor": 0,
    }

    # Count each unique accessibility rule once.
    unique_issues = get_unique_rules(issues)

    for issue in unique_issues:

        severity = get_issue_severity(issue)

        if severity in counts:
            counts[severity] += 1

    return counts


def calculate_score(severity_counts):

    penalty = (
        severity_counts.get("critical", 0) * 10
        + severity_counts.get("serious", 0) * 5
        + severity_counts.get("moderate", 0) * 2
        + severity_counts.get("minor", 0) * 1
    )

    return max(0, min(100, 100 - penalty))


# --------------------------------------------------
# FIX: MISSING FUNCTION
# --------------------------------------------------

def get_affected_element_count(issues):

    total = 0

    for issue in issues:

        try:
            count = int(
                issue.get(
                    "affected_count",
                    issue.get("count", 1)
                ) or 1
            )

            total += max(1, count)

        except (ValueError, TypeError):
            total += 1

    return total


def get_score_status(score):

    if score is None:
        return "Not Available"

    if score >= 90:
        return "Good"

    elif score >= 75:
        return "Needs Improvement"

    elif score >= 50:
        return "Poor"

    return "Critical"


def get_axe_scan_summary(scan_result):

    if not scan_succeeded(scan_result):

        return {
            "scan_success": False,
            "issues": [],
            "unique_issues": [],
            "severity_counts": {
                "critical": 0,
                "serious": 0,
                "moderate": 0,
                "minor": 0,
            },
            "score": None,
            "score_status": "Not Available",
            "affected_elements": 0,
        }

    violations = scan_result.get("violations", [])

    normalized = normalize_issues(violations)

    unique_issues = get_unique_rules(normalized)

    severity_counts = get_severity_counts(unique_issues)

    score = calculate_score(severity_counts)

    return {
        "scan_success": True,
        "issues": normalized,
        "unique_issues": unique_issues,
        "severity_counts": severity_counts,
        "score": score,
        "score_status": get_score_status(score),
        "affected_elements": get_affected_element_count(
            normalized
        ),
    }


def get_html_analysis_summary(result):

    if not isinstance(result, dict):
        result = {
            "issues": [],
        }

    issues = normalize_html_issues(
        result.get("issues", [])
    )

    unique_issues = get_unique_rules(issues)

    severity_counts = get_severity_counts(unique_issues)

    # Always use the common project scoring formula.
    score = calculate_score(severity_counts)

    return {
        "issues": issues,
        "unique_issues": unique_issues,
        "severity_counts": severity_counts,
        "score": score,
        "score_status": get_score_status(score),
        "affected_elements": get_affected_element_count(issues),
    }


# --------------------------------------------------
# SECURITY BLOCK DETECTION
# --------------------------------------------------

def is_security_block_page(response_or_html):

    status_code = None

    if isinstance(response_or_html, str):
        content = response_or_html[:30000].lower()

    else:
        status_code = getattr(
            response_or_html,
            "status_code",
            None
        )

        content = str(
            getattr(response_or_html, "text", "")
        )[:30000].lower()

    if status_code in (401, 403, 429):
        return True

    block_messages = [
        "access denied",
        "request rejected",
        "request blocked",
        "web page blocked",
        "permission denied",
        "verify you are human",
        "automated requests are not allowed",
        "your request has been blocked",
        "security verification required",
        "incident id:",
        "attack id:",
    ]

    return any(
        message in content
        for message in block_messages
    )


def get_blocked_message():

    return (
        "This website blocked automated access or returned a "
        "security verification page. Automatic correction is "
        "unavailable for this website. Try Browser-Assisted Scan "
        "if the page can be accessed normally in a browser."
    )


def is_browser_blocked(page):

    try:

        page_title = page.title().lower()

        page_text = page.locator("body").inner_text(
            timeout=5000
        ).lower()

        blocked_markers = [
            "access denied",
            "request rejected",
            "request blocked",
            "security check",
            "security verification",
            "web page blocked",
            "permission denied",
            "forbidden",
            "verify you are human",
            "checking your browser",
            "automated requests",
            "unusual traffic",
        ]

        return any(
            marker in page_title or marker in page_text
            for marker in blocked_markers
        )

    except Exception:
        return False


# --------------------------------------------------
# SCREENSHOT HELPERS
# --------------------------------------------------

def capture_live_before_after_screenshots(
    url: str,
    corrected_html: str
):

    result = {
        "before_screenshot": "",
        "after_screenshot": "",
        "before_screenshot_error": "",
        "after_screenshot_error": "",
    }

    browser = None

    try:

        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(
                headless=True
            )

            context = browser.new_context(
                viewport={
                    "width": 1440,
                    "height": 1000,
                },
                ignore_https_errors=True,
                device_scale_factor=1,
            )

            # BEFORE: ORIGINAL LIVE WEBSITE

            before_page = context.new_page()

            try:

                browser_response = before_page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=45000,
                )

                before_page.wait_for_timeout(1500)

                if (
                    browser_response
                    and browser_response.status >= 400
                ):

                    result["before_screenshot_error"] = (
                        f"Original website returned HTTP "
                        f"{browser_response.status}."
                    )

                elif is_browser_blocked(before_page):

                    result["before_screenshot_error"] = (
                        "The original website displayed a "
                        "security or verification page. "
                        "A reliable original screenshot is unavailable."
                    )

                else:

                    before_image = before_page.screenshot(
                        full_page=True,
                        type="png",
                    )

                    result["before_screenshot"] = (
                        base64.b64encode(
                            before_image
                        ).decode("utf-8")
                    )

            except Exception as error:

                result["before_screenshot_error"] = (
                    f"Could not capture original website: {str(error)}"
                )

            # AFTER: CORRECTED HTML SNAPSHOT

            after_page = context.new_page()

            try:

                if not corrected_html or not corrected_html.strip():

                    raise ValueError(
                        "Corrected HTML is empty."
                    )

                parsed_url = urlparse(url)

                if parsed_url.scheme not in ("http", "https"):

                    raise ValueError(
                        "Invalid website URL."
                    )

                safe_base_url = html_escape(
                    url,
                    quote=True
                )

                base_tag = (
                    f'<base href="{safe_base_url}">'
                )

                corrected_html = re.sub(
                    r"<base\b[^>]*>",
                    "",
                    corrected_html,
                    flags=re.IGNORECASE,
                )

                if re.search(
                    r"<head[^>]*>",
                    corrected_html,
                    flags=re.IGNORECASE,
                ):

                    corrected_html = re.sub(
                        r"(<head[^>]*>)",
                        lambda match: (
                            match.group(1) + base_tag
                        ),
                        corrected_html,
                        count=1,
                        flags=re.IGNORECASE,
                    )

                elif re.search(
                    r"<html[^>]*>",
                    corrected_html,
                    flags=re.IGNORECASE,
                ):

                    corrected_html = re.sub(
                        r"(<html[^>]*>)",
                        lambda match: (
                            match.group(1)
                            + "<head>"
                            + base_tag
                            + "</head>"
                        ),
                        corrected_html,
                        count=1,
                        flags=re.IGNORECASE,
                    )

                else:

                    corrected_html = (
                        "<!DOCTYPE html>"
                        "<html>"
                        "<head>"
                        + base_tag
                        + "</head>"
                        "<body>"
                        + corrected_html
                        + "</body>"
                        "</html>"
                    )

                after_page.set_content(
                    corrected_html,
                    wait_until="domcontentloaded",
                    timeout=45000,
                )

                after_page.wait_for_timeout(1500)

                after_image = after_page.screenshot(
                    full_page=True,
                    type="png",
                )

                result["after_screenshot"] = (
                    base64.b64encode(
                        after_image
                    ).decode("utf-8")
                )

            except Exception as error:

                result["after_screenshot_error"] = (
                    f"Could not capture corrected HTML preview: "
                    f"{str(error)}"
                )

            context.close()

    except Exception as error:

        result["before_screenshot_error"] = (
            result["before_screenshot_error"]
            or f"Browser screenshot process failed: {str(error)}"
        )

        result["after_screenshot_error"] = (
            result["after_screenshot_error"]
            or f"Browser screenshot process failed: {str(error)}"
        )

    finally:

        if browser:

            try:
                browser.close()
            except Exception:
                pass

    return result



def capture_html_before_after_screenshots(
    original_html: str,
    corrected_html: str
):
    result = {
        "before_screenshot": "",
        "after_screenshot": "",
        "before_screenshot_error": "",
        "after_screenshot_error": "",
    }

    browser = None

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)

            context = browser.new_context(
                viewport={
                    "width": 1440,
                    "height": 1000,
                },
                device_scale_factor=1,
                color_scheme="light",
                ignore_https_errors=True,
            )

            def capture_snapshot(html, label):
                page = context.new_page()

                try:
                    page.set_content(
                        html,
                        wait_until="domcontentloaded",
                        timeout=45000,
                    )

                    # Use screen CSS and wait for visual resources.
                    page.emulate_media(media="screen")

                    page.evaluate("""
                        async () => {
                            if (document.fonts) {
                                await document.fonts.ready;
                            }

                            const images = Array.from(
                                document.images
                            );

                            await Promise.all(
                                images.map(img => {
                                    if (img.complete) {
                                        return Promise.resolve();
                                    }

                                    return new Promise(resolve => {
                                        img.addEventListener(
                                            "load", resolve,
                                            { once: true }
                                        );
                                        img.addEventListener(
                                            "error", resolve,
                                            { once: true }
                                        );

                                        setTimeout(resolve, 8000);
                                    });
                                })
                            );
                        }
                    """)

                    page.wait_for_timeout(1000)

                    # Capture a consistent browser viewport.
                    # This avoids extremely elongated screenshots.
                    screenshot = page.screenshot(
                        full_page=False,
                        type="png",
                        animations="disabled",
                    )

                    return base64.b64encode(
                        screenshot
                    ).decode("utf-8")

                finally:
                    page.close()

            # BEFORE: Original uploaded HTML
            try:
                if not original_html or not original_html.strip():
                    raise ValueError("Original HTML is empty.")

                result["before_screenshot"] = capture_snapshot(
                    original_html,
                    "Original HTML"
                )

            except Exception as error:
                result["before_screenshot_error"] = (
                    f"Could not capture original HTML: {str(error)}"
                )

            # AFTER: Corrected HTML
            try:
                if not corrected_html or not corrected_html.strip():
                    raise ValueError("Corrected HTML is empty.")

                result["after_screenshot"] = capture_snapshot(
                    corrected_html,
                    "Corrected HTML"
                )

            except Exception as error:
                result["after_screenshot_error"] = (
                    f"Could not capture corrected HTML: {str(error)}"
                )

            context.close()

    except Exception as error:
        result["before_screenshot_error"] = (
            result["before_screenshot_error"]
            or f"Browser screenshot process failed: {str(error)}"
        )

        result["after_screenshot_error"] = (
            result["after_screenshot_error"]
            or f"Browser screenshot process failed: {str(error)}"
        )

    finally:
        if browser:
            try:
                browser.close()
            except Exception:
                pass

    return result



# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Digital Accessibility Evaluator API is running."
    }


# --------------------------------------------------
# NORMAL WEBSITE SCANNING
# --------------------------------------------------

@app.post("/scan")
def scan_url(request: ScanRequest):

    url = validate_url(request.url)

    # 1. RUN AXE-CORE SCANNER

    try:
        axe_result = run_axe_scan(url)

        if not isinstance(axe_result, dict):
            axe_result = {
                "scan_success": False,
                "access_blocked": False,
                "error": "Invalid response from axe-core scanner.",
                "violations": [],
                "passes": [],
                "incomplete": [],
            }

    except Exception as error:
        axe_result = {
            "scan_success": False,
            "access_blocked": False,
            "error": str(error),
            "violations": [],
            "passes": [],
            "incomplete": [],
        }

    # 2. CHECK AXE-CORE ACCESS BLOCK

    if axe_result.get("access_blocked") is True:
        raise HTTPException(
            status_code=422,
            detail=(
                "Scan incomplete: The website returned a "
                "security-block page instead of its actual content. "
                "No reliable accessibility score is available."
            ),
        )

    # 3. RUN CUSTOM SCANNER

    try:
        custom_result = scan_website(url)

        if not isinstance(custom_result, dict):
            custom_result = {
                "scan_success": False,
                "access_blocked": False,
                "error": "Invalid response from custom scanner.",
                "issues": [],
                "structural_warnings": [],
            }

    except Exception as error:
        custom_result = {
            "scan_success": False,
            "access_blocked": False,
            "error": str(error),
            "issues": [],
            "structural_warnings": [],
        }

    # 4. CHECK CUSTOM SCANNER ACCESS BLOCK

    if custom_result.get("access_blocked") is True:
        raise HTTPException(
            status_code=422,
            detail=(
                "Scan incomplete: The website blocked automated "
                "access. No reliable accessibility score is available."
            ),
        )

    # 5. CHECK SCANNER SUCCESS

    axe_success = scan_succeeded(axe_result)
    custom_success = scan_succeeded(custom_result)

    if not axe_success and not custom_success:
        raise HTTPException(
            status_code=502,
            detail=(
                "The website could not be scanned successfully. "
                "Please check the URL and try again."
            ),
        )

    # 6. COLLECT FINDINGS FROM SUCCESSFUL SCANNERS

    raw_issues = []

    if axe_success:
        axe_issues = axe_result.get("violations", [])

        if isinstance(axe_issues, list):
            for issue in axe_issues:
                if isinstance(issue, dict):
                    issue_copy = dict(issue)
                    issue_copy["_scanner_source"] = "axe-core"
                    raw_issues.append(issue_copy)

    if custom_success:
        custom_issues = custom_result.get("issues", [])

        if isinstance(custom_issues, list):
            for issue in custom_issues:
                if isinstance(issue, dict):
                    issue_copy = dict(issue)
                    issue_copy["_scanner_source"] = "custom"
                    raw_issues.append(issue_copy)

    # 7. NORMALIZE FINDINGS

    normalized_issues = normalize_issues(raw_issues)

    # 8. REMOVE DUPLICATE RULES

    unique_issues = get_unique_rules(normalized_issues)

    # 9. CALCULATE SEVERITY COUNTS

    severity_counts = get_severity_counts(unique_issues)

    # 10. CALCULATE ACCESSIBILITY SCORE

    score = calculate_score(severity_counts)

    status = get_score_status(score)

    # 11. COLLECT STRUCTURAL WARNINGS

    structural_warnings = []

    if custom_success:
        warnings = custom_result.get(
            "structural_warnings", []
        )

        if isinstance(warnings, list):
            structural_warnings = warnings

    # 12. BUILD FINAL RESULT

    result = {
        "url": url,

        "total_issues": len(unique_issues),
        "total_rules": len(unique_issues),

        "affected_elements": get_affected_element_count(
            unique_issues
        ),

        "accessibility_score": score,
        "score_status": status,

        "scoring_source": (
            "axe-core + custom"
            if axe_success and custom_success
            else "axe-core"
            if axe_success
            else "custom"
        ),

        "scanner_status": {
            "axe_core": "success" if axe_success else "failed",
            "custom": "success" if custom_success else "failed",
        },

        "severity_counts": severity_counts,

        "issues": unique_issues,

        "structural_warnings": structural_warnings,
        "structural_warning_count": len(structural_warnings),

        "custom_scan": custom_result,
        "axe_scan": axe_result,
    }

    # 13. SAVE SCAN TO DATABASE

    save_scan(result)

    return result


@app.post("/live-issue-preview")
def live_issue_preview(request: LiveIssuePreviewRequest):

    # Validate website URL
    valid_url = validate_url(request.url)

    # Validate rule ID
    if not request.rule_id or not request.rule_id.strip():

        raise HTTPException(
            status_code=400,
            detail="A valid axe-core rule ID is required."
        )

    # Validate node index
    if request.node_index < 0:

        raise HTTPException(
            status_code=400,
            detail="Node index cannot be negative."
        )

    try:

        result = get_live_issue_preview(
            valid_url,
            request.rule_id.strip(),
            request.node_index
        )

        if not isinstance(result, dict):

            raise HTTPException(
                status_code=500,
                detail="Invalid response from live issue preview."
            )

        if not result.get("success"):

            raise HTTPException(
                status_code=404,
                detail=result.get(
                    "error",
                    "Could not locate this accessibility issue."
                )
            )

        return result

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Live issue navigation failed: {str(error)}"
        )



# --------------------------------------------------
# SCAN HISTORY
# --------------------------------------------------

@app.get("/history")
def history():

    return get_all_scans()


@app.get("/history/{scan_id}")
def get_one_scan(scan_id: int):

    scan = get_scan_by_id(scan_id)

    if scan is None:

        raise HTTPException(
            status_code=404,
            detail="Scan not found."
        )

    return scan


@app.delete("/history/{scan_id}")
def remove_history_item(scan_id: int):

    deleted = delete_scan(scan_id)

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Scan not found."
        )

    return {
        "message": "Scan deleted successfully."
    }


@app.delete("/history")
def remove_all_history():

    clear_all_scans()

    return {
        "message": "All scan history deleted successfully."
    }


# --------------------------------------------------
# HTML UPLOAD SCANNING
# --------------------------------------------------

@app.post("/scan-html")
async def scan_html(file: UploadFile = File(...)):

    allowed_extensions = (".html", ".htm")

    if (
        not file.filename
        or not file.filename.lower().endswith(allowed_extensions)
    ):

        raise HTTPException(
            status_code=400,
            detail="Please upload an HTML file (.html or .htm)."
        )

    content = await file.read()

    if len(content) > 5 * 1024 * 1024:

        raise HTTPException(
            status_code=413,
            detail="File size must be less than 5 MB."
        )

    if not content:

        raise HTTPException(
            status_code=400,
            detail="The uploaded HTML file is empty."
        )

    try:

        html_content = content.decode("utf-8-sig")

    except UnicodeDecodeError:

        raise HTTPException(
            status_code=400,
            detail="Unable to read this file as UTF-8 HTML."
        )

    try:

        html_result = analyze_html_file(
            html_content,
            file.filename
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"HTML analysis failed: {str(error)}"
        )

    summary = get_html_analysis_summary(html_result)

    result = {
        "url": f"HTML Upload: {file.filename}",
        "filename": file.filename,
        "scan_type": "HTML Snapshot Analysis",
        "scoring_source": "HTML Snapshot Scanner",

        "total_issues": len(summary["unique_issues"]),
        "total_rules": len(summary["unique_issues"]),

        "affected_elements": summary["affected_elements"],

        "accessibility_score": summary["score"],
        "score_status": summary["score_status"],

        "severity_counts": summary["severity_counts"],
        "issues": summary["unique_issues"],

        "structural_warnings": [],
        "structural_warning_count": 0,

        "axe_scan": {
            "scan_success": False,
            "message": (
                "HTML snapshot analysis does not run axe-core."
            )
        },

        "custom_scan": html_result
    }

    save_scan(result)

    return result


# --------------------------------------------------
# HTML SNAPSHOT AUTOMATIC IMPROVEMENT
# --------------------------------------------------


# --------------------------------------------------
# HTML SNAPSHOT AUTOMATIC IMPROVEMENT
# --------------------------------------------------

@app.post("/auto-fix-html")
def auto_fix_uploaded_html(request: HTMLAutoFixRequest):

    try:
        original_html = request.html_content

        # 1. VALIDATE HTML

        if not original_html or not original_html.strip():
            raise HTTPException(
                status_code=400,
                detail="Please provide valid HTML content."
            )

        if len(original_html.encode("utf-8")) > 5 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="HTML content must be less than 5 MB."
            )

        # 2. ANALYZE ORIGINAL HTML

        original_result = analyze_html_file(
            original_html,
            request.filename
        )

        original_summary = get_html_analysis_summary(
            original_result
        )

        # 3. PREPARE USER-PROVIDED IMAGE ALT TEXTS

        image_alt_texts = [
            (
                item.model_dump()
                if hasattr(item, "model_dump")
                else item.dict()
            )
            for item in (request.image_alt_texts or [])
        ]

        # 4. AUTOMATICALLY FIX HTML

        fix_result = auto_fix_html(
            original_html,
            request.page_language,
            image_alt_texts
        )

        if not isinstance(fix_result, dict):
            raise HTTPException(
                status_code=500,
                detail="The HTML correction process returned an invalid result."
            )

        corrected_html = fix_result.get("corrected_html")

        if not corrected_html or not corrected_html.strip():
            raise HTTPException(
                status_code=500,
                detail="The HTML correction process returned empty content."
            )

        # 5. DEBUG INFORMATION

        print("\n========== HTML AUTO FIX DEBUG ==========")
        print("Original HTML length:", len(original_html))
        print("Corrected HTML length:", len(corrected_html))
        print("HTML CHANGED:", fix_result.get("html_changed"))
        print("TOTAL FIXED:", fix_result.get("total_fixed"))
        print("TOTAL MANUAL:", fix_result.get("total_manual"))
        print("FIXED ISSUES:", fix_result.get("fixed_issues", []))
        print("MANUAL ISSUES:", fix_result.get("manual_issues", []))
        print("=========================================\n")

        # 6. ANALYZE CORRECTED HTML

        corrected_result = analyze_html_file(
            corrected_html,
            request.filename
        )

        corrected_summary = get_html_analysis_summary(
            corrected_result
        )

        # 7. CAPTURE BEFORE AND AFTER SCREENSHOTS

        screenshots = capture_html_before_after_screenshots(
            original_html,
            corrected_html
        )

        # 8. RETURN COMPLETE RESULTS

        return {
            "success": True,
            "url": f"HTML Upload: {request.filename}",
            "filename": request.filename,

            "original_scan_success": True,
            "corrected_scan_success": True,

            "original_html": original_html,
            "corrected_html": corrected_html,

            "original_score": original_summary["score"],
            "corrected_score": corrected_summary["score"],

            "original_score_status": (
                original_summary["score_status"]
            ),

            "corrected_score_status": (
                corrected_summary["score_status"]
            ),

            "original_issues": (
                original_summary["unique_issues"]
            ),

            "corrected_issues": (
                corrected_summary["unique_issues"]
            ),

            "original_total_issues": len(
                original_summary["unique_issues"]
            ),

            "corrected_total_issues": len(
                corrected_summary["unique_issues"]
            ),

            "original_affected_elements": (
                original_summary["affected_elements"]
            ),

            "corrected_affected_elements": (
                corrected_summary["affected_elements"]
            ),

            "original_severity_counts": (
                original_summary["severity_counts"]
            ),

            "corrected_severity_counts": (
                corrected_summary["severity_counts"]
            ),

            "before_screenshot": (
                screenshots["before_screenshot"]
            ),

            "after_screenshot": (
                screenshots["after_screenshot"]
            ),

            "before_screenshot_error": (
                screenshots["before_screenshot_error"]
            ),

            "after_screenshot_error": (
                screenshots["after_screenshot_error"]
            ),

            "fixed_issues": fix_result.get(
                "fixed_issues", []
            ),

            "manual_issues": fix_result.get(
                "manual_issues", []
            ),

            "total_fixed": fix_result.get(
                "total_fixed",
                len(fix_result.get("fixed_issues", []))
            ),

            "total_manual": fix_result.get(
                "total_manual",
                len(fix_result.get("manual_issues", []))
            ),

            "html_changed": fix_result.get(
                "html_changed", False
            ),

            "limitations": corrected_result.get(
                "limitations", []
            ),

            "scoring_note": (
                "Original and corrected scores are calculated using "
                "the same HTML snapshot analyzer and project-specific "
                "severity penalties. They are indicative scores, not "
                "official WCAG ratings."
            ),
        }

    except HTTPException:
        raise

    except Exception as error:
        print("HTML AUTO FIX ERROR:", str(error))

        raise HTTPException(
            status_code=500,
            detail=f"HTML improvement failed: {str(error)}"
        )

# --------------------------------------------------
# AUTOMATIC ACCESSIBILITY FIXING - LIVE WEBSITE
# --------------------------------------------------

@app.post("/auto-fix")
def auto_fix_website(request: ScanRequest):

    # 1. VALIDATE URL

    url = validate_url(request.url)

    # 2. RETRIEVE WEBSITE HTML

    try:
        http_response = requests.get(
            url,
            timeout=30,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": (
                    "text/html,application/xhtml+xml,"
                    "application/xml;q=0.9,*/*;q=0.8"
                ),
            },
            allow_redirects=True
        )

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="The website took too long to respond. Please try again."
        )

    except requests.exceptions.RequestException as error:
        raise HTTPException(
            status_code=422,
            detail=f"Could not retrieve website: {str(error)}"
        )

    # 3. CHECK HTTP STATUS

    if http_response.status_code in (401, 403):
        raise HTTPException(
            status_code=422,
            detail=(
                "Website access blocked. The website refused automated "
                "access. Automatic correction cannot retrieve its HTML. "
                "Try uploading a saved HTML file or use Browser-Assisted "
                "Scan if the page is accessible in your browser."
            )
        )

    if http_response.status_code == 429:
        raise HTTPException(
            status_code=422,
            detail=(
                "The website is temporarily limiting automated requests. "
                "Please try again later."
            )
        )

    # 4. GET FINAL URL AND HTML

    final_url = http_response.url
    html = http_response.text

    # 5. DEBUG INFORMATION

    soup = BeautifulSoup(html, "html.parser")

    print("\n========== AUTO FIX DEBUG ==========")
    print("Requested URL:", url)
    print("Final URL:", final_url)
    print("HTTP Status:", http_response.status_code)
    print(
        "Content Type:",
        http_response.headers.get("content-type", "")
    )
    print("Page Title:", soup.title)
    print("HTML Preview:", html[:1000])

    security_blocked = is_security_block_page(http_response)

    print("Security Detection:", security_blocked)
    print("====================================\n")

    # 6. CHECK SECURITY BLOCK EVEN IF HTTP STATUS IS 200

    if security_blocked:
        raise HTTPException(
            status_code=422,
            detail=get_blocked_message()
        )

    # 7. VALIDATE CONTENT TYPE

    content_type = http_response.headers.get(
        "content-type", ""
    ).lower()

    if not any(
        content_type.startswith(value)
        for value in (
            "text/html",
            "application/xhtml+xml"
        )
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "The URL did not return an HTML webpage. "
                f"Received content type: "
                f"{content_type or 'unknown'}"
            )
        )

    # 8. VALIDATE HTML

    if not html.strip():
        raise HTTPException(
            status_code=422,
            detail="The website returned an empty HTML page."
        )

    if len(html.encode("utf-8")) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="The website HTML is too large to process."
        )

    # 9. AUTOMATIC CORRECTION

    try:
        fix_result = auto_fix_html(html)
        print("\n========== FIX RESULT ==========")
        print("HTML CHANGED:", fix_result.get("html_changed"))
        print("TOTAL FIXED:", fix_result.get("total_fixed"))
        print("TOTAL MANUAL:", fix_result.get("total_manual"))
        print("================================\n")

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"HTML correction failed: {str(error)}"
        )

    if not isinstance(fix_result, dict):
        raise HTTPException(
            status_code=500,
            detail="The correction process returned an invalid result."
        )

    corrected_html = fix_result.get("corrected_html")

    if not corrected_html or not corrected_html.strip():
        raise HTTPException(
            status_code=500,
            detail="The correction process returned empty HTML."
        )

    # 10. SCAN ORIGINAL HTML

    try:
        original_scan = run_axe_scan_html(html)

    except Exception as error:
        original_scan = {
            "scan_success": False,
            "violations": [],
            "error": str(error),
        }

    original_summary = get_axe_scan_summary(original_scan)

    # 11. SCAN CORRECTED HTML

    try:
        corrected_scan = run_axe_scan_html(corrected_html)

    except Exception as error:
        corrected_scan = {
            "scan_success": False,
            "violations": [],
            "error": str(error),
        }

    corrected_summary = get_axe_scan_summary(corrected_scan)

    # 12. CAPTURE SCREENSHOTS

    screenshots = capture_live_before_after_screenshots(
        final_url,
        corrected_html
    )

    # 13. RETURN RESULTS

    return {
        "url": final_url,
        "success": True,

        "original_html": html,
        "corrected_html": corrected_html,

        "original_scan": original_scan,
        "corrected_scan": corrected_scan,

        "original_score": original_summary["score"],
        "corrected_score": corrected_summary["score"],

        "original_score_status": original_summary["score_status"],
        "corrected_score_status": corrected_summary["score_status"],

        "original_issues": original_summary["unique_issues"],
        "corrected_issues": corrected_summary["unique_issues"],

        "original_total_issues": len(
            original_summary["unique_issues"]
        ),

        "corrected_total_issues": len(
            corrected_summary["unique_issues"]
        ),

        "original_affected_elements": (
            original_summary["affected_elements"]
        ),

        "corrected_affected_elements": (
            corrected_summary["affected_elements"]
        ),

        "original_severity_counts": (
            original_summary["severity_counts"]
        ),

        "corrected_severity_counts": (
            corrected_summary["severity_counts"]
        ),

        "original_scan_success": original_summary["scan_success"],
        "corrected_scan_success": corrected_summary["scan_success"],

        "original_scan_error": original_scan.get("error"),
        "corrected_scan_error": corrected_scan.get("error"),

        "before_screenshot": screenshots["before_screenshot"],
        "after_screenshot": screenshots["after_screenshot"],

        "before_screenshot_error": (
            screenshots["before_screenshot_error"]
        ),

        "after_screenshot_error": (
            screenshots["after_screenshot_error"]
        ),

        "fixed_issues": fix_result.get("fixed_issues", []),
        "manual_issues": fix_result.get("manual_issues", []),

        "total_fixed": fix_result.get(
            "total_fixed",
            len(fix_result.get("fixed_issues", []))
        ),

        "total_manual": fix_result.get(
            "total_manual",
            len(fix_result.get("manual_issues", []))
        ),

        "scoring_note": (
            "Original and corrected scores are calculated using "
            "the same axe HTML scanner and project-specific severity "
            "penalties. They are indicative scores, not official "
            "WCAG ratings."
        )
    }


# --------------------------------------------------
# DOWNLOAD ACCESSIBILITY PDF REPORT
# --------------------------------------------------

@app.post("/download-report")
def download_accessibility_report(data: Dict[str, Any]):

    try:

        pdf_bytes = generate_accessibility_pdf(data)

        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    "attachment; filename=accessibility_report.pdf"
            }
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Could not generate PDF report: {str(error)}"
        )


# --------------------------------------------------
# AUTOMATIC FIX PDF REPORT
# --------------------------------------------------

@app.post("/auto-fix-report")
def download_auto_fix_report(data: Dict[str, Any]):

    try:

        pdf_bytes = generate_auto_fix_pdf(data)

        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    "attachment; filename=accessibility_auto_fix_report.pdf"
            }
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Could not generate auto-fix PDF: {str(error)}"
        )
