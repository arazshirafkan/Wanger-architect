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


test("paint calculator sends the backend's wall, ceiling and coverage contract", async ({ page }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  await page.getByRole("button", { name: /Calculators/ }).click();
  await page.getByRole("button", { name: /Paint quantity/ }).click();
  await page.getByLabel("Wall area (m²)").fill("30");
  await page.getByLabel("Ceiling area (m²)").fill("10");
  await page.getByLabel("Opening deductions (m²)").fill("2");
  await page.getByLabel("Coats").fill("2");
  await page.getByLabel("Coverage per litre (m²) *").fill("10");
  await page.getByLabel("Waste (%)").fill("10");
  await page.getByLabel("Container size (litres) *").fill("5");

  await page.route("**/api/v1/calculations/paint.quantity", async route => {
    const { inputs } = route.request().postDataJSON();
    expect(inputs).toMatchObject({
      wall_area: 30,
      ceiling_area: 10,
      opening_deductions: 2,
      coats: 2,
      coverage_m2_per_litre: 10,
      waste_percent: 10,
      container_litres: 5,
    });
    expect(inputs).not.toHaveProperty("area");
    expect(inputs).not.toHaveProperty("coverage_per_litre");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        tool: "paint.quantity",
        outputs: { required_paint: { value: 8.36, unit: "L" }, container_count: { value: 2, unit: "container" } },
        formulas: [{ id: "paint", description: "Litres = net surface area × coats / coverage rate; add explicit waste" }],
        steps: ["Net area = 38 m2", "Theoretical paint = 7.6 L", "With waste = 8.36 L"],
        assumptions: [],
        warnings: [],
        disclaimer: "Preliminary estimate only.",
      }),
    });
  });
  await page.getByRole("button", { name: "Calculate" }).click();
  await expect(page.getByText("8.36 L", { exact: true })).toBeVisible();
});

test("Persian calculator results localize output labels, formula, steps and disclaimer", async ({ page }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  await page.route("**/api/v1/auth/preferences", async route => {
    expect(route.request().postDataJSON()).toEqual({ preferred_language: "fa" });
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ id: "user-e2e", email: "architect@example.test", display_name: "Test Architect", preferred_language: "fa", role: "user" }),
    });
  });
  await page.getByRole("button", { name: "فارسی" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");

  await page.getByRole("button", { name: "محاسبات 13", exact: true }).click();
  await page.getByRole("button", { name: /مقدار رنگ/ }).click();
  await page.getByLabel("پوشش هر لیتر (مترمربع) *").fill("10");
  await page.getByLabel("حجم هر ظرف (لیتر) *").fill("5");

  await page.route("**/api/v1/calculations/paint.quantity", async route => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        tool: "paint.quantity",
        outputs: { required_paint: { value: 8.36, unit: "L" }, container_count: { value: 2, unit: "container" } },
        formulas: [{ id: "paint", description: "Litres = net surface area × coats / coverage rate; add explicit waste" }],
        steps: ["Net area = 38 m2", "Theoretical paint = 7.6 L", "With waste = 8.36 L"],
        assumptions: [],
        warnings: [],
        disclaimer: "Preliminary estimate only.",
      }),
    });
  });
  await page.getByRole("button", { name: "محاسبه" }).click();
  await expect(page.getByText("مقدار رنگ موردنیاز")).toBeVisible();
  await expect(page.getByText("لیتر رنگ = مساحت خالص سطح × تعداد دست ÷ پوشش هر لیتر؛ سپس درصد پرت اضافه می‌شود")).toBeVisible();
  await expect(page.getByText("مساحت خالص = 38 m2")).toBeVisible();
  await expect(page.getByText("این فقط یک برآورد اولیه است. الزامات پروژه را با متخصص واجد صلاحیت بررسی کنید.")).toBeVisible();
});
