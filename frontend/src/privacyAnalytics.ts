const CONSENT_KEY = "wanger:privacy-analytics-consent";
const SENT_KEY = "wanger:privacy-analytics-sent";
const allowed = new Set([
  "landing_view",
  "workspace_open",
  "calculators_open",
  "projects_open",
  "documents_open",
  "help_open",
]);

export function analyticsConsent(): boolean {
  try {
    return window.localStorage.getItem(CONSENT_KEY) === "yes";
  } catch {
    return false;
  }
}

export function setAnalyticsConsent(enabled: boolean): void {
  try {
    window.localStorage.setItem(CONSENT_KEY, enabled ? "yes" : "no");
    window.localStorage.removeItem(SENT_KEY);
  } catch {
    // Privacy controls fail closed when browser storage is unavailable.
  }
}

export function trackAggregatePage(event: string): void {
  if (!analyticsConsent() || !allowed.has(event)) return;
  const day = new Date().toISOString().slice(0, 10);
  const key = day + ":" + event;
  try {
    const sent = JSON.parse(window.localStorage.getItem(SENT_KEY) || "[]") as string[];
    if (sent.includes(key) || sent.length >= 30) return;
    sent.push(key);
    window.localStorage.setItem(SENT_KEY, JSON.stringify(sent));
  } catch {
    return;
  }
  void fetch("/api/v1/telemetry/events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    keepalive: true,
    body: JSON.stringify({ event }),
  }).catch(() => {
    // Analytics must never interrupt the product experience.
  });
}
