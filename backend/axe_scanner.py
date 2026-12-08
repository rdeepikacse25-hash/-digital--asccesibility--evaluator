



import base64

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError
)

from axe_playwright_python.sync_playwright import Axe


# ---------------------------------------------------------
# RULE-SPECIFIC ACCESSIBILITY RECOMMENDATIONS
# ---------------------------------------------------------

RECOMMENDATIONS = {
    "aria-dialog-name": {
        "problem": "The dialog does not have an accessible name.",
        "why_it_matters": (
            "Screen-reader users may not understand the purpose "
            "of the popup or dialog."
        ),
        "recommendation": (
            "Add an aria-label or aria-labelledby attribute to "
            "the dialog."
        ),
        "fix_example": (
            '<div role="dialog" '
            'aria-label="Newsletter subscription" '
            'aria-modal="false">\n'
            '    <!-- Dialog content -->\n'
            '</div>'
        ),
    },

    "color-contrast": {
        "problem": (
            "Text does not have sufficient contrast against "
            "its background."
        ),
        "why_it_matters": (
            "People with low vision or color-vision deficiencies "
            "may struggle to read the text."
        ),
        "recommendation": (
            "Change the text or background color to achieve "
            "at least a 4.5:1 contrast ratio for normal-sized "
            "text. Large text generally requires at least 3:1."
        ),
        "fix_example": (
            ".gform_button {\n"
            "    background-color: #c62828;\n"
            "    color: #ffffff;\n"
            "}"
        ),
    },

    "image-alt": {
        "problem": "An image is missing alternative text.",
        "why_it_matters": (
            "Screen-reader users may not understand the meaning "
            "of an informative image."
        ),
        "recommendation": (
            "Add meaningful alt text to informative images. "
            "Use an empty alt attribute for decorative images."
        ),
        "fix_example": (
            '<img src="image.jpg" '
            'alt="Description of the image">'
        ),
    },

    "button-name": {
        "problem": "A button does not have an accessible name.",
        "why_it_matters": (
            "Screen-reader users may not know the purpose of "
            "the button."
        ),
        "recommendation": (
            "Add descriptive visible text or an appropriate "
            "aria-label to the button."
        ),
        "fix_example": (
            '<button aria-label="Submit form">\n'
            '    Submit\n'
            '</button>'
        ),
    },

    "link-name": {
        "problem": "A link does not have an accessible name.",
        "why_it_matters": (
            "Users may not understand the destination or purpose "
            "of the link."
        ),
        "recommendation": (
            "Give the link meaningful visible text or an "
            "accessible name."
        ),
        "fix_example": '<a href="/about">About us</a>',
    },

    "html-has-lang": {
        "problem": "The HTML element does not specify the page language.",
        "why_it_matters": (
            "Screen readers may pronounce the page content "
            "incorrectly."
        ),
        "recommendation": (
            "Add the correct language attribute to the HTML element."
        ),
        "fix_example": '<html lang="en">',
    },

    "landmark-one-main": {
        "problem": "The page does not have a main landmark.",
        "why_it_matters": (
            "Screen-reader users may find it harder to locate "
            "the main page content."
        ),
        "recommendation": (
            "Wrap the primary page content inside a main element."
        ),
        "fix_example": (
            "<main>\n"
            "    <!-- Main page content -->\n"
            "</main>"
        ),
    },

    "heading-order": {
        "problem": "Heading levels may not follow a logical order.",
        "why_it_matters": (
            "Users navigating through headings may find the "
            "page structure confusing."
        ),
        "recommendation": (
            "Organize headings in a logical hierarchy. Avoid "
            "skipping heading levels without a good reason."
        ),
        "fix_example": (
            "<h1>Main heading</h1>\n"
            "<h2>Section heading</h2>\n"
            "<h3>Subsection heading</h3>"
        ),
    },

    "duplicate-id": {
        "problem": "Multiple elements use the same HTML ID.",
        "why_it_matters": (
            "Labels, scripts, and navigation may refer to the "
            "wrong element."
        ),
        "recommendation": (
            "Give every element a unique ID within the page."
        ),
        "fix_example": (
            '<input id="email" type="email">\n'
            '<input id="phone" type="tel">'
        ),
    },

    "label": {
        "problem": "A form field does not have a proper accessible label.",
        "why_it_matters": (
            "Users may not understand what information they "
            "need to enter."
        ),
        "recommendation": (
            "Add a visible label associated with the form field."
        ),
        "fix_example": (
            '<label for="email">Email address</label>\n'
            '<input id="email" type="email">'
        ),
    },

    "select-name": {
        "problem": "A select element does not have an accessible name.",
        "why_it_matters": (
            "Screen-reader users may not understand what option "
            "they are expected to select."
        ),
        "recommendation": (
            "Associate the select element with a visible label, "
            "or provide an appropriate aria-label."
        ),
        "fix_example": (
            '<label for="department">Choose department</label>\n'
            '<select id="department">\n'
            '    <option value="">Select a department</option>\n'
            '</select>'
        ),
    },

    "input-button-name": {
        "problem": "An input button does not have an accessible name.",
        "why_it_matters": (
            "Users of assistive technologies may not understand "
            "the purpose of the button."
        ),
        "recommendation": (
            "Provide a meaningful value or accessible label."
        ),
        "fix_example": (
            '<input type="button" value="Submit">'
        ),
    },
}


# ---------------------------------------------------------
# ADD RECOMMENDATIONS TO AXE RESULTS
# ---------------------------------------------------------

def add_recommendations(response):
    """
    Add explanations and suggested fixes to axe-core violations.
    """

    if not isinstance(response, dict):
        return response

    for violation in response.get("violations", []):

        rule_id = violation.get("id", "")

        details = RECOMMENDATIONS.get(rule_id)

        if details:
            violation.update(details)

        else:
            violation.update({
                "problem": violation.get(
                    "description",
                    "An accessibility issue was detected."
                ),
                "why_it_matters": (
                    "This issue may make the website harder to use "
                    "for people with disabilities."
                ),
                "recommendation": (
                    "Review the affected HTML element and follow "
                    "the axe-core guidance to correct the issue."
                ),
                "fix_example": None,
            })

    return response


# ---------------------------------------------------------
# DETECT SECURITY-BLOCKED PAGES
# ---------------------------------------------------------

def is_access_blocked(page):
    """
    Detect security-block pages instead of analysing them
    as the actual website.
    """

    blocked_phrases = [
        "web page blocked",
        "access denied",
        "you don't have permission",
        "you do not have permission",
        "request rejected",
        "forbidden",
        "access to this page has been denied",
        "please contact the administrator",
        "attack id:",
        "message id:",
    ]

    try:
        page_title = page.title().strip().lower()

        page_text = page.locator("body").inner_text(
            timeout=10000
        ).strip().lower()

        combined_text = page_title + "\n" + page_text

        return any(
            phrase in combined_text
            for phrase in blocked_phrases
        )

    except Exception:
        return False


# ---------------------------------------------------------
# COMMON AXE SCAN HELPER
# ---------------------------------------------------------

def execute_axe_scan(page):
    """
    Run axe-core and attach recommendations.
    """

    axe = Axe()
    result = axe.run(page)

    response = result.response

    if not isinstance(response, dict):
        raise ValueError("Axe-core returned an invalid response.")

    response = add_recommendations(response)

    return response


# ---------------------------------------------------------
# RUN ACCESSIBILITY SCAN ON LIVE WEBSITE
# ---------------------------------------------------------

def run_axe_scan(url):
    """
    Run automated accessibility testing using
    Playwright and axe-core.
    """

    browser = None

    try:
        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            page = browser.new_page()

            navigation_response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if (
                navigation_response
                and navigation_response.status >= 400
            ):
                return {
                    "scan_success": False,
                    "access_blocked": (
                        navigation_response.status in [401, 403, 429]
                    ),
                    "error": (
                        f"Website returned HTTP "
                        f"{navigation_response.status}."
                    ),
                    "violations": [],
                    "passes": [],
                    "incomplete": [],
                }

            try:
                page.wait_for_load_state(
                    "networkidle",
                    timeout=5000
                )
            except PlaywrightTimeoutError:
                pass

            if is_access_blocked(page):
                return {
                    "scan_success": False,
                    "access_blocked": True,
                    "error": (
                        "The website returned a security-block page "
                        "instead of its actual content. Accessibility "
                        "findings cannot be trusted."
                    ),
                    "violations": [],
                    "passes": [],
                    "incomplete": [],
                }

            response = execute_axe_scan(page)

            response["scan_success"] = True
            response["access_blocked"] = False

            return response

    except Exception as e:
        return {
            "scan_success": False,
            "access_blocked": False,
            "error": str(e),
            "violations": [],
            "passes": [],
            "incomplete": [],
        }

    finally:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass


# ---------------------------------------------------------
# RUN ACCESSIBILITY SCAN ON CORRECTED HTML
# ---------------------------------------------------------

def run_axe_scan_html(html):
    """
    Run axe-core accessibility testing on corrected HTML.
    """

    browser = None

    try:
        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            page = browser.new_page()

            page.set_content(
                html,
                wait_until="domcontentloaded",
                timeout=30000
            )

            response = execute_axe_scan(page)

            response["scan_success"] = True
            response["access_blocked"] = False

            return response

    except Exception as e:
        return {
            "scan_success": False,
            "access_blocked": False,
            "error": str(e),
            "violations": [],
            "passes": [],
            "incomplete": [],
        }

    finally:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass


# ---------------------------------------------------------
# CONVERT AXE TARGETS INTO PLAYWRIGHT SELECTORS
# ---------------------------------------------------------

def get_playwright_selectors(targets):
    """
    Convert axe-core target values into usable Playwright selectors.

    Axe can return:
        ["#email"]
    or:
        [["#shadow-host", "button"]]

    The second format represents a nested selector path.
    """

    selectors = []

    def process_target(target):

        if isinstance(target, str):

            if target.strip():
                selectors.append(target)

        elif isinstance(target, (list, tuple)):

            parts = [
                str(item).strip()
                for item in target
                if isinstance(item, str) and item.strip()
            ]

            if parts:
                selectors.append(" >> ".join(parts))

    if isinstance(targets, str):
        process_target(targets)

    elif isinstance(targets, (list, tuple)):

        for target in targets:
            process_target(target)

    return selectors


# ---------------------------------------------------------
# LIVE ISSUE PREVIEW AND ELEMENT HIGHLIGHTING
# ---------------------------------------------------------

def get_live_issue_preview(url, rule_id, node_index=0):
    """
    Open a live website in a headless browser, locate the
    selected axe-core issue, scroll to it, highlight it,
    and capture a screenshot.
    """

    browser = None

    try:

        if not url or not isinstance(url, str):
            return {
                "success": False,
                "error": "A valid website URL is required."
            }

        if not rule_id or not isinstance(rule_id, str):
            return {
                "success": False,
                "error": "A valid axe-core rule ID is required."
            }

        try:
            node_index = int(node_index)
        except (ValueError, TypeError):
            return {
                "success": False,
                "error": "The affected element index is invalid."
            }

        if node_index < 0:
            return {
                "success": False,
                "error": "The affected element index cannot be negative."
            }

        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            page = browser.new_page(
                viewport={
                    "width": 1440,
                    "height": 900
                }
            )

            navigation_response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if (
                navigation_response
                and navigation_response.status >= 400
            ):
                return {
                    "success": False,
                    "error": (
                        f"Website returned HTTP "
                        f"{navigation_response.status}. "
                        "The affected element cannot be located."
                    ),
                    "http_status": navigation_response.status
                }

            try:
                page.wait_for_load_state(
                    "networkidle",
                    timeout=5000
                )
            except PlaywrightTimeoutError:
                pass

            if is_access_blocked(page):
                return {
                    "success": False,
                    "error": (
                        "The website blocked automated access. "
                        "Live issue navigation is unavailable "
                        "for this website."
                    )
                }

            # Run a fresh axe scan.
            response = execute_axe_scan(page)

            violations = response.get("violations", [])

            # Find the selected axe rule.
            violation = next(
                (
                    item
                    for item in violations
                    if item.get("id") == rule_id
                ),
                None
            )

            if violation is None:
                return {
                    "success": False,
                    "error": (
                        f"The rule '{rule_id}' was not found "
                        "during the current preview scan. "
                        "The website may have changed since "
                        "the original scan."
                    ),
                    "rule_id": rule_id
                }

            nodes = violation.get("nodes", [])

            if not nodes:
                return {
                    "success": False,
                    "error": (
                        "Axe-core found this rule, but no affected "
                        "elements were returned."
                    )
                }

            if node_index >= len(nodes):
                return {
                    "success": False,
                    "error": (
                        "The selected affected element is no longer "
                        "available. Please scan the website again."
                    ),
                    "available_nodes": len(nodes)
                }

            node = nodes[node_index]

            targets = node.get("target", [])

            selectors = get_playwright_selectors(targets)

            if not selectors:
                return {
                    "success": False,
                    "error": (
                        "Axe-core did not provide a usable selector "
                        "for this affected element."
                    ),
                    "target": targets
                }

            element = None
            selected_selector = None

            # Find the first matching affected element.
            for selector in selectors:

                try:
                    candidate = page.locator(selector).first

                    if candidate.count() > 0:
                        element = candidate
                        selected_selector = selector
                        break

                except Exception:
                    continue

            if element is None:
                return {
                    "success": False,
                    "error": (
                        "The affected element could not be located. "
                        "The website may have changed or the element "
                        "may be inside an unsupported frame."
                    ),
                    "selectors": selectors
                }

            # Scroll to the element.
            element.scroll_into_view_if_needed(
                timeout=10000
            )

            # Highlight the element.
            element.evaluate("""
                element => {
                    element.style.setProperty(
                        'outline',
                        '4px solid #ff3030',
                        'important'
                    );

                    element.style.setProperty(
                        'outline-offset',
                        '4px',
                        'important'
                    );

                    element.style.setProperty(
                        'box-shadow',
                        '0 0 0 6px rgba(255, 48, 48, 0.20)',
                        'important'
                    );

                    element.style.setProperty(
                        'background-color',
                        'rgba(255, 48, 48, 0.08)',
                        'important'
                    );
                }
            """)

            page.wait_for_timeout(500)

            # Capture screenshot after highlighting.
            screenshot = page.screenshot(
                full_page=False,
                type="png"
            )

            screenshot_base64 = base64.b64encode(
                screenshot
            ).decode("utf-8")

            return {
                "success": True,
                "rule_id": rule_id,
                "selector": selected_selector,
                "html": node.get("html", ""),
                "failure_summary": node.get(
                    "failureSummary",
                    violation.get("description", "")
                ),
                "screenshot": screenshot_base64,
                "target": targets,
                "page_title": page.title(),
                "message": (
                    "The affected element was located and highlighted."
                )
            }

    except PlaywrightTimeoutError:
        return {
            "success": False,
            "error": (
                "The website took too long to respond. "
                "Please try again."
            )
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

    finally:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
