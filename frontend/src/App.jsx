
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import ModernDashboard from "./ModernDashboard";
import BrowserAssistedScan from "./BrowserAssistedScan";
import LiveIssuePreview from "./LiveIssuePreview";
const API_URL = "https://digital-accessibility-backend.onrender.com";
console.log("Backend API URL:", API_URL);

const SEVERITIES = ["critical", "serious", "moderate", "minor"];

const NAVIGATION = [
  { id: "dashboard", label: "Dashboard", icon: "▦" },
  { id: "compare", label: "Compare Scans", icon: "⚖" },
  { id: "history", label: "Scan History", icon: "◷" },
  { id: "issues", label: "Issues & Recommendations", icon: "⚠" },
  { id: "browserScan", label: "HTML Scanner", icon: "▤" },
];

const GUIDANCE = {
  "aria-dialog-name": {
    problem: "A dialog does not have an accessible name.",
    why_it_matters: "Screen-reader users may not know the purpose of the dialog.",
    recommendation: "Give the dialog a descriptive accessible name using aria-label or aria-labelledby.",
    fix_example: '<div role="dialog" aria-label="Registration form">',
  },
  "color-contrast": {
    problem: "Text does not have sufficient contrast against its background.",
    why_it_matters: "People with low vision or color-vision deficiencies may have difficulty reading the content.",
    recommendation: "Adjust foreground and background colors to meet the applicable WCAG contrast ratio.",
    fix_example: "Use a sufficiently dark text color on a light background, and verify the contrast ratio.",
  },
  "html-has-lang": {
    problem: "The HTML element does not specify the page language.",
    why_it_matters: "Screen readers may pronounce the page content incorrectly.",
    recommendation: "Add the correct language code to the HTML element.",
    fix_example: '<html lang="en">',
  },
  "image-alt": {
    problem: "An image is missing alternative text.",
    why_it_matters: "Screen-reader users may not understand the information conveyed by the image.",
    recommendation: "Add meaningful alt text. Use an empty alt attribute for decorative images.",
    fix_example: '<img src="campus.jpg" alt="College campus building">',
  },
  label: {
    problem: "A form control does not have an accessible label.",
    why_it_matters: "Users may not understand what information they need to enter.",
    recommendation: "Associate a visible label with the form control using matching for and id attributes.",
    fix_example: '<label for="email">Email address</label>\n<input id="email" type="email">',
  },
  "landmark-one-main": {
    problem: "The page does not contain a main landmark.",
    why_it_matters: "Screen-reader users may have difficulty locating the primary content.",
    recommendation: "Place the primary page content inside a semantic main element.",
    fix_example: "<main>\n  <h1>Welcome</h1>\n  <p>Main page content</p>\n</main>",
  },
  "meta-viewport": {
    problem: "The viewport configuration may prevent users from zooming.",
    why_it_matters: "Users with low vision may need to enlarge page content.",
    recommendation: "Allow users to zoom and avoid restrictive maximum-scale settings.",
    fix_example: '<meta name="viewport" content="width=device-width, initial-scale=1">',
  },
  "page-has-heading-one": {
    problem: "The page does not contain a level-one heading.",
    why_it_matters: "A main heading helps users understand the purpose of the page.",
    recommendation: "Add a meaningful h1 heading describing the page content.",
    fix_example: "<h1>Welcome to the Student Portal</h1>",
  },
  region: {
    problem: "Some page content is not contained in a landmark region.",
    why_it_matters: "Landmarks help assistive-technology users navigate page sections.",
    recommendation: "Use appropriate semantic elements such as main, nav, header, and footer.",
    fix_example: "<main>\n  <!-- Primary page content -->\n</main>",
  },
  "heading-order": {
    problem: "Heading levels do not follow a logical hierarchy.",
    why_it_matters: "Users navigating by headings may find the page structure confusing.",
    recommendation: "Organize headings in a logical hierarchy without unnecessary level skips.",
    fix_example: "<h1>Main heading</h1>\n<h2>Section heading</h2>\n<h3>Subsection</h3>",
  },
  "button-name": {
    problem: "A button does not have an accessible name.",
    why_it_matters: "Screen-reader users may not understand the purpose of the button.",
    recommendation: "Add descriptive visible text or an appropriate aria-label.",
    fix_example: '<button aria-label="Submit application">Submit</button>',
  },
  "link-name": {
    problem: "A link does not have an accessible name.",
    why_it_matters: "Users may not understand the destination or purpose of the link.",
    recommendation: "Provide meaningful visible link text or an accessible name.",
    fix_example: '<a href="/about">About our organization</a>',
  },
  "duplicate-id": {
    problem: "Multiple HTML elements use the same ID.",
    why_it_matters: "Labels, scripts and element references may target the wrong element.",
    recommendation: "Give every HTML ID a unique value within the document.",
    fix_example: '<label for="email">Email</label>\n<input id="email">\n<label for="phone">Phone</label>\n<input id="phone">',
  },
  "non-descriptive-alt": {
    problem: "An image uses generic alternative text such as 'image' or 'photo'.",
    why_it_matters: "Generic labels do not describe the meaning or purpose of the image to screen-reader users.",
    recommendation: "Replace generic alt text with a concise, meaningful description or use alt=\"\" if purely decorative.",
    fix_example: '<img src="campus.jpg" alt="Main campus library entrance">',
  },
  "input-button-name": {
    problem: "An input button does not have an accessible name.",
    why_it_matters: "Assistive technology users cannot tell what action the button performs.",
    recommendation: "Provide a meaningful value attribute, alt (for image inputs), or aria-label.",
    fix_example: '<input type="submit" value="Submit application">',
  },
  "empty-heading": {
    problem: "A heading element has no text content.",
    why_it_matters: "Empty headings clutter screen-reader heading navigation without conveying structure.",
    recommendation: "Add meaningful heading text or remove the empty heading tag.",
    fix_example: "<h2>Available Services</h2>",
  },
  "frame-title": {
    problem: "An iframe does not have a descriptive title attribute.",
    why_it_matters: "Screen-reader users rely on iframe titles to understand embedded content.",
    recommendation: "Add a concise, descriptive title attribute to the iframe.",
    fix_example: '<iframe src="map.html" title="Campus location map"></iframe>',
  },
  "table-has-no-headers": {
    problem: "A table does not contain any header (th) cells.",
    why_it_matters: "Screen readers rely on table headers to associate data cells with row and column headings.",
    recommendation: "Use semantic <th> elements for column or row headers.",
    fix_example: "<table>\n  <tr><th>Name</th><th>Role</th></tr>\n  <tr><td>Asha</td><td>Coordinator</td></tr>\n</table>",
  },
  tabindex: {
    problem: "An element uses a positive tabindex greater than 0.",
    why_it_matters: "Positive tabindex values override natural DOM focus order and confuse keyboard users.",
    recommendation: "Remove positive tabindex values and rely on natural DOM order or tabindex=\"0\".",
    fix_example: '<button tabindex="0">Continue</button>',
  },
};

function getGuidance(rule) {
  return GUIDANCE[rule] || {
    problem: "The automated scanner detected a possible accessibility issue.",
    why_it_matters: "This issue may make website content or functionality harder to use for people with disabilities.",
    recommendation: "Review the affected HTML element and make the necessary accessibility improvements.",
    fix_example: null,
  };
}

function getIssueRule(issue) {
  return (
    issue?.rule_id ||
    issue?.id ||
    issue?.rule ||
    issue?.type ||
    issue?.title ||
    "Unknown issue"
  );
}

function getAutoFixIssueRule(item) {
  return (
    item?.rule ||
    item?.rule_id ||
    item?.id ||
    item?.issue ||
    "Accessibility issue"
  );
}

function getAutoFixIssueDescription(item) {
  return (
    item?.description ||
    item?.reason ||
    item?.recommendation ||
    item?.message ||
    item?.fix ||
    "Please review this accessibility issue manually."
  );
}

function getIssueSeverity(issue) {
  const value = String(issue?.impact || issue?.severity || "moderate").toLowerCase();
  return SEVERITIES.includes(value) ? value : "moderate";
}

function normalizeCounts(counts = {}) {
  return {
    critical: Number(counts.critical || 0),
    serious: Number(counts.serious || 0),
    moderate: Number(counts.moderate || 0),
    minor: Number(counts.minor || 0),
  };
}

function getScore(result) {
  const value = result?.accessibility_score ?? result?.score;

  if (value === null || value === undefined || value === "") {
    return null;
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? Math.max(0, Math.min(100, number))
    : null;
}

function getScoreStatus(score) {
  if (score === null || score === undefined) return "Not Scanned";
  if (score >= 90) return "Good";
  if (score >= 75) return "Needs Improvement";
  if (score >= 50) return "Poor";
  return "Critical";
}

function getResultIssues(data) {
  if (!data) return [];

  // Prefer normalized backend issues because they contain
  // live navigation support information.
  if (Array.isArray(data.issues)) {
    return data.issues;
  }

  if (
    data.axe_scan?.scan_success === true &&
    Array.isArray(data.axe_scan.violations)
  ) {
    return data.axe_scan.violations;
  }

  return [];
}

function getSeverityCounts(data, issues = []) {
  const source = data?.severity_counts || data?.severityCounts;

  if (source) return normalizeCounts(source);

  const counts = {
    critical: 0,
    serious: 0,
    moderate: 0,
    minor: 0,
  };

  issues.forEach((issue) => {
    counts[getIssueSeverity(issue)] += 1;
  });

  return counts;
}

async function readResponse(response) {
  const contentType = response.headers.get("content-type") || "";

  if (contentType.includes("application/json")) {
    const data = await response.json();

    if (!response.ok) {
      let message = data.detail || data.message || "The request failed.";

      if (Array.isArray(message)) {
        message = message
          .map((item) => {
            const location = Array.isArray(item.loc)
              ? item.loc.join(" → ")
              : "Request";

            return `${location}: ${item.msg || "Invalid value"}`;
          })
          .join("\n");
      }

      if (typeof message !== "string") {
        message = JSON.stringify(message);
      }

      throw new Error(message);
    }

    return data;
  }

  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || "The request failed.");
  }

  return response.blob();
}

function downloadBlob(blob, filename) {
  const objectUrl = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");

  anchor.href = objectUrl;
  anchor.download = filename;

  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();

  window.URL.revokeObjectURL(objectUrl);
}

function SectionCard({ title, subtitle, children, className = "" }) {
  return (
    <section
      className={`rounded-2xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}
    >
      {title && (
        <h2 className="text-lg font-bold text-slate-800">
          {title}
        </h2>
      )}

      {subtitle && (
        <p className="mt-1 text-sm text-slate-500">
          {subtitle}
        </p>
      )}

      <div className={title || subtitle ? "mt-4" : ""}>
        {children}
      </div>
    </section>
  );
}

function PageHeading({ title, description }) {
  return (
    <div className="mb-6">
      <h1 className="text-2xl font-extrabold text-slate-900 md:text-3xl">
        {title}
      </h1>

      {description && (
        <p className="mt-2 text-sm text-slate-500">
          {description}
        </p>
      )}
    </div>
  );
}

function ActionButton({
  children,
  onClick,
  disabled = false,
  variant = "primary",
}) {
  const styles = {
    primary: "bg-indigo-600 text-white hover:bg-indigo-700",
    secondary: "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50",
    danger: "bg-rose-600 text-white hover:bg-rose-700",
  };

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`rounded-xl px-4 py-2.5 text-sm font-bold transition disabled:cursor-not-allowed disabled:opacity-50 ${styles[variant]}`}
    >
      {children}
    </button>
  );
}

// --------------------------------------------------
// ISSUE CARD WITH LIVE ISSUE NAVIGATION
// --------------------------------------------------

function IssueCard({ issue, index, onLocateIssue })  {
  const canLocate =
  issue?.live_preview_supported === true &&
  Boolean(issue?.live_preview_rule_id);
  const rule = getIssueRule(issue);
  const severity = getIssueSeverity(issue);
  const guidance = getGuidance(rule);
  const nodes = Array.isArray(issue.nodes) ? issue.nodes : [];

  const message =
    issue.help ||
    issue.message ||
    issue.description ||
    "Accessibility issue detected.";

  const severityStyle = {
    critical: "bg-rose-100 text-rose-700",
    serious: "bg-orange-100 text-orange-700",
    moderate: "bg-amber-100 text-amber-700",
    minor: "bg-emerald-100 text-emerald-700",
  };

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-bold text-slate-800">{rule}</h3>
          <p className="mt-1 text-xs text-slate-500">
            Issue {index + 1}
          </p>
        </div>

        <span
          className={`rounded-full px-3 py-1 text-xs font-bold capitalize ${severityStyle[severity]}`}
        >
          {severity}
        </span>
      </div>

      <div className="mt-4 rounded-xl bg-slate-50 p-4">
        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
          Scanner finding
        </p>

        <p className="mt-2 text-sm leading-6 text-slate-700">
          {message}
        </p>
      </div>

      {canLocate && (
        <div className="mt-4">
          <button
            type="button"
            onClick={onLocateIssue}
            className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-bold text-white hover:bg-indigo-700"
          >
            📍 Locate Issue on Website
          </button>
        </div>
      )}

      <div className="mt-4 grid gap-3 md:grid-cols-3">
        <div className="rounded-xl bg-blue-50 p-4">
          <h4 className="font-bold text-blue-700">Problem</h4>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            {guidance.problem}
          </p>
        </div>

        <div className="rounded-xl bg-amber-50 p-4">
          <h4 className="font-bold text-amber-700">Why it matters</h4>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            {guidance.why_it_matters}
          </p>
        </div>

        <div className="rounded-xl bg-emerald-50 p-4">
          <h4 className="font-bold text-emerald-700">
            Recommendation
          </h4>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            {guidance.recommendation}
          </p>
        </div>
      </div>

      {guidance.fix_example && (
        <div className="mt-4 overflow-hidden rounded-xl border border-slate-200">
          <div className="border-b border-slate-200 bg-slate-50 px-4 py-3">
            <h4 className="text-sm font-bold text-slate-700">
              Suggested code
            </h4>
          </div>

          <pre className="overflow-x-auto whitespace-pre-wrap break-words p-4 text-sm text-emerald-700">
            <code>{guidance.fix_example}</code>
          </pre>

          <div className="flex justify-end border-t border-slate-200 p-3">
            <ActionButton
              variant="secondary"
              onClick={() =>
                navigator.clipboard?.writeText(guidance.fix_example)
              }
            >
              Copy Code
            </ActionButton>
          </div>
        </div>
      )}

      {nodes.length > 0 && (
        <details className="mt-4 rounded-xl border border-slate-200 p-4">
          <summary className="cursor-pointer text-sm font-bold text-slate-700">
            Affected elements ({nodes.length})
          </summary>

          <div className="mt-3 space-y-2">
            {nodes.slice(0, 5).map((node, nodeIndex) => (
              <div
                key={nodeIndex}
                className="rounded-lg bg-slate-50 p-3"
              >
                {node.target && (
                  <p className="break-all text-xs font-semibold text-indigo-700">
                    {Array.isArray(node.target)
                      ? node.target.join(", ")
                      : node.target}
                  </p>
                )}

                {node.html && (
                  <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-words text-xs text-slate-600">
                    {node.html}
                  </pre>
                )}

                {node.failureSummary && (
                  <p className="mt-2 text-xs text-slate-600">
                    {node.failureSummary}
                  </p>
                )}
              </div>
            ))}
          </div>
        </details>
      )}
    </article>
  );
}

function Screenshot({ title, value, onZoom }) {
  if (!value) return null;

  const imageSource = value.startsWith("data:")
    ? value
    : `data:image/png;base64,${value}`;

  return (
    <div className="min-w-0">
      <h4 className="mb-2 text-sm font-bold text-slate-700">
        {title}
      </h4>

      <button
        type="button"
        onClick={() => onZoom(imageSource, title)}
        className="block w-full overflow-hidden rounded-xl border border-slate-200 bg-slate-50"
      >
        <img
          src={imageSource}
          alt={title}
          className="max-h-72 w-full object-contain"
        />
      </button>

      <p className="mt-1 text-xs text-slate-400">
        Select the screenshot to enlarge it.
      </p>
    </div>
  );
}

function ScreenshotUnavailable({ title, message }) {
  return (
    <div className="min-w-0">
      <h4 className="mb-2 text-sm font-bold text-slate-700">
        {title}
      </h4>

      <div className="flex min-h-48 flex-col justify-center rounded-xl border border-amber-200 bg-amber-50 p-5">
        <p className="font-semibold text-amber-800">
          Screenshot unavailable
        </p>

        <p className="mt-2 break-words text-sm leading-6 text-slate-600">
          {message || "The screenshot could not be captured."}
        </p>
      </div>
    </div>
  );
}

// --------------------------------------------------
// MAIN APP COMPONENT
// --------------------------------------------------

export default function App() {
  const [currentPage, setCurrentPage] = useState("dashboard");
  const [url, setUrl] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [deletingId, setDeletingId] = useState(null);
  const [clearingHistory, setClearingHistory] = useState(false);

  const [selectedLiveIssue, setSelectedLiveIssue] = useState(null);
  const livePreviewRef = useRef(null);

  useEffect(() => {
    if (selectedLiveIssue && livePreviewRef.current) {
      livePreviewRef.current.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
      });
    }
  }, [selectedLiveIssue]);

  const [firstScanId, setFirstScanId] = useState("");
  const [secondScanId, setSecondScanId] = useState("");
  const [comparison, setComparison] = useState(null);
  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [comparisonError, setComparisonError] = useState("");

  const [pdfLoading, setPdfLoading] = useState(false);
  const [autoFixLoading, setAutoFixLoading] = useState(false);
  const [autoFixError, setAutoFixError] = useState("");
  const [autoFixResult, setAutoFixResult] = useState(null);
  const [autoFixPdfLoading, setAutoFixPdfLoading] = useState(false);
  const [zoomedScreenshot, setZoomedScreenshot] = useState(null);

  const issues = useMemo(
    () => getResultIssues(result),
    [result]
  );

  const score = useMemo(
    () => getScore(result),
    [result]
  );

  const severityCounts = useMemo(
    () => getSeverityCounts(result, issues),
    [result, issues]
  );

  

  // ------------------------------------------------
  // LOAD HISTORY
  // ------------------------------------------------

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const response = await fetch(`${API_URL}/history`);
      const data = await readResponse(response);

      const rows = Array.isArray(data)
        ? data
        : data.history || data.scans || [];

      setHistory(rows);
    } catch (err) {
      setHistoryError(
        err.message || "Unable to load scan history."
      );
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  // ------------------------------------------------
  // SCAN WEBSITE
  // ------------------------------------------------

  const scanWebsite = async () => {
    let targetUrl = url.trim();

    if (!targetUrl) {
      setError("Please enter a website URL.");
      return;
    }

    if (!/^https?:\/\//i.test(targetUrl)) {
      targetUrl = `https://${targetUrl}`;
    }

    try {
      new URL(targetUrl);
    } catch {
      setError("Please enter a valid website URL.");
      return;
    }

    setLoading(true);
    setError("");
    setSelectedLiveIssue(null);
    setAutoFixResult(null);
    setAutoFixError("");

    try {
      const response = await fetch(`${API_URL}/scan`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ url: targetUrl }),
      });

      const data = await readResponse(response);

      setResult(data);
      setUrl(targetUrl);

      await loadHistory();
    } catch (err) {
      setError(
        err.message ||
          "Website scan failed. Check whether the backend is running."
      );
    } finally {
      setLoading(false);
    }
  };

  // ------------------------------------------------
  // VIEW SAVED SCAN
  // ------------------------------------------------

  const viewScan = async (id) => {
    if (id === null || id === undefined) return;

    setError("");
    setLoading(true);
    setSelectedLiveIssue(null);

    try {
      const response = await fetch(`${API_URL}/history/${id}`);
      const data = await readResponse(response);

      const savedResult = data.result || data.scan || data;
      const savedUrl = savedResult.url || data.url || "";

      setResult(savedResult);
      setUrl(/^https?:\/\//i.test(savedUrl) ? savedUrl : "");
      setAutoFixResult(null);
      setAutoFixError("");
      setCurrentPage("dashboard");
    } catch (err) {
      setError(
        err.message || "Unable to open this saved scan."
      );
    } finally {
      setLoading(false);
    }
  };

  // ------------------------------------------------
  // DELETE ONE SCAN
  // ------------------------------------------------

  const deleteScan = async (id) => {
    if (!window.confirm("Delete this scan from history?")) {
      return;
    }

    setDeletingId(id);
    setHistoryError("");

    try {
      const response = await fetch(`${API_URL}/history/${id}`, {
        method: "DELETE",
      });

      await readResponse(response);

      setHistory((previous) =>
        previous.filter((item) => item.id !== id)
      );

      if (String(firstScanId) === String(id)) {
        setFirstScanId("");
        setComparison(null);
      }

      if (String(secondScanId) === String(id)) {
        setSecondScanId("");
        setComparison(null);
      }
    } catch (err) {
      setHistoryError(
        err.message || "Unable to delete this scan."
      );
    } finally {
      setDeletingId(null);
    }
  };

  // ------------------------------------------------
  // CLEAR HISTORY
  // ------------------------------------------------

  const clearHistory = async () => {
    if (!history.length) return;

    if (
      !window.confirm(
        "Delete all saved scan history? This cannot be undone."
      )
    ) {
      return;
    }

    setClearingHistory(true);
    setHistoryError("");

    try {
      const response = await fetch(`${API_URL}/history`, {
        method: "DELETE",
      });

      await readResponse(response);

      setHistory([]);
      setFirstScanId("");
      setSecondScanId("");
      setComparison(null);
    } catch (err) {
      setHistoryError(
        err.message || "Unable to clear scan history."
      );
    } finally {
      setClearingHistory(false);
    }
  };

  // ------------------------------------------------
  // DOWNLOAD PDF
  // ------------------------------------------------

  const downloadPdf = async () => {
    if (!result) return;

    setPdfLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_URL}/download-report`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(result),
        }
      );

      const blob = await readResponse(response);

      downloadBlob(blob, "accessibility_report.pdf");
    } catch (err) {
      setError(
        err.message || "Unable to generate the PDF report."
      );
    } finally {
      setPdfLoading(false);
    }
  };

  // ------------------------------------------------
  // AUTOMATIC WEBSITE FIX
  // ------------------------------------------------

  const autoFixWebsite = async () => {
    const targetUrl = result?.url || url;

    if (!targetUrl) {
      setAutoFixError(
        "Scan a website before running automatic fixes."
      );
      return;
    }

    setAutoFixLoading(true);
    setAutoFixError("");
    setAutoFixResult(null);

    try {
      const response = await fetch(`${API_URL}/auto-fix`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ url: targetUrl }),
      });

      const data = await readResponse(response);

      setAutoFixResult(data);
    } catch (err) {
      setAutoFixError(
        err.message || "Automatic fixing failed."
      );
    } finally {
      setAutoFixLoading(false);
    }
  };

  // ------------------------------------------------
  // DOWNLOAD CORRECTED HTML
  // ------------------------------------------------

  const downloadFixedHtml = () => {
    if (!autoFixResult?.corrected_html) {
      setAutoFixError(
        "The corrected HTML is not available."
      );
      return;
    }

    const blob = new Blob(
      [autoFixResult.corrected_html],
      {
        type: "text/html;charset=utf-8",
      }
    );

    downloadBlob(blob, "accessibility-improved.html");
  };

  // ------------------------------------------------
  // DOWNLOAD AUTO-FIX PDF
  // ------------------------------------------------

  const downloadAutoFixPDF = async () => {
    if (!autoFixResult) return;

    setAutoFixPdfLoading(true);
    setAutoFixError("");

    try {
      const payload = {
        ...autoFixResult,
        original_score:
          autoFixResult.original_score !== undefined
            ? autoFixResult.original_score
            : score,
        original_severity_counts:
          autoFixResult.original_severity_counts ??
          severityCounts,
      };

      const response = await fetch(
        `${API_URL}/auto-fix-report`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
        }
      );

      const blob = await readResponse(response);

      downloadBlob(
        blob,
        "accessibility_auto_fix_report.pdf"
      );
    } catch (err) {
      setAutoFixError(
        err.message || "Unable to generate the auto-fix PDF."
      );
    } finally {
      setAutoFixPdfLoading(false);
    }
  };

  // ------------------------------------------------
  // COMPARE SCANS
  // ------------------------------------------------

  const compareScans = async () => {
    if (!firstScanId || !secondScanId) {
      setComparisonError("Select two scans to compare.");
      return;
    }

    if (firstScanId === secondScanId) {
      setComparisonError("Select two different scans.");
      return;
    }

    setComparisonLoading(true);
    setComparisonError("");
    setComparison(null);

    try {
      const [firstResponse, secondResponse] =
        await Promise.all([
          fetch(`${API_URL}/history/${firstScanId}`),
          fetch(`${API_URL}/history/${secondScanId}`),
        ]);

      const firstData = await readResponse(firstResponse);
      const secondData = await readResponse(secondResponse);

      const first =
        firstData.result || firstData.scan || firstData;

      const second =
        secondData.result || secondData.scan || secondData;

      const firstIssues = getResultIssues(first);
      const secondIssues = getResultIssues(second);

      const firstRules = new Set(
        firstIssues.map(getIssueRule)
      );

      const secondRules = new Set(
        secondIssues.map(getIssueRule)
      );

      setComparison({
        first,
        second,
        firstScore: getScore(first),
        secondScore: getScore(second),
        firstCounts: getSeverityCounts(first, firstIssues),
        secondCounts: getSeverityCounts(second, secondIssues),
        firstOnly: [...firstRules].filter(
          (rule) => !secondRules.has(rule)
        ),
        secondOnly: [...secondRules].filter(
          (rule) => !firstRules.has(rule)
        ),
        common: [...firstRules].filter(
          (rule) => secondRules.has(rule)
        ),
      });
    } catch (err) {
      setComparisonError(
        err.message ||
          "Unable to compare the selected scans."
      );
    } finally {
      setComparisonLoading(false);
    }
  };

  // ------------------------------------------------
  // AUTOMATIC FIX RESULTS
  // ------------------------------------------------

  const renderAutoFixResults = () => {
    if (!autoFixResult) return null;

    const fixedIssues =
      autoFixResult.fixed_issues || [];

    const manualIssues =
      autoFixResult.manual_issues || [];

    const originalAutoFixScore =
      autoFixResult.original_score ?? null;

    const correctedScore =
      autoFixResult.corrected_score ?? null;

    const originalIssueCount =
      autoFixResult.original_total_issues;

    const correctedIssueCount =
      autoFixResult.corrected_total_issues;

    const beforeScreenshot =
      autoFixResult.before_screenshot;

    const afterScreenshot =
      autoFixResult.after_screenshot;

    const beforeScreenshotError =
      autoFixResult.before_screenshot_error;

    const afterScreenshotError =
      autoFixResult.after_screenshot_error;

    return (
      <div className="mt-7 space-y-5">

        <SectionCard
          title="Automatic Accessibility Improvement"
          subtitle="Review the corrections made to the separate downloaded website snapshot."
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">

            <div className="rounded-xl bg-emerald-50 p-4">
              <p className="text-sm font-semibold text-emerald-700">
                Automatically fixed
              </p>
              <p className="mt-2 text-3xl font-extrabold text-emerald-700">
                {autoFixResult.total_fixed ?? fixedIssues.length}
              </p>
            </div>

            <div className="rounded-xl bg-amber-50 p-4">
              <p className="text-sm font-semibold text-amber-700">
                Needs manual review
              </p>
              <p className="mt-2 text-3xl font-extrabold text-amber-700">
                {autoFixResult.total_manual ?? manualIssues.length}
              </p>
            </div>

            <div className="rounded-xl bg-indigo-50 p-4">
              <p className="text-sm font-semibold text-indigo-700">
                Original score
              </p>
              <p className="mt-2 text-3xl font-extrabold text-indigo-700">
                {originalAutoFixScore ?? "N/A"}
                {originalAutoFixScore !== null && (
                  <span className="text-base">/100</span>
                )}
              </p>
              <p className="mt-1 text-xs text-indigo-600">
                {getScoreStatus(originalAutoFixScore)}
              </p>
            </div>

            <div className="rounded-xl bg-blue-50 p-4">
              <p className="text-sm font-semibold text-blue-700">
                Corrected score
              </p>
              <p className="mt-2 text-3xl font-extrabold text-blue-700">
                {correctedScore ?? "N/A"}
                {correctedScore !== null && (
                  <span className="text-base">/100</span>
                )}
              </p>
              <p className="mt-1 text-xs text-blue-600">
                {getScoreStatus(correctedScore)}
              </p>
            </div>

          </div>

          {(originalIssueCount !== undefined ||
            correctedIssueCount !== undefined) && (
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 p-4">
                <p className="text-sm text-slate-500">
                  Original detected rules
                </p>
                <p className="mt-1 text-2xl font-bold text-slate-800">
                  {originalIssueCount ?? "N/A"}
                </p>
              </div>

              <div className="rounded-xl border border-slate-200 p-4">
                <p className="text-sm text-slate-500">
                  Corrected detected rules
                </p>
                <p className="mt-1 text-2xl font-bold text-slate-800">
                  {correctedIssueCount ?? "N/A"}
                </p>
              </div>
            </div>
          )}

          <div className="mt-5 flex flex-wrap gap-3">
            <ActionButton onClick={downloadFixedHtml}>
              Download Corrected HTML
            </ActionButton>

            <ActionButton
              variant="secondary"
              onClick={downloadAutoFixPDF}
              disabled={autoFixPdfLoading}
            >
              {autoFixPdfLoading
                ? "Generating PDF..."
                : "Download Auto-Fix PDF"}
            </ActionButton>
          </div>
        </SectionCard>

        <SectionCard
          title="Before and After Comparison"
          subtitle="Visual comparison of the original website and the separate corrected HTML snapshot."
        >
          <div className="grid gap-5 md:grid-cols-2">
            <div>
              {beforeScreenshot ? (
                <Screenshot
                  title="Before - Original Website"
                  value={beforeScreenshot}
                  onZoom={(src, title) =>
                    setZoomedScreenshot({ src, title })
                  }
                />
              ) : (
                <ScreenshotUnavailable
                  title="Before - Original Website"
                  message={
                    beforeScreenshotError ||
                    "The original website screenshot could not be captured."
                  }
                />
              )}
            </div>

            <div>
              {afterScreenshot ? (
                <Screenshot
                  title="After - Corrected HTML"
                  value={afterScreenshot}
                  onZoom={(src, title) =>
                    setZoomedScreenshot({ src, title })
                  }
                />
              ) : (
                <ScreenshotUnavailable
                  title="After - Corrected HTML"
                  message={
                    afterScreenshotError ||
                    "The corrected HTML screenshot could not be captured."
                  }
                />
              )}
            </div>
          </div>

          <p className="mt-4 text-xs leading-5 text-slate-500">
            The original live website is never modified. The corrected
            version is a separate HTML snapshot. Dynamic JavaScript
            content and external resources may look different in the
            corrected preview.
          </p>
        </SectionCard>

        {fixedIssues.length > 0 && (
          <SectionCard
            title="Successfully Applied Fixes"
            subtitle="Corrections applied to the separate HTML snapshot."
          >
            <div className="space-y-3">
              {fixedIssues.map((item, index) => (
                <div
                  key={index}
                  className="rounded-xl border border-emerald-200 bg-emerald-50 p-4"
                >
                  <p className="font-bold text-emerald-800">
                    {getAutoFixIssueRule(item)}
                  </p>
                  <p className="mt-2 text-sm leading-6 text-slate-700">
                    {getAutoFixIssueDescription(item)}
                  </p>
                  <span className="mt-3 inline-block rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-700">
                    Correction applied
                  </span>
                </div>
              ))}
            </div>
          </SectionCard>
        )}

        {manualIssues.length > 0 && (
          <SectionCard
            title="Issues Requiring Manual Review"
            subtitle="These issues require human judgment and cannot safely be corrected automatically."
          >
            <div className="space-y-3">
              {manualIssues.map((item, index) => (
                <div
                  key={index}
                  className="rounded-xl border border-amber-200 bg-amber-50 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-bold text-amber-800">
                      {getAutoFixIssueRule(item)}
                    </p>
                    <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-700">
                      Manual review
                    </span>
                  </div>

                  <p className="mt-2 text-sm leading-6 text-slate-700">
                    {getAutoFixIssueDescription(item)}
                  </p>

                  {(item.element || item.html || item.target) && (
                    <pre className="mt-3 overflow-x-auto whitespace-pre-wrap break-words rounded-lg bg-white p-3 text-xs text-slate-600">
                      {typeof (item.element || item.html || item.target) === "string"
                        ? item.element || item.html || item.target
                        : JSON.stringify(
                            item.element || item.html || item.target,
                            null,
                            2
                          )}
                    </pre>
                  )}
                </div>
              ))}
            </div>
          </SectionCard>
        )}

        {autoFixResult.corrected_html && (
          <SectionCard title="Corrected HTML Preview">
            <p className="mb-3 text-sm text-slate-500">
              Preview of the separate corrected website snapshot.
              The original live website remains unchanged.
            </p>

            <iframe
              title="Corrected website preview"
              srcDoc={autoFixResult.corrected_html}
              sandbox=""
              className="h-[520px] w-full rounded-xl border border-slate-200 bg-white"
            />
          </SectionCard>
        )}

        <p className="text-xs leading-5 text-slate-500">
          Important: Scores are indicative project-specific scores,
          not official WCAG compliance ratings. Automatic fixes are
          limited to changes that can be made safely. Manual
          accessibility testing is still necessary.
        </p>
      </div>
    );
  };

  // ------------------------------------------------
  // MAIN RENDER
  // ------------------------------------------------

  return (
    <div className="min-h-screen bg-slate-100 text-slate-800">
      <div className="flex min-h-screen">

        {/* SIDEBAR */}

        <aside className="hidden w-64 shrink-0 flex-col bg-slate-950 text-white md:flex">
          <div className="border-b border-white/10 px-6 py-6">
            <p className="text-xs font-bold uppercase tracking-widest text-violet-300">
              Digital Accessibility
            </p>

            <h1 className="mt-2 text-xl font-extrabold">
              Evaluator
            </h1>

            <p className="mt-1 text-xs text-slate-400">
              WCAG-based website analysis
            </p>
          </div>

          <nav className="flex-1 space-y-2 p-4">
            {NAVIGATION.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setCurrentPage(item.id)}
                className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-sm font-semibold transition ${
                  currentPage === item.id
                    ? "bg-violet-600 text-white shadow-lg"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                <span className="w-5 text-center text-lg">
                  {item.icon}
                </span>
                {item.label}
              </button>
            ))}
          </nav>

          <div className="border-t border-white/10 p-5 text-xs text-slate-500">
            Digital Accessibility Evaluator
            <br />
            WCAG-based analysis
          </div>
        </aside>

        {/* MAIN CONTENT */}

        <main className="min-w-0 flex-1 p-3 sm:p-5 lg:p-7">

          {/* MOBILE NAVIGATION */}

          <div className="mb-4 flex gap-2 overflow-x-auto rounded-xl bg-white p-2 shadow-sm md:hidden">
            {NAVIGATION.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setCurrentPage(item.id)}
                className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs font-bold ${
                  currentPage === item.id
                    ? "bg-violet-600 text-white"
                    : "bg-slate-100 text-slate-600"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          {/* GLOBAL ERROR */}

          {error && (
            <div className="mb-5 flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => setError("")}
                className="font-bold"
              >
                ✕
              </button>
            </div>
          )}

          {/* DASHBOARD */}

          {currentPage === "dashboard" && (
            <>
              <ModernDashboard
                url={url}
                setUrl={setUrl}
                scanWebsite={scanWebsite}
                loading={loading}
                score={score}
                severityCounts={severityCounts}
                issues={issues}
                history={history}
                result={result}
                downloadPdf={downloadPdf}
                setPage={setCurrentPage}
                viewScan={viewScan}
              />

              {result && /^https?:\/\//i.test(result.url || "") && (
                <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <h2 className="text-lg font-extrabold text-slate-800">
                        Website Improvement Prototype
                      </h2>
                      <p className="mt-1 text-sm text-slate-500">
                        Automatically correct selected HTML issues and review the improvements.
                      </p>
                    </div>

                    <ActionButton
                      onClick={autoFixWebsite}
                      disabled={autoFixLoading}
                    >
                      {autoFixLoading
                        ? "Applying fixes..."
                        : "Run Automatic Fix"}
                    </ActionButton>
                  </div>

                  {autoFixError && (
                    <p className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">
                      {autoFixError}
                    </p>
                  )}

                  {autoFixLoading && (
                    <p className="mt-4 text-sm text-indigo-600">
                      Fetching the website and applying supported corrections...
                    </p>
                  )}
                </div>
              )}

              {renderAutoFixResults()}
            </>
          )}

          {/* COMPARE SCANS */}

          {currentPage === "compare" && (
            <div className="mx-auto max-w-6xl space-y-6">
              <PageHeading
                title="Compare Website Scans"
                description="Compare accessibility scores and detected rules from two saved scans."
              />

              <SectionCard
                title="Select scans"
                subtitle="Choose two different saved website scans."
              >
                <div className="grid gap-4 md:grid-cols-2">
                  <label className="block text-sm font-semibold text-slate-700">
                    First website
                    <select
                      value={firstScanId}
                      onChange={(event) =>
                        setFirstScanId(event.target.value)
                      }
                      className="mt-2 w-full rounded-xl border border-slate-300 bg-white p-3"
                    >
                      <option value="">Select first scan</option>
                      {history.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.url || "Unknown website"} —{" "}
                          {item.score ??
                            item.accessibility_score ??
                            "N/A"}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label className="block text-sm font-semibold text-slate-700">
                    Second website
                    <select
                      value={secondScanId}
                      onChange={(event) =>
                        setSecondScanId(event.target.value)
                      }
                      className="mt-2 w-full rounded-xl border border-slate-300 bg-white p-3"
                    >
                      <option value="">Select second scan</option>
                      {history.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.url || "Unknown website"} —{" "}
                          {item.score ??
                            item.accessibility_score ??
                            "N/A"}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <div className="mt-4">
                  <ActionButton
                    onClick={compareScans}
                    disabled={comparisonLoading}
                  >
                    {comparisonLoading
                      ? "Comparing..."
                      : "Compare Scans"}
                  </ActionButton>
                </div>

                {comparisonError && (
                  <p className="mt-3 text-sm text-rose-600">
                    {comparisonError}
                  </p>
                )}
              </SectionCard>

              {comparison && (
                <>
                  <div className="grid gap-4 md:grid-cols-2">
                    {[comparison.first, comparison.second].map(
                      (item, index) => {
                        const itemScore =
                          index === 0
                            ? comparison.firstScore
                            : comparison.secondScore;

                        return (
                          <SectionCard
                            key={index}
                            title={
                              index === 0
                                ? "First Website"
                                : "Second Website"
                            }
                            subtitle={
                              item.url ||
                              "Website URL unavailable"
                            }
                          >
                            <p className="text-4xl font-extrabold text-indigo-600">
                              {itemScore ?? "N/A"}
                              <span className="text-base text-slate-400">
                                {itemScore !== null ? "/100" : ""}
                              </span>
                            </p>

                            <p className="mt-2 text-sm font-semibold text-slate-500">
                              {getScoreStatus(itemScore)}
                            </p>
                          </SectionCard>
                        );
                      }
                    )}
                  </div>

                  <SectionCard title="Comparison summary">
                    <div className="grid gap-3 sm:grid-cols-3">
                      <div className="rounded-xl bg-emerald-50 p-4">
                        <p className="text-sm font-semibold text-emerald-700">
                          Rules only in first scan
                        </p>
                        <p className="mt-2 text-3xl font-extrabold text-emerald-700">
                          {comparison.firstOnly.length}
                        </p>
                      </div>

                      <div className="rounded-xl bg-rose-50 p-4">
                        <p className="text-sm font-semibold text-rose-700">
                          Rules only in second scan
                        </p>
                        <p className="mt-2 text-3xl font-extrabold text-rose-700">
                          {comparison.secondOnly.length}
                        </p>
                      </div>

                      <div className="rounded-xl bg-indigo-50 p-4">
                        <p className="text-sm font-semibold text-indigo-700">
                          Common rules
                        </p>
                        <p className="mt-2 text-3xl font-extrabold text-indigo-700">
                          {comparison.common.length}
                        </p>
                      </div>
                    </div>

                    <p className="mt-4 text-xs leading-5 text-slate-500">
                      These groups show which rule IDs appear in each scan.
                      A rule appearing in only one scan does not, by itself,
                      prove that an issue was fixed or newly introduced.
                    </p>
                  </SectionCard>

                  {[
                    ["Rules only in first scan", comparison.firstOnly],
                    ["Rules only in second scan", comparison.secondOnly],
                    ["Rules present in both scans", comparison.common],
                  ].map(([heading, rules]) => (
                    <SectionCard key={heading} title={heading}>
                      {rules.length ? (
                        <div className="flex flex-wrap gap-2">
                          {rules.map((rule) => (
                            <span
                              key={rule}
                              className="rounded-lg bg-slate-100 px-3 py-2 text-sm text-slate-700"
                            >
                              {rule}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <p className="text-sm text-slate-500">
                          No rules in this group.
                        </p>
                      )}
                    </SectionCard>
                  ))}
                </>
              )}
            </div>
          )}

          {/* SCAN HISTORY */}

          {currentPage === "history" && (
            <div className="mx-auto max-w-6xl space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <PageHeading
                  title="Scan History"
                  description="View, reopen and manage previously saved website scans."
                />

                <div className="flex gap-2">
                  <ActionButton
                    variant="secondary"
                    onClick={loadHistory}
                    disabled={historyLoading}
                  >
                    {historyLoading ? "Refreshing..." : "Refresh"}
                  </ActionButton>

                  <ActionButton
                    variant="danger"
                    onClick={clearHistory}
                    disabled={clearingHistory || !history.length}
                  >
                    {clearingHistory ? "Clearing..." : "Clear All"}
                  </ActionButton>
                </div>
              </div>

              {historyError && (
                <p className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700">
                  {historyError}
                </p>
              )}

              <SectionCard title="Saved scans">
                {historyLoading ? (
                  <p className="py-8 text-center text-sm text-slate-500">
                    Loading scan history...
                  </p>
                ) : history.length ? (
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[760px] text-left text-sm">
                      <thead>
                        <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                          <th className="px-3 py-3">Website</th>
                          <th className="px-3 py-3">Date</th>
                          <th className="px-3 py-3">Score</th>
                          <th className="px-3 py-3">Issues</th>
                          <th className="px-3 py-3">Actions</th>
                        </tr>
                      </thead>

                      <tbody>
                        {history.map((item) => (
                          <tr
                            key={item.id}
                            className="border-b border-slate-100"
                          >
                            <td className="max-w-xs truncate px-3 py-4 font-semibold">
                              {item.url || "Unknown website"}
                            </td>

                            <td className="px-3 py-4 text-slate-500">
                              {item.created_at || item.date || "—"}
                            </td>

                            <td className="px-3 py-4 font-bold">
                              {item.score ??
                                item.accessibility_score ??
                                "N/A"}
                            </td>

                            <td className="px-3 py-4">
                              {item.total_issues ?? 0}
                            </td>

                            <td className="px-3 py-4">
                              <div className="flex gap-2">
                                <ActionButton
                                  onClick={() => viewScan(item.id)}
                                >
                                  View
                                </ActionButton>

                                <ActionButton
                                  variant="danger"
                                  disabled={deletingId === item.id}
                                  onClick={() => deleteScan(item.id)}
                                >
                                  {deletingId === item.id
                                    ? "Deleting..."
                                    : "Delete"}
                                </ActionButton>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="py-8 text-center text-sm text-slate-500">
                    No saved scans yet. Scan a website to create your first history entry.
                  </p>
                )}
              </SectionCard>
            </div>
          )}

          {/* ISSUES AND RECOMMENDATIONS */}

          {currentPage === "issues" && (
            <div className="mx-auto max-w-6xl space-y-6">
              <PageHeading
                title="Issues & Recommendations"
                description="Understand detected accessibility issues and how to improve them."
              />

              {result ? (
                <>
                  <SectionCard
                    title="Current scan"
                    subtitle={result.url || url}
                  >
                    <div className="grid gap-3 sm:grid-cols-3">
                      <div className="rounded-xl bg-indigo-50 p-4">
                        <p className="text-sm text-indigo-700">
                          Accessibility score
                        </p>
                        <p className="mt-2 text-3xl font-extrabold text-indigo-700">
                          {score ?? "N/A"}
                        </p>
                      </div>

                      <div className="rounded-xl bg-rose-50 p-4">
                        <p className="text-sm text-rose-700">
                          Detected issues
                        </p>
                        <p className="mt-2 text-3xl font-extrabold text-rose-700">
                          {issues.length}
                        </p>
                      </div>

                      <div className="rounded-xl bg-emerald-50 p-4">
                        <p className="text-sm text-emerald-700">
                          Scan status
                        </p>
                        <p className="mt-2 text-xl font-extrabold text-emerald-700">
                          {getScoreStatus(score)}
                        </p>
                      </div>
                    </div>

                    <div className="mt-4">
                      <ActionButton
                        onClick={downloadPdf}
                        disabled={pdfLoading}
                      >
                        {pdfLoading
                          ? "Generating PDF..."
                          : "Download PDF Report"}
                      </ActionButton>
                    </div>
                  </SectionCard>

                  {issues.length ? (
                    <div className="space-y-4">
                      {issues.map((issue, index) => (
                        <IssueCard
                          key={`${getIssueRule(issue)}-${index}`}
                          issue={issue}
                          index={index}
                          
                          onLocateIssue={() => {
                            setSelectedLiveIssue(issue);
                          }}
                        />
                      ))}
                      {selectedLiveIssue && (
  <div
    ref={livePreviewRef}
    className="mt-6 rounded-2xl border-2 border-indigo-200 bg-white p-5 shadow-lg"
  >
    <LiveIssuePreview
      key={`${result?.url || url}:${
        selectedLiveIssue.live_preview_rule_id ||
        getIssueRule(selectedLiveIssue)
      }`}
      url={result?.url || url}
      issue={selectedLiveIssue}
      onClose={() => setSelectedLiveIssue(null)}
    />
  </div>
)}
                    </div>
                  ) : (
                    <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-6">
                      <h3 className="font-bold text-emerald-800">
                        No issues detected in this scan.
                      </h3>
                      <p className="mt-2 text-sm text-slate-600">
                        This does not guarantee complete WCAG compliance.
                        Manual accessibility testing is still necessary.
                      </p>
                    </div>
                  )}
                </>
              ) : (
                <SectionCard>
                  <p className="text-sm text-slate-500">
                    Scan a website first to view its issues and recommendations.
                  </p>

                  <div className="mt-4">
                    <ActionButton
                      onClick={() => setCurrentPage("dashboard")}
                    >
                      Go to Dashboard
                    </ActionButton>
                  </div>
                </SectionCard>
              )}
            </div>
          )}

          {/* HTML SCANNER */}

          {currentPage === "browserScan" && (
            <BrowserAssistedScan onScanComplete={loadHistory} />
          )}

        </main>
      </div>

      {/* LIVE ISSUE NAVIGATION PREVIEW */}

      {/* SCREENSHOT ZOOM MODAL */}

      {zoomedScreenshot && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Screenshot preview"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
          onClick={() => setZoomedScreenshot(null)}
        >
          <div
            className="max-h-full w-full max-w-6xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="mb-3 flex items-center justify-between gap-3 text-white">
              <h2 className="font-bold">
                {zoomedScreenshot.title}
              </h2>

              <button
                type="button"
                onClick={() => setZoomedScreenshot(null)}
                className="rounded-lg bg-white/20 px-4 py-2 text-sm font-bold hover:bg-white/30"
              >
                Close ✕
              </button>
            </div>

            <img
              src={zoomedScreenshot.src}
              alt={zoomedScreenshot.title}
              className="max-h-[85vh] w-full rounded-xl bg-white object-contain"
            />
          </div>
        </div>
      )}

    </div>
  );
}

