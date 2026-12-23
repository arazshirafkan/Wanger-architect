import http from "k6/http";
import { check } from "k6";

const baseUrl = __ENV.BASE_URL || "";
const confirmation = __ENV.CONFIRM_STAGING_LOAD_TEST || "";
const host = (() => {
  try {
    return new URL(baseUrl).hostname.toLowerCase();
  } catch {
    return "";
  }
})();
const localSimulation =
  __ENV.ALLOW_LOCAL_SIMULATION === "true" &&
  ["127.0.0.1", "localhost"].includes(host) &&
  confirmation === "I_APPROVE_LOCAL_SIMULATION";
const realStaging =
  baseUrl.startsWith("https://") &&
  host.includes("staging") &&
  confirmation === "I_APPROVE_STAGING_LOAD_TEST";

if (!localSimulation && !realStaging) {
  throw new Error(
    "Use an HTTPS staging hostname and explicit approval, or the CI-only local simulation flag."
  );
}

export const options = localSimulation
  ? {
      scenarios: {
        local_simulation: {
          executor: "ramping-vus",
          startVUs: 1,
          stages: [
            { duration: "2s", target: 2 },
            { duration: "2s", target: 0 },
          ],
        },
      },
      thresholds: {
        http_req_failed: ["rate<0.01"],
        http_req_duration: ["p(95)<1500"],
      },
    }
  : {
      scenarios: {
        staging_smoke: {
          executor: "ramping-vus",
          startVUs: 1,
          stages: [
            { duration: "30s", target: 3 },
            { duration: "60s", target: 5 },
            { duration: "30s", target: 0 },
          ],
          gracefulRampDown: "10s",
        },
      },
      thresholds: {
        http_req_failed: ["rate<0.01"],
        http_req_duration: ["p(95)<1500"],
      },
    };

export default function () {
  for (const path of ["/api/v1/health", "/api/v1/ready"]) {
    const response = http.get(baseUrl.replace(/\/$/, "") + path, {
      headers: { Accept: "application/json" },
      tags: { endpoint: path },
      timeout: "10s",
    });
    check(response, {
      [`${path} returns HTTP 200`]: (result) => result.status === 200,
    });
  }
}
