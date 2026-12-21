import { readFile } from "node:fs/promises";
import { resolve } from "node:path";

const sourcePath = resolve("public/_headers");
const builtPath = resolve("dist/_headers");
const routeSourcePath = resolve("public/_routes.json");
const routeBuiltPath = resolve("dist/_routes.json");
const [source, built, routeSource, routeBuilt] = await Promise.all([
  readFile(sourcePath, "utf8"),
  readFile(builtPath, "utf8"),
  readFile(routeSourcePath, "utf8"),
  readFile(routeBuiltPath, "utf8"),
]);

if (source !== built) {
  throw new Error("The built _headers file does not match frontend/public/_headers.");
}
if (routeSource !== routeBuilt) {
  throw new Error("The built _routes.json does not match frontend/public/_routes.json.");
}
const routes = JSON.parse(routeSource);
if (
  routes.version !== 1 ||
  JSON.stringify(routes.include) !== JSON.stringify(["/api/*"]) ||
  !Array.isArray(routes.exclude) ||
  routes.exclude.length !== 0
) {
  throw new Error("Pages Functions must be limited to the /api/* route.");
}

const headerLine = source
  .split(/\r?\n/)
  .find((line) => line.trimStart().startsWith("Content-Security-Policy-Report-Only:"));

if (!headerLine) {
  throw new Error("A Content-Security-Policy-Report-Only header is required.");
}

const policy = headerLine.slice(headerLine.indexOf(":") + 1).trim();
const directives = new Map();

for (const part of policy.split(";")) {
  const tokens = part.trim().split(/\s+/).filter(Boolean);
  if (!tokens.length) continue;
  const [name, ...values] = tokens;
  if (directives.has(name)) {
    throw new Error(`Duplicate CSP directive: ${name}`);
  }
  directives.set(name, values);
}

const required = {
  "default-src": ["'self'"],
  "base-uri": ["'self'"],
  "object-src": ["'none'"],
  "script-src": [
    "'self'",
    "https://accounts.google.com/gsi/client",
    "https://telegram.org/js/telegram-web-app.js",
  ],
  "style-src": [
    "'self'",
    "https://accounts.google.com/gsi/style",
    "https://fonts.googleapis.com",
  ],
  "connect-src": ["'self'", "https://accounts.google.com/gsi/"],
  "frame-src": ["https://accounts.google.com/gsi/"],
  "frame-ancestors": ["'self'", "https://web.telegram.org"],
};

for (const [name, expectedValues] of Object.entries(required)) {
  const actual = directives.get(name);
  if (!actual || expectedValues.some((value) => !actual.includes(value))) {
    throw new Error(`CSP directive ${name} is missing required source(s).`);
  }
}

if (policy.includes("*") || /'unsafe-(?:inline|eval)'/.test(policy)) {
  throw new Error("CSP must not contain wildcard sources or unsafe-inline/unsafe-eval.");
}

if (/^\s*Content-Security-Policy:/m.test(source)) {
  throw new Error("CSP must remain Report-Only until provider acceptance is complete.");
}

console.log("CSP Report-Only headers and the /api/* Pages Functions route manifest passed build checks.");
