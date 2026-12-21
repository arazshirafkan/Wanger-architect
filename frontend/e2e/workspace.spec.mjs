import { test, expect } from "@playwright/test";

async function installMockProviders(page) {
  await page.route("https://accounts.google.com/**", route => route.abort());
  await page.route("https://telegram.org/**", route => route.abort());
  await page.addInitScript(() => {
    window.__wangerGoogleCallback = undefined;
    window.google = {
      accounts: {
        id: {
          initialize: config => { window.__wangerGoogleCallback = config.callback; },
          renderButton: element => {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = "Mock Google";
            button.addEventListener("click", () => window.__wangerGoogleCallback?.({ credential: "mock-google-id-token" }));
            element.appendChild(button);
          },
        },
      },
    };
  });
  await page.route("**/api/v1/auth/csrf", route => route.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ detail: "No session" }) }));
  await page.route("**/api/v1/auth/google/challenge", route => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ nonce: "e2e-nonce" }) }));
  await page.route("**/api/v1/auth/google", async route => {
    const body = route.request().postDataJSON();
    expect(body.id_token).toBe("mock-google-id-token");
    expect(body.nonce).toBe("e2e-nonce");
    expect(body.channel).toBe("browser");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        access_token: "mock-access-token",
        refresh_token: null,
        user: { id: "user-e2e", email: "architect@example.test", display_name: "Test Architect", preferred_language: "en", role: "user" },
      }),
    });
  });
}

test("browser user is gated by sign-in and can run a calculator", async ({ page }) => {
  await installMockProviders(page);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Your workspace starts here." })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toHaveCount(0);

  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  await page.getByRole("button", { name: /Calculators/ }).click();
  await page.getByRole("button", { name: /Rectangle area/ }).click();
  await page.getByLabel("Width *").fill("4");
  await page.getByLabel("Height *").fill("3");

  await page.route("**/api/v1/calculations/area.rectangle", async route => {
    expect(route.request().headers()["authorization"]).toBe("Bearer mock-access-token");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        tool: "area.rectangle",
        outputs: { area: { value: 12, unit: "m²" } },
        formulas: [{ id: "rectangle_area", description: "Area = width × height" }],
        steps: ["4 × 3 = 12"],
        assumptions: [],
        warnings: [],
        disclaimer: "Preliminary estimate only.",
      }),
    });
  });
  await page.getByRole("button", { name: "Calculate" }).click();
  await expect(page.getByText("12 m²")).toBeVisible();
});

test("language switch changes the unauthenticated shell to Persian RTL", async ({ page }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "فارسی" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await expect(page.getByRole("heading", { name: "به وانگر خوش آمدی" })).toBeVisible();
});
