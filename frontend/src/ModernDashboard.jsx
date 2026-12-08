

import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  LineChart,
  Line,
} from "recharts";

const COLORS = {
  Critical: "#EF4444",
  Serious: "#F97316",
  Moderate: "#EAB308",
  Minor: "#10B981",
};

const Panel = ({ title, subtitle, children, className = "" }) => (
  <section
    className={`rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md ${className}`}
  >
    <div>
      <h3 className="text-base font-bold text-slate-800">{title}</h3>
      {subtitle && (
        <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
      )}
    </div>
    <div className="mt-5">{children}</div>
  </section>
);

const StatCard = ({ title, value, description, icon, gradient }) => (
  <div
    className={`relative overflow-hidden rounded-2xl p-5 text-white shadow-lg transition duration-300 hover:-translate-y-1 hover:shadow-xl ${gradient}`}
  >
    <div className="absolute -right-5 -top-7 h-28 w-28 rounded-full bg-white/10" />
    <div className="relative flex items-center justify-between">
      <div>
        <p className="text-sm font-medium text-white/80">{title}</p>
        <p className="mt-3 text-3xl font-extrabold">{value}</p>
        <p className="mt-2 text-xs text-white/75">{description}</p>
      </div>
      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-white/20 text-2xl">
        {icon}
      </div>
    </div>
  </div>
);

export default function ModernDashboard({
  url,
  setUrl,
  scanWebsite,
  loading,
  score,
  severityCounts = {},
  issues = [],
  history = [],
  result,
  downloadPdf,
  setPage,
  viewScan,
}) {
  // Safely normalize the current score.
  const numericScore =
    score === null || score === undefined || score === ""
      ? null
      : Number(score);

  const validScore =
    numericScore !== null && Number.isFinite(numericScore)
      ? Math.max(0, Math.min(100, numericScore))
      : null;

  const scoreStatus =
    result?.score_status ||
    result?.status ||
    (validScore === null
      ? "Not Scanned"
      : validScore >= 90
      ? "Good"
      : validScore >= 75
      ? "Needs Improvement"
      : validScore >= 50
      ? "Poor"
      : "Critical");

  const scoreColor =
    validScore === null
      ? "text-slate-400"
      : validScore >= 90
      ? "text-emerald-600"
      : validScore >= 75
      ? "text-yellow-600"
      : validScore >= 50
      ? "text-orange-600"
      : "text-red-600";

  // Safely calculate statistics from saved scan history.
  const historyScores = history
    .map((item) => Number(item.score ?? item.accessibility_score))
    .filter(
      (value) =>
        Number.isFinite(value) && value >= 0 && value <= 100
    );

  const averageScore =
    historyScores.length > 0
      ? Math.round(
          historyScores.reduce((sum, value) => sum + value, 0) /
            historyScores.length
        )
      : 0;

  const websitesNeedingImprovement = history.filter((item) => {
    const value = Number(item.score ?? item.accessibility_score);

    return (
      Number.isFinite(value) &&
      value >= 0 &&
      value < 75
    );
  }).length;

  const totalHistoryIssues = history.reduce((sum, item) => {
    const count = Number(item.total_issues);

    return sum + (
      Number.isFinite(count) && count > 0 ? count : 0
    );
  }, 0);

  const totalRules =
    result?.total_rules ?? result?.total_issues ?? issues.length;

  const affectedElements = result?.affected_elements ?? 0;

  // Severity statistics.
  const severityData = [
    {
      name: "Critical",
      value: Number(severityCounts.critical || 0),
    },
    {
      name: "Serious",
      value: Number(severityCounts.serious || 0),
    },
    {
      name: "Moderate",
      value: Number(severityCounts.moderate || 0),
    },
    {
      name: "Minor",
      value: Number(severityCounts.minor || 0),
    },
  ];

  const pieData = severityData.filter(
    (item) => item.value > 0
  );

  const maximumSeverity = Math.max(
    ...severityData.map((item) => item.value),
    1
  );

  // Calculate the most common issues.
  const issueMap = {};

  issues.forEach((issue) => {
    const name =
      issue.id ||
      issue.rule_id ||
      issue.rule ||
      issue.type ||
      issue.title ||
      "Other";

    const count =
      Array.isArray(issue.nodes) && issue.nodes.length > 0
        ? issue.nodes.length
        : Math.max(
            1,
            Number(issue.affected_count ?? issue.count ?? 1) || 1
          );

    issueMap[name] = (issueMap[name] || 0) + count;
  });

  const commonIssues = Object.entries(issueMap)
    .map(([name, count]) => ({
      name:
        name.length > 22
          ? name.slice(0, 22) + "..."
          : name,
      count,
    }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 5);

  // Prepare scan history chart.
  const scoreHistory = [...history]
    .slice(0, 8)
    .reverse()
    .map((item, index) => {
      let website = item.url || `Scan ${index + 1}`;

      try {
        website = new URL(website).hostname.replace("www.", "");
      } catch {
        // Keep the original value if URL is invalid.
      }

      const value = Number(
        item.score ?? item.accessibility_score
      );

      return {
        website:
          website.length > 16
            ? website.slice(0, 16) + "..."
            : website,
        score:
          Number.isFinite(value) && value >= 0 && value <= 100
            ? value
            : null,
      };
    })
    .filter((item) => item.score !== null);

  const tooltipStyle = {
    backgroundColor: "#FFFFFF",
    border: "1px solid #E2E8F0",
    borderRadius: "12px",
    color: "#334155",
    boxShadow: "0 4px 15px rgba(0,0,0,0.08)",
  };

  const formatDate = (date) => {
    if (!date) return "Date unavailable";

    const parsed = new Date(date);

    if (Number.isNaN(parsed.getTime())) {
      return "Date unavailable";
    }

    return parsed.toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  };

  const getStatus = (value) => {
    const number = Number(value);

    if (
      !Number.isFinite(number) ||
      number < 0 ||
      number > 100
    ) {
      return "Unknown";
    }

    if (number >= 90) return "Good";
    if (number >= 75) return "Needs Improvement";
    if (number >= 50) return "Poor";

    return "Critical";
  };

  const getStatusStyle = (value) => {
    const number = Number(value);

    if (
      !Number.isFinite(number) ||
      number < 0 ||
      number > 100
    ) {
      return "bg-slate-100 text-slate-600";
    }

    if (number >= 90) {
      return "bg-emerald-100 text-emerald-700";
    }

    if (number >= 75) {
      return "bg-yellow-100 text-yellow-700";
    }

    if (number >= 50) {
      return "bg-orange-100 text-orange-700";
    }

    return "bg-red-100 text-red-700";
  };

  return (
    <div className="w-full min-w-0 rounded-2xl bg-slate-100 p-4 sm:p-6 lg:p-8">

      {/* TOP HEADER */}
      <header className="mb-7 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-violet-600">
            Overview
          </p>

          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
            Dashboard
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Monitor website accessibility and track scan performance.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-600 shadow-sm">
          <span className="mr-2 inline-block h-2 w-2 rounded-full bg-emerald-500" />
          Workspace Active
        </div>
      </header>

      {/* WELCOME BANNER */}
      <section className="relative mb-7 overflow-hidden rounded-3xl bg-gradient-to-r from-violet-700 via-indigo-600 to-blue-600 p-6 text-white shadow-xl md:p-8">
        <div className="pointer-events-none absolute -right-10 -top-20 h-64 w-64 rounded-full bg-white/10 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 right-1/3 h-56 w-56 rounded-full bg-cyan-300/20 blur-3xl" />

        <div className="relative max-w-2xl">
          <p className="text-sm font-semibold text-indigo-100">
            DIGITAL ACCESSIBILITY EVALUATOR
          </p>

          <h2 className="mt-3 text-2xl font-extrabold leading-tight sm:text-3xl">
            Make the web accessible for everyone.
          </h2>

          <p className="mt-3 text-sm leading-6 text-indigo-100">
            Scan websites, discover accessibility barriers and get insights
            to improve your digital experiences.
          </p>
        </div>

        {/* WEBSITE SCANNER */}
        <div
          id="website-scanner"
          className="relative mt-7 flex flex-col gap-3 rounded-2xl border border-white/20 bg-white/10 p-3 backdrop-blur-md sm:flex-row"
        >
          <input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !loading) {
                scanWebsite();
              }
            }}
            placeholder="Enter website URL to analyze..."
            aria-label="Website URL"
            className="min-w-0 flex-1 rounded-xl border border-white/20 bg-white px-4 py-3 text-sm text-slate-800 outline-none placeholder:text-slate-400 focus:ring-2 focus:ring-cyan-300"
          />

          <button
            onClick={scanWebsite}
            disabled={loading || !url?.trim()}
            className="rounded-xl bg-white px-7 py-3 text-sm font-bold text-indigo-700 shadow-lg transition hover:bg-cyan-50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Scanning..." : "Scan Website →"}
          </button>
        </div>

        {result && (
          <p className="relative mt-3 break-all text-xs text-indigo-100">
            Latest scanned website: {result.url || url}
          </p>
        )}
      </section>

      {/* LOADING STATE */}
      {loading && (
        <div className="mb-6 rounded-2xl border border-indigo-100 bg-white p-8 text-center shadow-sm">
          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-indigo-100 border-t-indigo-600" />

          <p className="mt-4 font-bold text-slate-700">
            Analyzing website...
          </p>

          <p className="mt-1 text-sm text-slate-400">
            Please wait while accessibility checks are running.
          </p>
        </div>
      )}

      {/* ANALYTICS OVERVIEW */}
      <section className="mb-7">
        <div className="mb-4">
          <h2 className="text-lg font-extrabold text-slate-800">
            Analytics Overview
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Summary of your website accessibility scans.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Total Scans"
            value={history.length}
            description="Saved website scans"
            icon="◷"
            gradient="bg-gradient-to-br from-violet-600 to-purple-700"
          />

          <StatCard
            title="Average Score"
            value={
              historyScores.length
                ? `${averageScore}/100`
                : "N/A"
            }
            description="Across saved scans"
            icon="◈"
            gradient="bg-gradient-to-br from-blue-600 to-indigo-700"
          />

          <StatCard
            title="Total Issues"
            value={totalHistoryIssues}
            description="Issues in saved scan history"
            icon="⚠"
            gradient="bg-gradient-to-br from-orange-500 to-rose-600"
          />

          <StatCard
            title="Need Improvement"
            value={websitesNeedingImprovement}
            description="Saved scans below 75"
            icon="◎"
            gradient="bg-gradient-to-br from-emerald-500 to-teal-600"
          />
        </div>
      </section>

      {/* LATEST SCAN SUMMARY */}
      <section className="mb-7">
        <div className="mb-4">
          <h2 className="text-lg font-extrabold text-slate-800">
            Latest Scan Summary
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Results from your most recent website scan.
          </p>
        </div>

        {result ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-2xl border border-violet-100 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-slate-500">
                Accessibility Score
              </p>

              <p className={`mt-3 text-3xl font-extrabold ${scoreColor}`}>
                {validScore ?? "N/A"}

                <span className="text-sm font-semibold text-slate-400">
                  {validScore !== null ? "/100" : ""}
                </span>
              </p>
            </div>

            <div className="rounded-2xl border border-blue-100 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-slate-500">
                Total Rules
              </p>

              <p className="mt-3 text-3xl font-extrabold text-blue-600">
                {totalRules}
              </p>
            </div>

            <div className="rounded-2xl border border-orange-100 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-slate-500">
                Affected Elements
              </p>

              <p className="mt-3 text-3xl font-extrabold text-orange-600">
                {affectedElements}
              </p>
            </div>

            <div className="rounded-2xl border border-rose-100 bg-white p-5 shadow-sm">
              <p className="text-sm font-medium text-slate-500">
                Detected Issues
              </p>

              <p className="mt-3 text-3xl font-extrabold text-rose-600">
                {issues.length}
              </p>
            </div>
          </div>
        ) : (
          <div className="rounded-2xl border border-dashed border-indigo-200 bg-white p-8 text-center">
            <div className="text-4xl">♿</div>

            <h3 className="mt-3 font-bold text-slate-800">
              No recent scan available
            </h3>

            <p className="mt-2 text-sm text-slate-500">
              Enter a website URL above to view its accessibility results.
            </p>
          </div>
        )}
      </section>

      {/* SCORE AND SEVERITY */}
      {result && (
        <>
          <section className="mb-7 grid grid-cols-1 gap-5 lg:grid-cols-3">
            <Panel
              title="Accessibility Score"
              subtitle="Automated screening result"
              className="lg:col-span-1"
            >
              <div className="flex flex-col items-center py-3">
                <div
                  className="relative flex h-40 w-40 items-center justify-center rounded-full"
                  style={{
                    background: `conic-gradient(#6366F1 ${
                      validScore ?? 0
                    }%, #EDE9FE 0)`,
                  }}
                >
                  <div className="flex h-32 w-32 flex-col items-center justify-center rounded-full bg-white">
                    <span className={`text-4xl font-extrabold ${scoreColor}`}>
                      {validScore ?? "N/A"}
                    </span>

                    <span className="text-xs text-slate-400">
                      out of 100
                    </span>
                  </div>
                </div>

                <span
                  className={`mt-4 rounded-full bg-slate-100 px-4 py-2 text-sm font-bold ${scoreColor}`}
                >
                  {scoreStatus}
                </span>
              </div>
            </Panel>

            <Panel
              title="Issue Severity"
              subtitle="Issues grouped by severity level"
              className="lg:col-span-2"
            >
              <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
                {severityData.map((item) => (
                  <div
                    key={item.name}
                    className="rounded-xl border border-slate-100 bg-slate-50 p-4"
                  >
                    <div className="flex items-center gap-2">
                      <span
                        className="h-3 w-3 rounded-full"
                        style={{
                          backgroundColor: COLORS[item.name],
                        }}
                      />

                      <p className="text-sm font-medium text-slate-500">
                        {item.name}
                      </p>
                    </div>

                    <p
                      className="mt-3 text-3xl font-extrabold"
                      style={{ color: COLORS[item.name] }}
                    >
                      {item.value}
                    </p>

                    <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-200">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${
                            (item.value / maximumSeverity) * 100
                          }%`,
                          backgroundColor: COLORS[item.name],
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </Panel>
          </section>

          {/* CHARTS */}
          <section className="mb-7 grid grid-cols-1 gap-5 xl:grid-cols-2">
            <Panel
              title="Severity Distribution"
              subtitle="Breakdown of detected accessibility issues"
            >
              {pieData.length > 0 ? (
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie
                      data={pieData}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={65}
                      outerRadius={100}
                      paddingAngle={4}
                    >
                      {pieData.map((item) => (
                        <Cell
                          key={item.name}
                          fill={COLORS[item.name]}
                        />
                      ))}
                    </Pie>

                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-[280px] items-center justify-center text-sm text-slate-400">
                  No severity data available
                </div>
              )}
            </Panel>

            <Panel
              title="Most Common Issues"
              subtitle="Frequently affected accessibility rules"
            >
              {commonIssues.length > 0 ? (
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart
                    data={commonIssues}
                    layout="vertical"
                    margin={{ left: 5, right: 15 }}
                  >
                    <CartesianGrid
                      strokeDasharray="3 3"
                      stroke="#E2E8F0"
                    />

                    <XAxis
                      type="number"
                      allowDecimals={false}
                      stroke="#94A3B8"
                    />

                    <YAxis
                      type="category"
                      dataKey="name"
                      width={120}
                      tick={{ fontSize: 10 }}
                      stroke="#94A3B8"
                    />

                    <Tooltip contentStyle={tooltipStyle} />

                    <Bar
                      dataKey="count"
                      fill="#8B5CF6"
                      radius={[0, 8, 8, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-[280px] items-center justify-center text-sm text-slate-400">
                  No issue data available
                </div>
              )}
            </Panel>
          </section>
        </>
      )}

      {/* SCAN HISTORY GRAPH */}
      <section className="mb-7">
        <Panel
          title="Accessibility Performance"
          subtitle="Score comparison across previous website scans"
        >
          {scoreHistory.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <LineChart
                data={scoreHistory}
                margin={{ top: 10, right: 15, left: 0, bottom: 5 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#E2E8F0"
                />

                <XAxis
                  dataKey="website"
                  tick={{ fontSize: 11 }}
                  stroke="#94A3B8"
                />

                <YAxis
                  domain={[0, 100]}
                  stroke="#94A3B8"
                />

                <Tooltip contentStyle={tooltipStyle} />

                <Line
                  type="monotone"
                  dataKey="score"
                  stroke="#6366F1"
                  strokeWidth={3}
                  dot={{
                    r: 5,
                    fill: "#6366F1",
                    stroke: "#FFFFFF",
                    strokeWidth: 2,
                  }}
                  activeDot={{ r: 7 }}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-48 items-center justify-center text-center text-sm text-slate-400">
              Complete and save website scans to see performance trends.
            </div>
          )}
        </Panel>
      </section>

      {/* RECENT SCANS TABLE */}
      <section className="mb-7">
        <Panel
          title="Recent Scan Activity"
          subtitle="Your latest saved website accessibility scans"
        >
          {history.length > 0 ? (
            <>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[750px] text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                      <th className="px-4 py-3 font-semibold">
                        Website
                      </th>

                      <th className="px-4 py-3 font-semibold">
                        Date
                      </th>

                      <th className="px-4 py-3 font-semibold">
                        Score
                      </th>

                      <th className="px-4 py-3 font-semibold">
                        Status
                      </th>

                      <th className="px-4 py-3 font-semibold">
                        Issues
                      </th>

                      <th className="px-4 py-3 font-semibold">
                        Action
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {history.slice(0, 5).map((item, index) => {
                      const itemScore = Number(
                        item.score ?? item.accessibility_score
                      );

                      const validItemScore =
                        Number.isFinite(itemScore) &&
                        itemScore >= 0 &&
                        itemScore <= 100;

                      return (
                        <tr
                          key={item.id ?? index}
                          className="border-b border-slate-100 transition hover:bg-slate-50"
                        >
                          <td className="max-w-[250px] px-4 py-4">
                            <p className="truncate font-semibold text-slate-700">
                              {item.url || "Unknown website"}
                            </p>
                          </td>

                          <td className="px-4 py-4 text-slate-500">
                            {formatDate(
                              item.created_at || item.date
                            )}
                          </td>

                          <td className="px-4 py-4 font-bold text-slate-800">
                            {validItemScore
                              ? `${itemScore}/100`
                              : "N/A"}
                          </td>

                          <td className="px-4 py-4">
                            <span
                              className={`rounded-full px-3 py-1 text-xs font-semibold ${getStatusStyle(
                                itemScore
                              )}`}
                            >
                              {getStatus(itemScore)}
                            </span>
                          </td>

                          <td className="px-4 py-4 font-semibold text-slate-600">
                            {item.total_issues ?? 0}
                          </td>

                          <td className="px-4 py-4">
                            <button
                              onClick={() => {
                                if (viewScan && item.id != null) {
                                  viewScan(item.id);
                                } else {
                                  setPage("history");
                                }
                              }}
                              className="whitespace-nowrap rounded-lg bg-violet-50 px-3 py-2 text-xs font-bold text-violet-700 transition hover:bg-violet-100"
                            >
                              View Results →
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="mt-4 flex justify-end">
                <button
                  onClick={() => setPage("history")}
                  className="rounded-xl bg-violet-50 px-5 py-2.5 text-sm font-bold text-violet-700 transition hover:bg-violet-100"
                >
                  View All Scans →
                </button>
              </div>
            </>
          ) : (
            <div className="py-10 text-center">
              <div className="text-4xl">◷</div>

              <p className="mt-3 font-bold text-slate-700">
                No scan history yet
              </p>

              <p className="mt-2 text-sm text-slate-500">
                Your saved website scans will appear here.
              </p>
            </div>
          )}
        </Panel>
      </section>

      {/* QUICK ACCESS */}
      <section className="mb-7">
        <div className="mb-4">
          <h2 className="text-lg font-extrabold text-slate-800">
            Quick Access
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Navigate to other project features.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <button
            onClick={() => setPage("compare")}
            className="rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:-translate-y-1 hover:border-violet-300 hover:shadow-lg"
          >
            <span className="text-2xl">⚖️</span>

            <h3 className="mt-3 font-bold text-slate-800">
              Compare Scans
            </h3>

            <p className="mt-2 text-xs leading-5 text-slate-500">
              Compare accessibility results between websites.
            </p>
          </button>

          <button
            onClick={() => setPage("history")}
            className="rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:-translate-y-1 hover:border-blue-300 hover:shadow-lg"
          >
            <span className="text-2xl">📊</span>

            <h3 className="mt-3 font-bold text-slate-800">
              Scan History
            </h3>

            <p className="mt-2 text-xs leading-5 text-slate-500">
              View and manage previously scanned websites.
            </p>
          </button>

          <button
            onClick={() => setPage("issues")}
            className="rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:-translate-y-1 hover:border-orange-300 hover:shadow-lg"
          >
            <span className="text-2xl">⚠️</span>

            <h3 className="mt-3 font-bold text-slate-800">
              Recommendations
            </h3>

            <p className="mt-2 text-xs leading-5 text-slate-500">
              Explore detected issues and suggested fixes.
            </p>
          </button>

          <button
            onClick={() => setPage("browserScan")}
            className="rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:-translate-y-1 hover:border-emerald-300 hover:shadow-lg"
          >
            <span className="text-2xl">📄</span>

            <h3 className="mt-3 font-bold text-slate-800">
              HTML Scanner
            </h3>

            <p className="mt-2 text-xs leading-5 text-slate-500">
              Upload an HTML file for accessibility analysis.
            </p>
          </button>
        </div>
      </section>

      {/* REPORT ACTIONS */}
      {result && (
        <div className="mb-2 flex flex-wrap gap-3">
          <button
            onClick={() => setPage("issues")}
            className="rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-6 py-3 text-sm font-bold text-white shadow-md transition hover:shadow-lg"
          >
            View Issues & Recommendations →
          </button>

          <button
            onClick={downloadPdf}
            className="rounded-xl border border-indigo-200 bg-white px-6 py-3 text-sm font-bold text-indigo-700 transition hover:bg-indigo-50"
          >
            ↓ Download PDF Report
          </button>
        </div>
      )}
    </div>
  );
}
