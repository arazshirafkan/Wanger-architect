import test from "node:test";
import assert from "node:assert/strict";
import { onRequest } from "../functions/api/[[path]].js";

const API_ORIGIN = "https://wanger-api.example.onrender.com";
const API_PROXY_SECRET = "test-proxy-secret-".padEnd(48, "x");

function makeEnv() {
  return { API_ORIGIN, API_PROXY_SECRET };
}

function makeRequest(path = "/api/v1/auth/refresh", options = {}) {
  return new Request("https://wanger-web.pages.dev" + path, options);
}

test("forwards the API path, query, body, cookies and CSRF proof", async () => {
  const originalFetch = globalThis.fetch;
  let receivedUrl;
  let receivedInit;
  globalThis.fetch = async (url, init) => {
    receivedUrl = String(url);
    receivedInit = init;
    const headers = new Headers();
    headers.append("Set-Cookie", "wanger_refresh=rotated; Path=/api/v1/auth/refresh; HttpOnly; Secure; SameSite=Lax");
    headers.append("Set-Cookie", "wanger_csrf=next-proof; Path=/api/v1/auth; Secure; SameSite=Strict");
    headers.set("Content-Type", "application/json");
    headers.set("Location", API_ORIGIN + "/internal-only");
    return new Response(JSON.stringify({ ok: true }), { status: 200, headers });
  };

  try {
    const request = makeRequest("/api/v1/auth/refresh?source=browser", {
      method: "POST",
      headers: {
        Cookie: "wanger_refresh=old; wanger_csrf=csrf-proof",
        "X-CSRF-Token": "csrf-proof",
        Authorization: "Bearer access-token",
        "Content-Type": "application/json",
        Origin: "https://wanger-web.pages.dev",
        "X-Request-ID": "request-123",
        "X-Wanger-AI-Maintenance-Key": "scheduler-secret-test-value",
        "CF-Connecting-IP": "198.51.100.27",
        "X-Wanger-Proxy-Key": "attacker-value",
        "X-Wanger-Client-IP": "203.0.113.99",
        Connection: "keep-alive, X-Internal-Hop",
        "X-Internal-Hop": "must-not-forward",
        "Content-Encoding": "gzip",
      },
      body: JSON.stringify({ reason: "test" }),
    });
    const response = await onRequest({ request, env: makeEnv() });

    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), { ok: true });
    assert.equal(receivedUrl, API_ORIGIN + "/api/v1/auth/refresh?source=browser");
    assert.equal(receivedInit.method, "POST");
    assert.equal(receivedInit.signal, request.signal);
    assert.equal(receivedInit.headers.get("cookie"), "wanger_refresh=old; wanger_csrf=csrf-proof");
    assert.equal(receivedInit.headers.get("x-csrf-token"), "csrf-proof");
    assert.equal(receivedInit.headers.get("authorization"), "Bearer access-token");
    assert.equal(receivedInit.headers.get("origin"), "https://wanger-web.pages.dev");
    assert.equal(receivedInit.headers.get("x-request-id"), "request-123");
    assert.equal(
      receivedInit.headers.get("x-wanger-ai-maintenance-key"),
      "scheduler-secret-test-value",
    );
    assert.equal(receivedInit.headers.get("x-wanger-proxy-key"), API_PROXY_SECRET);
    assert.equal(receivedInit.headers.get("x-wanger-client-ip"), "198.51.100.27");
    assert.equal(receivedInit.headers.has("host"), false);
    assert.equal(receivedInit.headers.has("x-forwarded-for"), false);
    assert.equal(receivedInit.headers.has("connection"), false);
    assert.equal(receivedInit.headers.has("x-internal-hop"), false);
    assert.equal(receivedInit.headers.get("content-encoding"), "gzip");
    assert.deepEqual(await new Response(receivedInit.body).json(), { reason: "test" });

    assert.deepEqual(response.headers.getSetCookie(), [
      "wanger_refresh=rotated; Path=/api/v1/auth/refresh; HttpOnly; Secure; SameSite=Lax",
      "wanger_csrf=next-proof; Path=/api/v1/auth; Secure; SameSite=Strict",
    ]);
    assert.equal(response.headers.get("cache-control"), "no-store");
    assert.equal(response.headers.get("x-content-type-options"), "nosniff");
    assert.equal(response.headers.has("location"), false);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("rejects a missing or weak proxy secret without making a network request", async () => {
  const originalFetch = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; throw new Error("must not run"); };
  try {
    for (const API_PROXY_SECRET of [undefined, "short"]) {
      const response = await onRequest({ request: makeRequest(), env: { API_ORIGIN, API_PROXY_SECRET } });
      assert.equal(response.status, 503);
      assert.equal((await response.json()).error.code, "api_proxy_not_configured");
    }
    assert.equal(calls, 0);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("rejects a missing or non-HTTPS upstream without making a network request", async () => {
  const originalFetch = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; throw new Error("must not run"); };
  try {
    for (const API_ORIGIN of [
      undefined,
      "http://localhost:8000",
      "https://localhost",
      "https://api.localhost",
      "https://database.internal",
      "https://127.0.0.1",
      "https://[::1]",
      "https://user:pass@example.com",
      "https://example.com/api",
    ]) {
      const response = await onRequest({ request: makeRequest(), env: { API_ORIGIN, API_PROXY_SECRET } });
      assert.equal(response.status, 503);
      assert.equal((await response.json()).error.code, "api_proxy_not_configured");
    }
    assert.equal(calls, 0);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("does not proxy paths outside the API namespace", async () => {
  const originalFetch = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; throw new Error("must not run"); };
  try {
    const response = await onRequest({
      request: makeRequest("/private/health"),
      env: makeEnv(),
    });
    assert.equal(response.status, 404);
    assert.equal(calls, 0);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("rejects unsupported methods", async () => {
  const originalFetch = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; throw new Error("must not run"); };
  try {
    const response = await onRequest({
      request: makeRequest("/api/v1/auth/refresh", { method: "BREW" }),
      env: makeEnv(),
    });
    assert.equal(response.status, 405);
    assert.equal(calls, 0);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("returns a generic 502 when the upstream is unavailable", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => { throw new Error("private upstream detail"); };
  try {
    const response = await onRequest({ request: makeRequest(), env: makeEnv() });
    assert.equal(response.status, 502);
    assert.equal((await response.json()).error.code, "api_upstream_unavailable");
    assert.equal(response.headers.get("cache-control"), "no-store");
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("does not expose unexpected upstream redirects", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => new Response(null, {
    status: 307,
    headers: { Location: API_ORIGIN + "/login" },
  });
  try {
    const response = await onRequest({ request: makeRequest(), env: makeEnv() });
    assert.equal(response.status, 502);
    assert.equal(response.headers.has("location"), false);
    assert.equal((await response.json()).error.code, "unexpected_api_redirect");
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("forwards successful empty responses without inventing a body", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => new Response(null, { status: 204 });
  try {
    const response = await onRequest({
      request: makeRequest("/api/v1/auth/logout", { method: "POST" }),
      env: makeEnv(),
    });
    assert.equal(response.status, 204);
    assert.equal(await response.text(), "");
  } finally {
    globalThis.fetch = originalFetch;
  }
});
