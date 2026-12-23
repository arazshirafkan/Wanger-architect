import { test, expect } from "@playwright/test";

async function installMockProviders(page, options = {}) {
  const telegram = options.telegram ?? false;
  const initData = options.initData ?? "query_id=mock-query&user=%7B%22id%22%3A123456%7D&auth_date=1797870000&hash=mock-hash";
  await page.route("https://accounts.google.com/**", route => route.abort());
  await page.route("https://telegram.org/**", route => route.abort());
  await page.addInitScript(({ telegram, initData }) => {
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
    if (telegram) {
      window.Telegram = { WebApp: { initData, ready: () => {}, expand: () => {} } };
    }
  }, { telegram, initData });
  await page.route("**/api/v1/auth/csrf", route => route.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ detail: "No session" }) }));
  await page.route("**/api/v1/auth/google/challenge", route => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ nonce: "e2e-nonce" }) }));
  await page.route("**/api/v1/auth/google", async route => {
    const body = route.request().postDataJSON();
    expect(body.id_token).toBe("mock-google-id-token");
    expect(body.nonce).toBe("e2e-nonce");
    expect(body.channel).toBe(telegram ? "telegram_mini_app" : "browser");
    if (telegram) expect(body.init_data).toBe(initData);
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


test("Telegram Mini App login sends Google ID token and raw initData together", async ({ page }) => {
  const initData = "query_id=telegram-e2e&user=%7B%22id%22%3A123456%7D&auth_date=1797870000&hash=telegram-e2e-signature";
  await installMockProviders(page, { telegram: true, initData });
  await page.goto("/");
  await expect(page.getByText("TELEGRAM MINI APP")).toBeVisible();

  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();

  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();
  await expect(page.getByRole("button", { name: "AI Architect" })).toBeVisible();
});

test("Telegram Mini App refuses login when raw initData is unavailable", async ({ page }) => {
  await installMockProviders(page, { telegram: true, initData: "" });
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();

  await expect(page.getByText("Telegram authentication data is unavailable. Reopen this Mini App from the bot.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Mock Google" })).toHaveCount(0);
});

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

  await page.getByRole("button", { name: "محاسبات 17", exact: true }).click();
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

test("browser restores a session through the HttpOnly refresh cookie and CSRF proof", async ({ page, context }) => {
  await installMockProviders(page);
  await context.addCookies([
    { name: "wanger_refresh", value: "opaque-refresh-cookie", domain: "127.0.0.1", path: "/api/v1/auth/refresh", httpOnly: true, sameSite: "Lax" },
    { name: "wanger_csrf", value: "csrf-cookie-proof", domain: "127.0.0.1", path: "/api/v1/auth", httpOnly: false, sameSite: "Strict" },
  ]);

  await page.route("**/api/v1/auth/csrf", async route => {
    expect(route.request().headers().cookie).toContain("wanger_csrf=csrf-cookie-proof");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: { "cache-control": "no-store", pragma: "no-cache" },
      body: JSON.stringify({ csrf_token: "csrf-cookie-proof" }),
    });
  });
  await page.route("**/api/v1/auth/refresh", async route => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().headers().cookie).toContain("wanger_refresh=opaque-refresh-cookie");
    expect(route.request().headers().cookie).toContain("wanger_csrf=csrf-cookie-proof");
    expect(route.request().headers()["x-csrf-token"]).toBe("csrf-cookie-proof");
    expect(route.request().postData()).toBeNull();
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        access_token: "restored-access-token",
        refresh_token: null,
        user: { id: "user-e2e", email: "architect@example.test", display_name: "Restored User", preferred_language: "en", role: "user" },
      }),
    });
  });

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Welcome back, Restored." })).toBeVisible();
});

test("browser retries a protected request once after CSRF-validated refresh rotation", async ({ page, context }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  await context.addCookies([
    { name: "wanger_refresh", value: "opaque-refresh-cookie", domain: "127.0.0.1", path: "/api/v1/auth/refresh", httpOnly: true, sameSite: "Lax" },
    { name: "wanger_csrf", value: "csrf-cookie-proof", domain: "127.0.0.1", path: "/api/v1/auth", httpOnly: false, sameSite: "Strict" },
  ]);

  let calculationAttempts = 0;
  await page.route("**/api/v1/auth/csrf", async route => {
    expect(route.request().headers().cookie).toContain("wanger_csrf=csrf-cookie-proof");
    await route.fulfill({ status: 200, contentType: "application/json", headers: { "cache-control": "no-store" }, body: JSON.stringify({ csrf_token: "csrf-cookie-proof" }) });
  });
  await page.route("**/api/v1/auth/refresh", async route => {
    expect(route.request().headers()["x-csrf-token"]).toBe("csrf-cookie-proof");
    expect(route.request().headers().cookie).toContain("wanger_refresh=opaque-refresh-cookie");
    expect(route.request().postData()).toBeNull();
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ access_token: "rotated-access-token", refresh_token: null, user: { id: "user-e2e", email: "architect@example.test", display_name: "Test Architect", preferred_language: "en", role: "user" } }),
    });
  });
  await page.route("**/api/v1/calculations/area.rectangle", async route => {
    calculationAttempts += 1;
    const authorization = route.request().headers().authorization;
    if (calculationAttempts === 1) {
      expect(authorization).toBe("Bearer mock-access-token");
      await route.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ detail: "Expired access token" }) });
      return;
    }
    expect(authorization).toBe("Bearer rotated-access-token");
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ tool: "area.rectangle", outputs: { area: { value: 12, unit: "m²" } }, formulas: [{ id: "rectangle_area", description: "Area = width × height" }], steps: ["4 × 3 = 12"], assumptions: [], warnings: [], disclaimer: "Preliminary estimate only." }),
    });
  });

  await page.getByRole("button", { name: /Calculators/ }).click();
  await page.getByRole("button", { name: /Rectangle area/ }).click();
  await page.getByLabel("Width *").fill("4");
  await page.getByLabel("Height *").fill("3");
  await page.getByRole("button", { name: "Calculate" }).click();
  await expect(page.getByText("12 m²")).toBeVisible();
  expect(calculationAttempts).toBe(2);
});


test("concurrent expired requests share one refresh-token rotation", async ({ page, context }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  await context.addCookies([
    { name: "wanger_refresh", value: "opaque-refresh-cookie", domain: "127.0.0.1", path: "/api/v1/auth/refresh", httpOnly: true, sameSite: "Lax" },
    { name: "wanger_csrf", value: "csrf-cookie-proof", domain: "127.0.0.1", path: "/api/v1/auth", httpOnly: false, sameSite: "Strict" },
  ]);

  let refreshAttempts = 0;
  let calculationAttempts = 0;
  await page.route("**/api/v1/auth/csrf", async route => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: { "cache-control": "no-store" },
      body: JSON.stringify({ csrf_token: "csrf-cookie-proof" }),
    });
  });
  await page.route("**/api/v1/auth/refresh", async route => {
    refreshAttempts += 1;
    expect(route.request().headers()["x-csrf-token"]).toBe("csrf-cookie-proof");
    expect(route.request().postData()).toBeNull();
    await new Promise(resolve => setTimeout(resolve, 100));
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        access_token: "single-rotated-access-token",
        refresh_token: null,
        user: { id: "user-e2e", email: "architect@example.test", display_name: "Test Architect", preferred_language: "en", role: "user" },
      }),
    });
  });
  await page.route("**/api/v1/calculations/area.rectangle", async route => {
    calculationAttempts += 1;
    const authorization = route.request().headers().authorization;
    if (calculationAttempts <= 2) {
      expect(authorization).toBe("Bearer mock-access-token");
      await route.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ detail: "Expired access token" }) });
      return;
    }
    expect(authorization).toBe("Bearer single-rotated-access-token");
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

  await page.getByRole("button", { name: /Calculators/ }).click();
  await page.getByRole("button", { name: /Rectangle area/ }).click();
  await page.getByLabel("Width *").fill("4");
  await page.getByLabel("Height *").fill("3");
  await page.evaluate(() => {
    const button = [...document.querySelectorAll("button")].find(item => item.textContent?.includes("Calculate"));
    if (!button) throw new Error("Calculate button not found");
    button.click();
    button.click();
  });

  await expect(page.getByText("12 m²")).toBeVisible();
  expect(calculationAttempts).toBe(4);
  expect(refreshAttempts).toBe(1);
});


test("AI Architect requires separate consent before saving and sending a conversation", async ({ page }) => {
  await installMockProviders(page);
  await page.route("**/api/v1/ai/conversations", async route => {
    if (route.request().method() === "GET") {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ items: [], retention_days: 30 }),
      });
      return;
    }
    expect(route.request().headers().authorization).toBe("Bearer mock-access-token");
    expect(route.request().postDataJSON()).toEqual({
      prompt: "How can I improve daylight in a narrow room?",
      consent_to_external_processing: true,
      save_history: true,
    });
    await route.fulfill({
      status: 201,
      contentType: "application/json",
      body: JSON.stringify({
        conversation_id: "conversation-e2e",
        title: "How can I improve daylight in a narrow room?",
        user_message: { id: "message-user", role: "user", content: "How can I improve daylight in a narrow room?", provider: null, model: null, created_at: new Date().toISOString() },
        assistant_message: { id: "message-assistant", role: "assistant", content: "Consider borrowed light, high-level glazing and reflective surfaces.", provider: "openai_compatible", model: "mock-model", created_at: new Date().toISOString() },
        usage: { input_tokens: 20, output_tokens: 16, estimated_cost_usd: 0.0001 },
        disclaimer: "Preliminary only.",
        expires_at: new Date(Date.now() + 30 * 86400000).toISOString(),
      }),
    });
  });

  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();
  await page.getByRole("button", { name: "AI Architect" }).click();

  const send = page.getByRole("button", { name: "Send" });
  await expect(send).toBeDisabled();
  await page.getByPlaceholder("Describe what you are working on…").fill("How can I improve daylight in a narrow room?");
  await page.getByLabel(/I consent to sending this message/).check();
  await expect(send).toBeDisabled();
  await page.getByLabel(/I want Wanger to save this conversation/).check();
  await expect(send).toBeEnabled();
  await send.click();

  await expect(page.getByText("Consider borrowed light, high-level glazing and reflective surfaces.")).toBeVisible();
  await expect(page.getByLabel(/I consent to sending this message/)).not.toBeChecked();
});


test("project workspace supports project editing, notes, tasks and archive/restore", async ({ page }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  let project = null;
  const projects = [];
  const notes = [];
  const tasks = [];
  await page.route("**/api/v1/projects**", async route => {
    const url = new URL(route.request().url());
    const method = route.request().method();
    const path = url.pathname;
    if (path === "/api/v1/projects/overview/dashboard" && method === "GET") {
      return route.fulfill({json:{total_projects:project?1:0,active_projects:project?.status==="active"?1:0,paused_projects:0,completed_projects:0,archived_projects:project?.archived_at?1:0,total_tasks:tasks.length,todo_tasks:tasks.filter(t=>t.status==="todo").length,in_progress_tasks:tasks.filter(t=>t.status==="in_progress").length,done_tasks:tasks.filter(t=>t.status==="done").length,overdue_tasks:0,completion_percent:tasks.length?tasks.filter(t=>t.status==="done").length*100/tasks.length:0,upcoming_tasks:[]}});
    }
    if (path === "/api/v1/projects" && method === "GET") {
      const includeArchived = url.searchParams.get("include_archived") === "true";
      return route.fulfill({ json: { items: projects.filter(item => includeArchived || !item.archived_at), limit: 20, offset: 0 } });
    }
    if (path === "/api/v1/projects" && method === "POST") {
      const body = route.request().postDataJSON();
      const createdProject = {
        id: body.parent_project_id ? "subproject-e2e" : "project-e2e", parent_project_id: body.parent_project_id ?? null,
        name: body.name, description: body.description ?? null,
        location: body.location ?? null, building_type: body.building_type ?? null,
        status: "active", start_at: body.start_at ?? null, due_at: body.due_at ?? null, archived_at: null,
        created_at: "2026-12-22T00:00:00Z", updated_at: "2026-12-22T00:00:00Z",
      };
      projects.push(createdProject);
      if (!body.parent_project_id) project = createdProject;
      return route.fulfill({ status: 201, json: createdProject });
    }
    if (path === "/api/v1/projects/project-e2e" && method === "PATCH") {
      Object.assign(project, route.request().postDataJSON());
      return route.fulfill({ json: project });
    }
    if (path.endsWith("/subprojects") && method === "GET") return route.fulfill({json:projects.filter(item=>item.parent_project_id===path.split("/")[4])});
    if (path.endsWith("/documents") && method === "GET") return route.fulfill({json:[]});
    if (path.endsWith("/activity") && method === "GET") return route.fulfill({json:[]});
    if (path.endsWith("/report") && method === "GET") return route.fulfill({json:{project,total_tasks:tasks.length,todo_tasks:tasks.filter(t=>t.status==="todo").length,in_progress_tasks:tasks.filter(t=>t.status==="in_progress").length,done_tasks:tasks.filter(t=>t.status==="done").length,overdue_tasks:0,completion_percent:tasks.length?tasks.filter(t=>t.status==="done").length*100/tasks.length:0,estimated_hours:tasks.reduce((sum,t)=>sum+(t.estimated_hours??0),0),actual_hours:tasks.reduce((sum,t)=>sum+(t.actual_hours??0),0),documents_count:0,notes_count:notes.length,generated_at:new Date().toISOString()}});
    if (path.endsWith("/notes") && method === "GET") return route.fulfill({ json: notes });
    if (path.endsWith("/notes") && method === "POST") {
      const body = route.request().postDataJSON();
      const note = { id: "note-e2e", project_id: project.id, ...body, created_at: project.created_at, updated_at: project.updated_at };
      notes.push(note);
      return route.fulfill({ status: 201, json: note });
    }
    if (path.includes("/notes/") && method === "DELETE") {
      notes.splice(0, notes.length);
      return route.fulfill({ status: 204 });
    }
    if (path.endsWith("/tasks") && method === "GET") return route.fulfill({ json: tasks });
    if (path.endsWith("/tasks") && method === "POST") {
      const body = route.request().postDataJSON();
      const task = { id: "task-e2e", project_id: project.id, description: null, status: "todo", start_at:null,due_at:null,estimated_hours:null,actual_hours:null,completed_at:null,priority:"normal", ...body, created_at: project.created_at, updated_at: project.updated_at };
      tasks.push(task);
      return route.fulfill({ status: 201, json: task });
    }
    if (path.includes("/tasks/") && method === "PATCH") {
      Object.assign(tasks[0],route.request().postDataJSON());
      return route.fulfill({ json: tasks[0] });
    }
    if (path.includes("/tasks/") && method === "DELETE") {
      tasks.splice(0, tasks.length);
      return route.fulfill({ status: 204 });
    }
    if (path.endsWith("/archive") && method === "POST") {
      const target = projects.find(item => item.id === path.split("/")[4]);
      target.status = "archived";
      target.archived_at = "2026-12-22T00:00:00Z";
      return route.fulfill({ json: target });
    }
    if (path.endsWith("/restore") && method === "POST") {
      const target = projects.find(item => item.id === path.split("/")[4]);
      target.status = "active";
      target.archived_at = null;
      return route.fulfill({ json: target });
    }
    throw new Error("Unexpected project API request: " + method + " " + path);
  });

  await page.getByRole("button", { name: "Projects" }).click();
  await page.getByLabel("Project name").fill("Community library");
  await page.getByLabel("Location").fill("Tehran");
  await page.getByLabel("Start date").first().fill("2026-12-24");
  await page.getByLabel("Due date").first().fill("2027-01-24");
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page.getByRole("heading", { name: "Community library" })).toBeVisible();

  await page.getByLabel("Subproject name").fill("Landscape package");
  await page.getByRole("button", { name: "Add subproject" }).click();
  await expect(page.locator(".project-detail .project-section").nth(2).getByText("Landscape package")).toBeVisible();

  await page.getByLabel("Description").nth(1).fill("Updated project brief");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("paragraph").filter({ hasText: "Updated project brief" })).toBeVisible();

  await page.getByLabel("Note title").fill("Courtyard");
  await page.getByLabel("Write a project note").fill("Keep the central courtyard.");
  await page.getByRole("button", { name: "Add note" }).click();
  await expect(page.getByText("Keep the central courtyard.")).toBeVisible();

  await page.getByLabel("Task title").fill("Survey site");
  await page.getByLabel("Start", {exact:true}).fill("2026-12-25");
  await page.getByLabel("Due", {exact:true}).fill("2027-01-05");
  await page.getByLabel("Estimated hours").fill("12");
  await page.getByRole("button", { name: "Add task" }).click();
  await expect(page.getByText("Survey site")).toBeVisible();
  await page.getByLabel("Survey site status").selectOption("in_progress");
  await expect(page.getByLabel("Survey site status")).toHaveValue("in_progress");
  await page.getByLabel("Actual hours Survey site").fill("10");
  await page.getByLabel("Survey site status").selectOption("done");
  await expect(page.locator(".phase-e-report").getByText("100%", {exact:true})).toBeVisible();

  await page.getByRole("button", { name: "Delete" }).nth(0).click();
  await page.getByRole("button", { name: "Delete" }).nth(0).click();
  await expect(page.getByText("No notes yet.")).toBeVisible();
  await expect(page.getByText("No tasks yet.")).toBeVisible();

  await page.locator(".project-card").filter({hasText:"Landscape package"}).getByRole("button", { name: "Archive" }).click();
  await expect(page.locator(".project-card").filter({hasText:"Landscape package"})).toHaveCount(0);
  await page.getByRole("button", { name: "Archive" }).click();
  await page.getByLabel("Show archived").check();
  await expect(page.locator(".project-card").filter({hasText:"Community library"}).locator("small").filter({ hasText: "archived" })).toBeVisible();
  await page.locator(".project-card").filter({hasText:"Community library"}).getByRole("button", { name: "Restore" }).click();
  await expect(page.locator(".project-card").filter({hasText:"Community library"}).locator("small").filter({ hasText: "active" })).toBeVisible();
});


test("architect calculator results can be saved, reopened from private history and printed as PDF", async ({ page }) => {
  await page.addInitScript(() => {
    window.__wangerPrintCount = 0;
    window.print = () => { window.__wangerPrintCount += 1; };
  });
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  await page.getByRole("button", { name: /Calculators/ }).click();
  await page.getByRole("button", { name: /Gable roof geometry/ }).click();
  await page.getByLabel("Calculation title").fill("Studio roof study");
  await page.getByLabel("Total roof span *").fill("10");
  await page.getByLabel("Ridge rise above eaves *").fill("3");
  await page.getByLabel("Building length *").fill("8");

  const result = {
    tool: "roof.geometry",
    engine_version: "1.1.0",
    inputs: { span_m: 10, rise_m: 3, building_length_m: 8 },
    outputs: {
      rafter_length: { value: Math.sqrt(34), unit: "m" },
      roof_surface_area: { value: 16 * Math.sqrt(34), unit: "m²" },
    },
    formulas: [{ id: "roof", description: "Half-span = span / 2; rafter = √(half-span² + rise²); roof area = 2 × rafter × length" }],
    steps: ["Rafter length = 5.8309518948 m", "Pitch = 30.963756532°", "Roof area = 93.295230316 m2"],
    assumptions: ["A symmetric gable roof with two equal planar sides is assumed; overhangs, hips, valleys, dormers and openings are excluded."],
    warnings: ["Geometry and surface quantity only. No wind, snow, drainage, fire or structural checks are performed."],
    disclaimer: "Preliminary geometric estimate only.",
  };
  await page.route("**/api/v1/calculations/roof.geometry", route => route.fulfill({ json: result }));
  let savedPayload = null;
  await page.route("**/api/v1/calculations/history", async route => {
    if (route.request().method() === "POST") {
      savedPayload = route.request().postDataJSON();
      expect(savedPayload).toEqual({
        tool: "roof.geometry",
        title: "Studio roof study",
        inputs: { span: 10, rise: 3, length: 8, unit: "m" },
      });
      return route.fulfill({
        status: 201,
        json: {
          id: "calc-e2e", tool: "roof.geometry", title: "Studio roof study",
          engine_version: "1.1.0", project_id: null, created_at: "2026-12-23T12:00:00Z",
          inputs: result.inputs, result,
        },
      });
    }
    return route.fulfill({
      json: {
        items: [{ id: "calc-e2e", tool: "roof.geometry", title: "Studio roof study", engine_version: "1.1.0", project_id: null, created_at: "2026-12-23T12:00:00Z" }],
        limit: 20, offset: 0,
      },
    });
  });
  await page.route("**/api/v1/calculations/history?*", route => route.fulfill({
    json: {
      items: [{ id: "calc-e2e", tool: "roof.geometry", title: "Studio roof study", engine_version: "1.1.0", project_id: null, created_at: "2026-12-23T12:00:00Z" }],
      limit: 20, offset: 0,
    },
  }));
  await page.route("**/api/v1/calculations/history/calc-e2e", route => route.fulfill({
    json: {
      id: "calc-e2e", tool: "roof.geometry", title: "Studio roof study",
      engine_version: "1.1.0", project_id: null, created_at: "2026-12-23T12:00:00Z",
      inputs: result.inputs, result,
    },
  }));
  await page.getByRole("button", { name: "Calculate" }).click();
  await expect(page.getByText("Roof area = 93.295230316 m2")).toBeVisible();
  await page.getByRole("button", { name: "Save calculation" }).click();
  await expect(page.getByText("Calculation saved to your history.")).toBeVisible();

  await page.getByRole("button", { name: "Calculation history" }).click();
  await expect(page.getByText("Studio roof study")).toBeVisible();
  await page.getByRole("button", { name: "Open" }).click();
  await expect(page.getByRole("heading", { name: "Gable roof geometry" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Export PDF" })).toBeVisible();
  await page.getByRole("button", { name: "Export PDF" }).click();
  expect(await page.evaluate(() => window.__wangerPrintCount)).toBe(1);
  expect(savedPayload.tool).toBe("roof.geometry");
});


test("new Phase C site metrics results are presented in Persian", async ({ page }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  await page.route("**/api/v1/auth/preferences", async route => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ id: "user-e2e", email: "architect@example.test", display_name: "Test Architect", preferred_language: "fa", role: "user" }),
    });
  });
  await page.getByRole("button", { name: "فارسی" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await page.getByRole("button", { name: "محاسبات 17", exact: true }).click();
  await page.getByRole("button", { name: /سطح اشغال و تراکم/ }).click();
  await page.getByLabel("مساحت زمین (مترمربع) *").fill("1000");
  await page.getByLabel("سطح اشغال ساختمان (مترمربع) *").fill("300");
  await page.getByLabel("زیربنای ناخالص کل (مترمربع) *").fill("1200");

  await page.route("**/api/v1/calculations/site.metrics", async route => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        tool: "site.metrics",
        engine_version: "1.1.0",
        inputs: { plot_area_m2: 1000, building_footprint_m2: 300, gross_floor_area_m2: 1200 },
        outputs: {
          site_coverage_percent: { value: 30, unit: "%" },
          floor_area_ratio: { value: 1.2, unit: "ratio" },
          open_site_area: { value: 700, unit: "m2" },
        },
        formulas: [{ id: "site", description: "Site coverage = footprint / plot area × 100; FAR = gross floor area / plot area" }],
        steps: ["Site coverage = 30%", "FAR = 1.2"],
        assumptions: ["All three area inputs are in m2. The FAR definition here is gross floor area divided by plot area."],
        warnings: ["Planning definitions, exclusions and measurement rules vary by jurisdiction; these figures are not a planning compliance assessment."],
        disclaimer: "Preliminary estimate only.",
      }),
    });
  });
  await page.getByRole("button", { name: "محاسبه" }).click();
  await expect(page.getByText("درصد سطح اشغال")).toBeVisible();
  await expect(page.getByText("نسبت زیربنا به زمین", { exact: true })).toBeVisible();
  await expect(page.getByText("سطح اشغال = سطح ساختمان ÷ مساحت زمین × ۱۰۰؛ نسبت زیربنا = زیربنای ناخالص ÷ مساحت زمین")).toBeVisible();
  await expect(page.getByText("تعاریف و قواعد اندازه‌گیری شهرسازی با توجه به حوزه قضایی متفاوت است؛ این اعداد تأیید انطباق شهرسازی نیستند.")).toBeVisible();
});


test("AI Architect exposes bilingual design brief, decision and vision workflows with plan controls", async ({ page }) => {
  await installMockProviders(page);
  const catalog = {
    enabled: true,
    provider: "openai_compatible",
    models: [
      { id: "text-model", vision: false, default: true, input_price_per_million: "1", output_price_per_million: "2" },
      { id: "vision-model", vision: true, default: false, input_price_per_million: "3", output_price_per_million: "6" },
    ],
    current_plan: {
      id: "free", monthly_requests: 30, monthly_spend_usd: "0.25",
      requests_per_minute: 5, daily_requests: 5, daily_tokens: 10000, daily_spend_usd: "0.05",
      monthly_tokens: 50000, max_image_bytes: 4194304, max_output_tokens: 512,
    },
    plans: [],
    usage: {
      daily_requests: 0, daily_tokens: 0, daily_spend_usd: "0",
      monthly_requests: 0, monthly_tokens: 0, monthly_spend_usd: "0",
    },
  };
  await page.route("**/api/v1/ai/catalog", route => route.fulfill({ json: catalog }));
  await page.route("**/api/v1/ai/conversations", route => route.fulfill({
    json: { items: [], retention_days: 30 },
  }));
  await page.route("**/api/v1/ai/design-brief", async route => {
    const body = route.request().postDataJSON();
    expect(body.consent_to_external_processing).toBe(true);
    expect(body.model_id).toBe("text-model");
    await route.fulfill({
      json: {
        project_intent: "A compact family home",
        users: ["A family of four"],
        spaces: [{ name: "Living room", purpose: "Shared family space" }],
        area_schedule: [{ space: "Living room", area: "To be determined" }],
        site_and_context: ["Site information not supplied"],
        functional_relationships: ["Living room near kitchen"],
        aesthetic_direction: ["Calm and durable"],
        constraints: ["Budget not supplied"],
        assumptions: ["No site survey provided"],
        open_questions: ["What is the site orientation?"],
        risks: ["Area schedule requires validation"],
        language: "en",
        usage: { input_tokens: 200, output_tokens: 100, estimated_cost_usd: 0.0004 },
        disclaimer: "Preliminary only.",
      },
    });
  });
  await page.route("**/api/v1/ai/design-decisions", async route => {
    const body = route.request().postDataJSON();
    expect(body.criterion_weights).toEqual({ Function: 3, Cost: 1 });
    await route.fulfill({
      json: {
        decision_question: "Choose a layout",
        criteria: [
          { name: "Function", weight: 75, basis: "User weighting" },
          { name: "Cost", weight: 25, basis: "User weighting" },
        ],
        options: [
          { name: "Option A", strengths: ["Short circulation"], weaknesses: ["Less flexible"], scores: [
            { criterion: "Function", score: 80, evidence: "Based on supplied brief" },
            { criterion: "Cost", score: 60, evidence: "Cost data not supplied" },
          ] },
          { name: "Option B", strengths: ["Flexible"], weaknesses: ["Longer circulation"], scores: [
            { criterion: "Function", score: 70, evidence: "Based on supplied brief" },
            { criterion: "Cost", score: 50, evidence: "Cost data not supplied" },
          ] },
        ],
        trade_offs: ["Flexibility versus circulation"],
        missing_evidence: ["Measured cost"],
        sensitivity_notes: ["Weights affect the comparison"],
        recommendation: "Option A provisionally",
        caveats: ["Not a validated design"],
        language: "en",
        usage: { input_tokens: 300, output_tokens: 150, estimated_cost_usd: 0.0006 },
        disclaimer: "Preliminary only.",
      },
    });
  });
  await page.route("**/api/v1/ai/images/analyze", async route => {
    const body = route.request().postData();
    expect(body).toContain("vision-model");
    expect(body).toContain("consent_to_external_processing");
    await route.fulfill({
      json: {
        analysis: "Visible pitched roof and window openings.",
        provider: "openai_compatible",
        model: "vision-model",
        usage: { input_tokens: 500, output_tokens: 80, estimated_cost_usd: 0.002 },
        image_persisted: false,
        metadata_stripped: true,
        disclaimer: "Preliminary only.",
      },
    });
  });

  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();
  await page.getByRole("button", { name: "AI Architect" }).click();
  await expect(page.getByText(/Configured provider/)).toBeVisible();

  await page.getByLabel("Project type").fill("Compact family home");
  await page.getByLabel("Users and occupants").fill("A family of four");
  await page.getByLabel("Project goals").fill("Daylight, privacy and low maintenance");
  await page.getByLabel(/I explicitly consent to sending this content/).check();
  await page.getByRole("button", { name: "Generate" }).click();
  await expect(page.locator(".ai-editable-result")).toHaveValue(/A compact family home/);

  await page.getByRole("button", { name: "Design decisions" }).click();
  await page.getByLabel("Design question").fill("Which layout should be developed?");
  await page.getByLabel("Options (one per line)").fill("Option A\nOption B");
  await page.getByLabel("Criteria (one per line)").fill("Function\nCost");
  await page.getByLabel("Criterion weights (JSON, optional)").fill('{"Function":3,"Cost":1}');
  await page.getByLabel(/I explicitly consent to sending this content/).check();
  await page.getByRole("button", { name: "Generate" }).click();
  await expect(page.locator(".ai-editable-result")).toHaveValue(/Option A provisionally/);

  await page.getByLabel("AI model").selectOption("vision-model");
  await page.getByRole("button", { name: "Image analysis" }).click();
  await page.getByLabel("Choose JPEG, PNG or WebP").setInputFiles({
    name: "plan.png",
    mimeType: "image/png",
    buffer: Buffer.from("fake-png-image"),
  });
  await page.getByLabel(/I explicitly consent to sending this content/).check();
  await page.getByRole("button", { name: "Analyze" }).click();
  await expect(page.locator(".ai-editable-result")).toHaveValue(/Visible pitched roof/);
});


test("project documents can be associated by project name", async ({ page }) => {
  await installMockProviders(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();

  const project = {
    id:"project-docs-e2e", parent_project_id:null, name:"Studio renovation",
    description:null, location:null, building_type:null, status:"active",
    start_at:null, due_at:null, archived_at:null,
    created_at:"2026-12-23T00:00:00Z", updated_at:"2026-12-23T00:00:00Z",
  };
  const files = [];
  await page.route("**/api/v1/projects**", route => route.fulfill({
    json:{items:[project],limit:20,offset:0},
  }));
  await page.route("**/api/v1/files**", async route => {
    if(route.request().method()==="GET") return route.fulfill({json:files});
    if(route.request().method()==="POST") {
      const body=route.request().postData() ?? "";
      expect(body).toContain("project-docs-e2e");
      const file={id:"file-docs-e2e",project_id:project.id,original_name:"concept.pdf",content_type:"application/pdf",size_bytes:512,sha256:"a".repeat(64),created_at:new Date().toISOString()};
      files.push(file);
      return route.fulfill({status:201,json:file});
    }
    if(route.request().method()==="DELETE") {
      files.splice(0,files.length);
      return route.fulfill({status:204});
    }
    throw new Error("Unexpected file request");
  });

  await page.getByRole("button", { name: "Documents & files" }).click();
  await page.getByLabel("Project association").selectOption("project-docs-e2e");
  await page.locator('input[type="file"]').setInputFiles({
    name:"concept.pdf",mimeType:"application/pdf",buffer:Buffer.from("%PDF-1.7 fake document"),
  });
  await expect(page.getByText("concept.pdf")).toBeVisible();
  await expect(page.getByLabel("Project association")).toHaveValue("project-docs-e2e");
  await page.route("**/api/v1/files/file-docs-e2e/download", route => route.fulfill({
    status:200,contentType:"application/pdf",body:"%PDF-1.7 simulated project document",
  }));
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("concept.pdf");
  page.on("dialog", dialog => dialog.accept());
  await page.getByRole("button", { name: "Delete" }).click();
  await expect(page.getByText("No files uploaded yet.")).toBeVisible();
});



test("project management dashboard renders in Persian RTL", async ({ page }) => {
  await installMockProviders(page);
  await page.route("**/api/v1/auth/preferences", async route => route.fulfill({
    json:{id:"user-e2e",email:"architect@example.test",display_name:"Test Architect",preferred_language:"fa",role:"user"},
  }));
  await page.route("**/api/v1/projects**", route => {
    const path = new URL(route.request().url()).pathname;
    if(path.endsWith("/overview/dashboard")) return route.fulfill({
      json:{total_projects:0,active_projects:0,paused_projects:0,completed_projects:0,archived_projects:0,total_tasks:0,todo_tasks:0,in_progress_tasks:0,done_tasks:0,overdue_tasks:0,completion_percent:0,upcoming_tasks:[]},
    });
    return route.fulfill({json:{items:[],limit:20,offset:0}});
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();
  await page.getByRole("button", { name: "فارسی" }).click();
  await expect(page.locator("html")).toHaveAttribute("dir","rtl");
  await page.getByRole("button", { name: "پروژه‌ها" }).click();
  await expect(page.getByRole("heading", { name: "پروژه‌ها" })).toBeVisible();
  await expect(page.getByLabel("داشبورد مدیریتی")).toBeVisible();
});


test("Phase F document center previews, searches, extracts and restores versions", async ({ page }) => {
  await installMockProviders(page);
  const baseFile = {
    id: "file-phase-f", project_id: null, document_group_id: "group-phase-f",
    version_number: 1, original_name: "studio-plan.pdf", content_type: "application/pdf",
    size_bytes: 1024, sha256: "a".repeat(64), extraction_status: "pending",
    page_count: null, created_at: "2026-12-23T12:00:00Z",
  };
  const v2 = { ...baseFile, id: "file-phase-f-v2", version_number: 2, original_name: "studio-plan-revised.pdf" };
  const v3 = { ...baseFile, id: "file-phase-f-v3", version_number: 3, original_name: "studio-plan-restored.pdf" };
  let versionHistory = [v2, baseFile];
  await page.route("**/api/v1/projects**", route => route.fulfill({
    json: { items: [], limit: 20, offset: 0 },
  }));
  await page.route("**/api/v1/files", route => route.fulfill({ json: [baseFile] }));
  await page.route("**/api/v1/files/search?*", route => route.fulfill({ json: [baseFile] }));
  await page.route("**/api/v1/files/file-phase-f/preview", route => route.fulfill({
    status: 200, contentType: "application/pdf", body: "%PDF-1.7 simulated preview",
  }));
  await page.route("**/api/v1/files/file-phase-f/extract?*", route => route.fulfill({
    json: {
      file_id: baseFile.id, status: "extracted",
      text: "FLOOR PLAN\nScale 1:100\nLiving room 6000 mm x 4000 mm",
      page_count: 2, metadata: { ocr_used: true },
    },
  }));
  await page.route("**/api/v1/files/file-phase-f/analyze-drawing", route => route.fulfill({
    json: {
      file_id: baseFile.id,
      analysis: {
        drawing_types: ["floor_plan"], scale: "1:100",
        dimension_candidates: [{ first: "6000", first_unit: "mm", second: "4000", second_unit: "mm" }],
        room_labels: ["living"], page_count: 2, text_characters: 55,
        limitations: ["Heuristic only; no CAD geometry."],
      },
    },
  }));
  await page.route("**/api/v1/files/file-phase-f/versions", async route => {
    if (route.request().method() === "GET") return route.fulfill({ json: versionHistory });
    if (route.request().method() === "POST") return route.fulfill({ status: 201, json: v2 });
    throw new Error("Unexpected version request");
  });
  await page.route("**/api/v1/files/file-phase-f/versions/file-phase-f-v2/restore", async route => {
    versionHistory = [v3, v2, baseFile];
    await route.fulfill({ status: 201, json: v3 });
  });

  await page.goto("/");
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await page.getByRole("button", { name: "Mock Google" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back, Test." })).toBeVisible();
  await page.getByRole("button", { name: "Documents & files" }).click();
  await expect(page.getByText("studio-plan.pdf · v1")).toBeVisible();

  await page.getByRole("button", { name: "Preview" }).click();
  await expect(page.locator("iframe[title='studio-plan.pdf']")).toBeVisible();
  await page.getByRole("button", { name: "Extract text / OCR" }).click();
  await expect(page.getByText(/FLOOR PLAN/)).toBeVisible();
  await page.getByRole("button", { name: "Analyze drawing" }).click();
  await expect(page.getByText(/floor_plan/)).toBeVisible();

  await page.getByLabel("Search file names and extracted text").fill("floor plan");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("studio-plan.pdf · v1")).toBeVisible();

  await page.getByRole("button", { name: "Versions" }).click();
  await expect(page.getByText("v2 · studio-plan-revised.pdf")).toBeVisible();
  page.on("dialog", dialog => dialog.accept());
  await page.getByRole("button", { name: "Restore as latest" }).click();
  await expect(page.getByText("v3 · studio-plan-restored.pdf")).toBeVisible();
});
