import React, { useState, useRef } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function getIssueName(issue) {
  return issue.id || issue.rule_id || issue.rule || "Accessibility issue";
}

function getIssueDescription(issue) {
  return issue.description || issue.message || issue.help ||
    issue.recommendation || "No description available.";
}

function getIssueSeverity(issue) {
  return (issue.impact || issue.severity || "moderate").toLowerCase();
}

function getIssueCount(issue) {
  return issue.count ?? issue.affected_count ?? issue.nodes?.length ?? 0;
}

function downloadFile(content, filename, type) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();

  URL.revokeObjectURL(url);
}

const GENERIC_ALT_VALUES = [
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
];

function getImagesNeedingAlt(html) {
  const parser = new DOMParser();
  const document = parser.parseFromString(html, "text/html");

  return Array.from(document.querySelectorAll("img"))
    .map((img, index) => ({
      image_index: index,
      src: img.getAttribute("src") || "",
      alt: img.getAttribute("alt"),
      needsAlt:
        img.getAttribute("alt") === null ||
        GENERIC_ALT_VALUES.includes(
          (img.getAttribute("alt") || "").trim().toLowerCase()
        )
    }))
    .filter((img) => img.needsAlt);
}

export default function BrowserAssistedScan({ onScanComplete }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [scanResult, setScanResult] = useState(null);
  const [autoFixResult, setAutoFixResult] = useState(null);
  const [images, setImages] = useState([]);
  const [imageChoices, setImageChoices] = useState({});

  const [loading, setLoading] = useState(false);
  const [fixing, setFixing] = useState(false);
  const [error, setError] = useState("");

  const fileInputRef = useRef(null);

  function handleFileChange(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!/\.(html|htm)$/i.test(file.name)) {
      setError("Please upload an HTML or HTM file.");
      setSelectedFile(null);
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("File size must not exceed 5 MB.");
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
    setScanResult(null);
    setAutoFixResult(null);
    setImages([]);
    setImageChoices({});
    setError("");
  }

  function updateImageChoice(index, field, value) {
    setImageChoices((previous) => ({
      ...previous,
      [index]: {
        ...previous[index],
        [field]: value
      }
    }));
  }

  async function handleScan() {
    if (!selectedFile) {
      setError("Please select an HTML file first.");
      return;
    }

    setLoading(true);
    setError("");
    setScanResult(null);
    setAutoFixResult(null);

    try {
      const html = await selectedFile.text();
      setImages(getImagesNeedingAlt(html));

      const formData = new FormData();
      formData.append("file", selectedFile);

      const response = await fetch(`${API_URL}/scan-html`, {
        method: "POST",
        body: formData
      });

      const data = await response.json();

      if (!response.ok) {
        const message = Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg).join(", ")
          : data.detail;

        throw new Error(message || "HTML scanning failed.");
      }

      setScanResult(data);
      if (onScanComplete) {
        onScanComplete();
      }
    } catch (err) {
      setError(err.message || "Unable to scan HTML file.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAutoFix() {
    if (!selectedFile || !scanResult) {
      setError("Please scan your HTML file first.");
      return;
    }

    // Validate the user's choices before sending them.
    for (const image of images) {
      const choice = imageChoices[image.image_index];

      if (!choice) {
        setError(
          `Please provide alternative text or select Decorative Image for image ${image.image_index + 1}.`
        );
        return;
      }

      if (!choice.decorative && !choice.alt_text?.trim()) {
        setError(
          `Please enter meaningful alternative text for image ${image.image_index + 1}, or select Decorative Image.`
        );
        return;
      }

      if (
        !choice.decorative &&
        GENERIC_ALT_VALUES.includes(choice.alt_text.trim().toLowerCase())
      ) {
        setError(
          `Alternative text for image ${image.image_index + 1} is too generic. Please enter a meaningful description or select Decorative Image.`
        );
        return;
      }
    }

    setFixing(true);
    setError("");
    setAutoFixResult(null);

    try {
      const originalHtml = await selectedFile.text();

      const image_alt_texts = images.map((image) => {
        const choice = imageChoices[image.image_index] || {};

        return {
          image_index: image.image_index,
          src: image.src,
          decorative: Boolean(choice.decorative),
          alt_text: choice.decorative ? "" : (choice.alt_text || "").trim()
        };
      });

      const response = await fetch(`${API_URL}/auto-fix-html`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          html_content: originalHtml,
          filename: selectedFile.name,
          page_language: "en",
          image_alt_texts
        })
      });

      const data = await response.json();

      if (!response.ok) {
        const message = Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg).join(", ")
          : data.detail;

        throw new Error(message || "Automatic fixing failed.");
      }

      setAutoFixResult({
        ...data,
        original_html: data.original_html ?? originalHtml
      });
    } catch (err) {
      setError(err.message || "Unable to fix HTML.");
    } finally {
      setFixing(false);
    }
  }

  function clearAll() {
    setSelectedFile(null);
    setScanResult(null);
    setAutoFixResult(null);
    setImages([]);
    setImageChoices({});
    setError("");

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  function downloadOriginalHtml() {
    if (!selectedFile) return;

    selectedFile.text().then((html) => {
      downloadFile(html, `original_${selectedFile.name}`, "text/html");
    });
  }

  function downloadCorrectedHtml() {
    if (!autoFixResult?.corrected_html) return;

    downloadFile(
      autoFixResult.corrected_html,
      `corrected_${selectedFile?.name || "page.html"}`,
      "text/html"
    );
  }

  function downloadImprovementReport() {
    if (!autoFixResult) return;

    const report = {
      filename: selectedFile?.name,
      original_score:
        autoFixResult.original_score ??
        scanResult?.accessibility_score ??
        scanResult?.score,
      corrected_score: autoFixResult.corrected_score ?? autoFixResult.score,
      fixed_issues: autoFixResult.fixed_issues || [],
      manual_issues: autoFixResult.manual_issues || [],
      original_issues: autoFixResult.original_issues || [],
      corrected_issues: autoFixResult.corrected_issues || [],
      limitations: autoFixResult.limitations || []
    };

    downloadFile(
      JSON.stringify(report, null, 2),
      "accessibility_improvement_report.json",
      "application/json"
    );
  }

  const issues = scanResult?.issues || [];
  const fixedIssues = autoFixResult?.fixed_issues || [];
  const manualIssues = autoFixResult?.manual_issues || [];

  const originalScore =
    autoFixResult?.original_score ??
    scanResult?.score ??
    scanResult?.accessibility_score ??
    "N/A";

  const correctedScore =
    autoFixResult?.corrected_score ??
    autoFixResult?.score ??
    "N/A";

  return (
    <div className="space-y-6 text-slate-100">

      <div>
        <h2 className="text-2xl font-bold text-white">
          HTML Accessibility Improvement Prototype
        </h2>
        <p className="mt-2 text-sm text-slate-400">
          Upload an HTML snapshot, identify accessibility issues,
          provide missing image descriptions and compare the results.
        </p>
      </div>

      {/* UPLOAD */}

      <section className="space-y-4 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
        <h3 className="text-lg font-semibold text-white">Upload HTML File</h3>

        <input
          ref={fileInputRef}
          type="file"
          accept=".html,.htm,text/html"
          onChange={handleFileChange}
          className="block w-full text-sm text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-blue-600 file:px-4 file:py-2 file:text-white"
        />

        {selectedFile && (
          <p className="text-sm text-green-400">
            Selected file: {selectedFile.name}
          </p>
        )}

        <div className="flex flex-wrap gap-3">
          <button
            onClick={handleScan}
            disabled={!selectedFile || loading}
            className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
          >
            {loading ? "Scanning..." : "Scan HTML"}
          </button>

          <button
            onClick={clearAll}
            className="rounded-lg border border-slate-600 px-5 py-2.5 text-sm text-slate-300"
          >
            Clear
          </button>
        </div>

        {error && (
          <p className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
            {error}
          </p>
        )}
      </section>

      {/* IMAGE ALT TEXT INPUT */}

      {scanResult && images.length > 0 && (
        <section className="space-y-4 rounded-xl border border-yellow-500/30 bg-slate-900/60 p-5">
          <div>
            <h3 className="text-lg font-semibold text-white">
              Add Alternative Text to Images
            </h3>
            <p className="mt-1 text-sm text-slate-400">
              Describe the purpose or meaningful content of each image.
              If an image is purely decorative, select that option instead.
            </p>
          </div>

          {images.map((image) => {
            const choice = imageChoices[image.image_index] || {};

            return (
              <div
                key={image.image_index}
                className="space-y-3 rounded-lg border border-slate-700 bg-slate-950 p-4"
              >
                <div>
                  <p className="font-semibold text-white">
                    Image {image.image_index + 1}
                  </p>
                  <p className="mt-1 break-all text-xs text-slate-400">
                    Source: {image.src || "No source attribute"}
                  </p>
                  {image.alt !== null && (
                    <p className="mt-1 text-xs text-yellow-300">
                      Existing alt text: {image.alt}
                    </p>
                  )}
                </div>

                <label className="block text-sm text-slate-300">
                  Alternative text
                </label>

                <textarea
                  rows={2}
                  value={choice.alt_text || ""}
                  disabled={Boolean(choice.decorative)}
                  onChange={(event) =>
                    updateImageChoice(
                      image.image_index,
                      "alt_text",
                      event.target.value
                    )
                  }
                  placeholder="Example: A red bus travelling on a city road"
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 p-3 text-sm text-white disabled:opacity-40"
                />

                <label className="flex items-center gap-2 text-sm text-slate-300">
                  <input
                    type="checkbox"
                    checked={Boolean(choice.decorative)}
                    onChange={(event) => {
                      const decorative = event.target.checked;

                      setImageChoices((previous) => ({
                        ...previous,
                        [image.image_index]: {
                          ...previous[image.image_index],
                          decorative,
                          alt_text: decorative
                            ? ""
                            : previous[image.image_index]?.alt_text || ""
                        }
                      }));
                    }}
                    className="h-4 w-4"
                  />
                  This is a decorative image (use alt="")
                </label>
              </div>
            );
          })}

          <p className="text-xs text-yellow-300">
            Do not use a filename as a description unless it accurately
            describes the image. Decorative images receive empty alt text.
          </p>
        </section>
      )}

      {/* SCAN RESULTS */}

      {scanResult && (
        <section className="space-y-5 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
          <div>
            <h3 className="text-lg font-semibold text-white">
              HTML Accessibility Scan Results
            </h3>
            <p className="mt-1 text-sm text-slate-400">
              {scanResult.filename || selectedFile?.name}
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-700 p-4">
              <p className="text-sm text-slate-400">Accessibility Score</p>
              <p className="mt-2 text-3xl font-bold text-blue-400">
                {scanResult.score ?? scanResult.accessibility_score ?? "N/A"}
              </p>
            </div>

            <div className="rounded-lg border border-slate-700 p-4">
              <p className="text-sm text-slate-400">Total Issues</p>
              <p className="mt-2 text-3xl font-bold text-red-400">
                {scanResult.total_issues ?? issues.length}
              </p>
            </div>

            <div className="rounded-lg border border-slate-700 p-4">
              <p className="text-sm text-slate-400">Affected Elements</p>
              <p className="mt-2 text-3xl font-bold text-yellow-400">
                {scanResult.affected_elements ?? 0}
              </p>
            </div>
          </div>

          <div>
            <h4 className="mb-3 font-semibold text-white">
              Detected Accessibility Issues
            </h4>

            {issues.length === 0 ? (
              <p className="text-sm text-slate-400">
                No issues were detected in this HTML snapshot.
              </p>
            ) : (
              <div className="space-y-3">
                {issues.map((issue, index) => (
                  <div
                    key={`${getIssueName(issue)}-${index}`}
                    className="rounded-lg border border-slate-700 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-medium text-white">
                        {getIssueName(issue)}
                      </p>
                      <span className="rounded-full bg-red-500/10 px-3 py-1 text-xs text-red-300">
                        {getIssueSeverity(issue)}
                      </span>
                    </div>

                    <p className="mt-2 text-sm text-slate-400">
                      {getIssueDescription(issue)}
                    </p>

                    <p className="mt-2 text-xs text-slate-500">
                      Affected elements: {getIssueCount(issue)}
                    </p>

                    {issue.recommendation && (
                      <p className="mt-2 text-sm text-blue-300">
                        Recommendation: {issue.recommendation}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <button
            onClick={handleAutoFix}
            disabled={fixing}
            className="rounded-lg bg-green-600 px-5 py-3 text-sm font-semibold text-white disabled:opacity-50"
          >
            {fixing ? "Applying Safe Fixes..." : "Improve HTML Automatically"}
          </button>
        </section>
      )}

      {/* IMPROVEMENT RESULTS */}

      {autoFixResult && (
        <>
          <section className="space-y-4 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
            <h3 className="text-lg font-semibold text-white">
              Improvement Results
            </h3>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-4">
                <p className="text-sm text-red-300">Original Accessibility Score</p>
                <p className="mt-2 text-3xl font-bold text-red-400">
                  {originalScore}
                </p>
              </div>

              <div className="rounded-lg border border-green-500/20 bg-green-500/10 p-4">
                <p className="text-sm text-green-300">Corrected Accessibility Score</p>
                <p className="mt-2 text-3xl font-bold text-green-400">
                  {correctedScore}
                </p>
              </div>
            </div>

            <p className="text-sm text-slate-400">
              This is an indicative project-specific accessibility score,
              not an official WCAG compliance rating.
            </p>
          </section>

          {/* BEFORE AND AFTER SCREENSHOTS */}

          <section className="space-y-5 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
            <div>
              <h3 className="text-lg font-semibold text-white">
                Visual Before and After Comparison
              </h3>
              <p className="mt-1 text-sm text-slate-400">
                Compare the original HTML page with the corrected HTML page.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              <div className="overflow-hidden rounded-xl border border-red-500/30 bg-slate-950">
                <div className="border-b border-slate-700 p-3">
                  <h4 className="font-semibold text-red-400">Before Improvement</h4>
                  <p className="mt-1 text-xs text-slate-400">Original uploaded HTML</p>
                </div>
                <div className="flex min-h-[250px] items-center justify-center p-3">
                  {autoFixResult.before_screenshot ? (
                    <img
                      src={`data:image/png;base64,${autoFixResult.before_screenshot}`}
                      alt="Original website before accessibility improvements"
                      className="h-auto w-full rounded-lg border border-slate-700"
                    />
                  ) : (
                    <p className="text-center text-sm text-red-300">
                      {autoFixResult.before_screenshot_error ||
                        "Original screenshot is unavailable."}
                    </p>
                  )}
                </div>
              </div>

              <div className="overflow-hidden rounded-xl border border-green-500/30 bg-slate-950">
                <div className="border-b border-slate-700 p-3">
                  <h4 className="font-semibold text-green-400">After Improvement</h4>
                  <p className="mt-1 text-xs text-slate-400">Corrected HTML snapshot</p>
                </div>
                <div className="flex min-h-[250px] items-center justify-center p-3">
                  {autoFixResult.after_screenshot ? (
                    <img
                      src={`data:image/png;base64,${autoFixResult.after_screenshot}`}
                      alt="Corrected website after accessibility improvements"
                      className="h-auto w-full rounded-lg border border-slate-700"
                    />
                  ) : (
                    <p className="text-center text-sm text-yellow-300">
                      {autoFixResult.after_screenshot_error ||
                        "Corrected screenshot is unavailable."}
                    </p>
                  )}
                </div>
              </div>
            </div>

            <p className="text-xs text-slate-500">
              Alternative text is generally not visible in screenshots,
              so an alt-text correction may not cause a visual difference.
              The original uploaded file remains unchanged.
            </p>
          </section>

          {/* FIXED ISSUES */}

          <section className="space-y-4 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
            <h3 className="text-lg font-semibold text-white">
              Automatically Fixed Issues
            </h3>

            {fixedIssues.length === 0 ? (
              <p className="text-sm text-slate-400">
                No automatic fixes were applied.
              </p>
            ) : (
              fixedIssues.map((issue, index) => (
                <div
                  key={index}
                  className="rounded-lg border border-green-500/20 bg-green-500/5 p-3"
                >
                  <p className="text-sm text-green-300">
                    {typeof issue === "string"
                      ? issue
                      : issue.description || issue.message || issue.rule || JSON.stringify(issue)}
                  </p>
                </div>
              ))
            )}
          </section>

          {/* MANUAL ISSUES */}

          <section className="space-y-4 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
            <h3 className="text-lg font-semibold text-white">
              Issues Requiring Manual Review
            </h3>

            {manualIssues.length === 0 ? (
              <p className="text-sm text-green-300">
                No manual-review issues were returned.
              </p>
            ) : (
              manualIssues.map((issue, index) => (
                <div
                  key={index}
                  className="rounded-lg border border-yellow-500/20 bg-yellow-500/5 p-3"
                >
                  <p className="text-sm text-yellow-300">
                    {typeof issue === "string"
                      ? issue
                      : issue.description || issue.message || issue.rule || JSON.stringify(issue)}
                  </p>
                </div>
              ))
            )}
          </section>

          {/* CORRECTED HTML PREVIEW */}

          {autoFixResult.corrected_html && (
            <section className="space-y-4 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
              <h3 className="text-lg font-semibold text-white">
                Corrected HTML Preview
              </h3>

              <div className="overflow-hidden rounded-lg border border-slate-700 bg-white">
                <iframe
                  title="Corrected HTML Preview"
                  srcDoc={autoFixResult.corrected_html}
                  sandbox=""
                  className="h-[500px] w-full bg-white"
                />
              </div>
            </section>
          )}

          {/* DOWNLOADS */}

          <section className="space-y-4 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
            <h3 className="text-lg font-semibold text-white">Download Results</h3>

            <div className="flex flex-wrap gap-3">
              <button
                onClick={downloadOriginalHtml}
                className="rounded-lg border border-slate-600 px-4 py-2.5 text-sm text-slate-200"
              >
                Download Original HTML
              </button>

              <button
                onClick={downloadCorrectedHtml}
                className="rounded-lg bg-green-600 px-4 py-2.5 text-sm font-semibold text-white"
              >
                Download Corrected HTML
              </button>

              <button
                onClick={downloadImprovementReport}
                className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white"
              >
                Download Improvement Report (JSON)
              </button>
            </div>
          </section>

          {/* LIMITATIONS */}

          <section className="space-y-3 rounded-xl border border-yellow-500/20 bg-yellow-500/5 p-5">
            <h3 className="font-semibold text-yellow-300">Important</h3>
            <p className="text-sm text-slate-300">
              The score is an indicative project-specific score, not an
              official WCAG compliance rating. Automatic fixes are limited
              to changes that can be made safely. Manual accessibility
              testing is still necessary.
            </p>
            {autoFixResult.limitations?.map((item, index) => (
              <p key={index} className="text-sm text-slate-400">{item}</p>
            ))}
          </section>
        </>
      )}
    </div>
  );
}

