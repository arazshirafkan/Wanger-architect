const ALLOWED_METHODS = new Set(["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]);
const HOP_BY_HOP_HEADERS = [
  "connection",
  "content-length",
  "keep-alive",
  "proxy-authenticate",
  "proxy-authorization",
  "te",
  "trailer",
  "transfer-encoding",
  "upgrade",
  "host",
];
const EDGE_ONLY_HEADERS = [
  "cf-connecting-ip",
  "cf-ipcountry",
  "cf-ray",
  "cf-visitor",
  "forwarded",
  "x-forwarded-for",
  "x-real-ip",
];

function resolveApiOrigin(value) {
  if (typeof value !== "string" || value.length === 0) {
    throw new Error("API_ORIGIN is not configured");
  }
  const parsed = new URL(value);
  if (
    parsed.protocol !== "https:" ||
    parsed.username ||
    parsed.password ||
    parsed.pathname !== "/" ||
    parsed.search ||
    parsed.hash ||
    parsed.hostname === "localhost" ||
    parsed.hostname.endsWith(".localhost") ||
    parsed.hostname.endsWith(".local") ||
    parsed.hostname.endsWith(".internal") ||
    /^\d{1,3}(?:\.\d{1,3}){3}$/.test(parsed.hostname) ||
    parsed.hostname.startsWith("[")
  ) {
    throw new Error("API_ORIGIN must be an HTTPS origin without credentials or a path");
  }
  return parsed.origin;
}

function edgeHeaders() {
  return {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
  };
}

function errorResponse(status, code, message) {
  return new Response(JSON.stringify({ error: { code, message } }), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", ...edgeHeaders() },
  });
}

function hopByHopNames(headers) {
  const nominated = (headers.get("connection") || "")
    .split(",")
    .map((name) => name.trim().toLowerCase())
    .filter(Boolean);
  return new Set([...HOP_BY_HOP_HEADERS, ...nominated]);
}

function copyRequestHeaders(request, proxySecret) {
  const headers = new Headers(request.headers);
  const hopByHop = hopByHopNames(headers);
  for (const name of [...hopByHop, ...EDGE_ONLY_HEADERS]) {
    headers.delete(name);
  }
  // Never accept proxy credentials or client-IP claims supplied by the browser.
  headers.delete("x-wanger-proxy-key");
  headers.delete("x-wanger-client-ip");
  headers.set("X-Wanger-Proxy-Key", proxySecret);
  const clientIp = request.headers.get("CF-Connecting-IP");
  if (clientIp) headers.set("X-Wanger-Client-IP", clientIp);
  return headers;
}

function copyResponseHeaders(source) {
  const headers = new Headers();
  const hopByHop = hopByHopNames(source);
  for (const [name, value] of source.entries()) {
    if (name.toLowerCase() === "set-cookie") continue;
    if (hopByHop.has(name.toLowerCase())) continue;
    headers.append(name, value);
  }

  const cookieHeaders = source;
  if (typeof cookieHeaders.getSetCookie === "function") {
    for (const cookie of cookieHeaders.getSetCookie()) {
      headers.append("Set-Cookie", cookie);
    }
  } else if (typeof cookieHeaders.getAll === "function") {
    for (const cookie of cookieHeaders.getAll("Set-Cookie")) {
      headers.append("Set-Cookie", cookie);
    }
  } else if (source.has("set-cookie")) {
    // Never forward a combined Set-Cookie value: Expires attributes contain
    // commas, so splitting the header can corrupt cookie boundaries.
    throw new Error("Runtime cannot safely preserve multiple Set-Cookie headers");
  }

  headers.delete("location");

  for (const [name, value] of Object.entries(edgeHeaders())) {
    headers.set(name, value);
  }
  return headers;
}

export async function onRequest({ request, env }) {
  const incoming = new URL(request.url);
  if (!incoming.pathname.startsWith("/api/")) {
    return errorResponse(404, "not_found", "Not found");
  }
  if (!ALLOWED_METHODS.has(request.method)) {
    return errorResponse(405, "method_not_allowed", "Method not allowed");
  }

  let apiOrigin;
  try {
    apiOrigin = resolveApiOrigin(env?.API_ORIGIN);
  } catch {
    return errorResponse(503, "api_proxy_not_configured", "API proxy is not configured");
  }

  const proxySecret = env?.API_PROXY_SECRET;
  if (typeof proxySecret !== "string" || proxySecret.length < 32) {
    return errorResponse(503, "api_proxy_not_configured", "API proxy is not configured");
  }

  const upstreamUrl = new URL(incoming.pathname + incoming.search, apiOrigin);
  const init = {
    method: request.method,
    headers: copyRequestHeaders(request, proxySecret),
    redirect: "manual",
    cache: "no-store",
    signal: request.signal,
  };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = request.body;
  }

  let upstream;
  try {
    upstream = await fetch(upstreamUrl, init);
  } catch {
    return errorResponse(502, "api_upstream_unavailable", "API service is temporarily unavailable");
  }

  // The API contract does not use redirects. Do not expose the private
  // upstream hostname through a Location header.
  if (upstream.status >= 300 && upstream.status < 400) {
    return errorResponse(502, "unexpected_api_redirect", "API service returned an unexpected redirect");
  }

  let headers;
  try {
    headers = copyResponseHeaders(upstream.headers);
  } catch {
    return errorResponse(502, "api_cookie_forwarding_failed", "API response could not be forwarded safely");
  }

  const body = request.method === "HEAD" || [204, 205, 304].includes(upstream.status)
    ? null
    : upstream.body;
  return new Response(body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers,
  });
}
