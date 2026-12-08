

import React, { useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export default function LiveIssuePreview({
  url,
  issue,
  onClose
}) {
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function locateIssue() {

    // Prevent multiple requests
    if (loading) return;

    setPreview(null);
    setError("");

    // Check URL
    if (!url) {
      setError("Website URL is missing. Please run the scan again.");
      return;
    }

    // Only use genuine axe-core rule IDs
    const ruleId = issue?.live_preview_rule_id;

    if (
      issue?.live_preview_supported !== true ||
      !ruleId
    ) {
      setError(
        "Live navigation is available only for issues detected by axe-core. Please select an axe-core issue."
      );
      return;
    }

    setLoading(true);

    try {

      const response = await fetch(
        `${API_URL}/live-issue-preview`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json"
          },

          body: JSON.stringify({
            url: url,
            rule_id: ruleId,
            node_index: 0
          })
        }
      );

      const responseText = await response.text();

      let data;

      try {
        data = JSON.parse(responseText);
      } catch {
        throw new Error(
          "The backend returned an invalid response. Check whether FastAPI is running."
        );
      }

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Unable to locate this issue."
        );
      }

      if (!data.success) {
        throw new Error(
          data.error ||
          "The affected element could not be located."
        );
      }

      if (!data.screenshot) {
        throw new Error(
          "The element was located, but no screenshot was returned."
        );
      }

      setPreview(data);

    } catch (err) {

      console.error("Live issue navigation error:", err);

      setError(
        err.message ||
        "Something went wrong while locating the element."
      );

    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="live-issue-preview">

      {/* HEADER */}

      <div className="preview-header">

        <div>
          <h2>Live Issue Navigation</h2>

          <p>
            Locate the affected element on the website.
          </p>
        </div>

        <button
          type="button"
          onClick={onClose}
        >
          Close
        </button>

      </div>

      {/* SELECTED ISSUE */}

      <div className="preview-issue">

        <h3>
          {issue?.id ||
            issue?.rule_id ||
            issue?.rule ||
            "Accessibility issue"}
        </h3>

        <p>
          {issue?.description ||
            issue?.problem ||
            issue?.message ||
            issue?.help ||
            "An accessibility issue was detected."}
        </p>

      </div>

      {/* LOCATE BUTTON */}

      <button
        type="button"
        onClick={(event) => {
          event.preventDefault();
          event.stopPropagation();
          locateIssue();
        }}
        disabled={loading}
      >
        {loading
          ? "Locating element..."
          : "Locate on Website"}
      </button>

      {/* LOADING MESSAGE */}

      {loading && (
        <div className="preview-loading">
          Connecting to the website and locating the affected element...
        </div>
      )}

      {/* ERROR MESSAGE */}

      {error && (
        <div
          className="preview-error"
          role="alert"
        >
          <strong>Unable to locate element</strong>
          <p>{error}</p>
        </div>
      )}

      {/* SUCCESS RESULT */}

      {preview && (

        <div className="preview-result">

          <h3>Highlighted Element</h3>

          <p>
            <strong>CSS Selector:</strong>
          </p>

          <pre>
            {preview.selector || "Not available"}
          </pre>

          <p>
            <strong>HTML Element:</strong>
          </p>

          <pre>
            {preview.html || "Not available"}
          </pre>

          <p>
            <strong>Why it failed:</strong>
          </p>

          <p>
            {preview.failure_summary || "No additional details available."}
          </p>

          <h3>Website Screenshot</h3>

          <img
            src={`data:image/png;base64,${preview.screenshot}`}
            alt="Website showing the highlighted accessibility issue"
            style={{
              width: "100%",
              maxWidth: "100%",
              border: "1px solid #999",
              borderRadius: "8px",
              display: "block"
            }}
          />

        </div>

      )}

    </div>
  );
}
