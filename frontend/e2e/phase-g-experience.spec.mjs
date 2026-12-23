import { test, expect } from "@playwright/test";

async function installMockProviders(page) {
  await page.route("https://accounts.google.com/**", route => route.abort());
  await page.route("https://telegram.org/**", route => route.abort());
  await page.addInitScript(() => {
    window.__wangerGoogleCallback = undefined;
    window.google = { accounts: { id: {
      initialize: config => { window.__wangerGoogleCallback = config.callback; },
      renderButton: element => {
        const button=document.createElement("button");
        button.type="button"; button.textContent="Mock Google";
        button.addEventListener("click",()=>window.__wangerGoogleCallback?.({credential:"mock-google-id-token"}));
        element.appendChild(button);
      },
    }}};
  });
  await page.route("**/api/v1/auth/csrf", route => route.fulfill({status:401,json:{detail:"No session"}}));
  await page.route("**/api/v1/auth/google/challenge", route => route.fulfill({json:{nonce:"phase-g-nonce"}}));
  await page.route("**/api/v1/auth/google", route => route.fulfill({json:{
    access_token:"mock-access-token",refresh_token:null,
    user:{id:"phase-g-user",email:"architect@example.test",display_name:"Test Architect",preferred_language:"en",role:"user"},
  }}));
  await page.route("**/api/v1/projects/overview/dashboard", route => route.fulfill({json:{
    total_projects:3,active_projects:2,paused_projects:1,completed_projects:0,archived_projects:0,
    total_tasks:8,todo_tasks:3,in_progress_tasks:2,done_tasks:3,overdue_tasks:1,completion_percent:37.5,
    upcoming_tasks:[{id:"task-1",project_id:"project-1",title:"Review floor plan",description:null,status:"in_progress",priority:"high",start_at:null,due_at:"2026-12-29T12:00:00Z",estimated_hours:4,actual_hours:null,completed_at:null,created_at:"2026-12-20T12:00:00Z",updated_at:"2026-12-20T12:00:00Z"}],
  }}));
  await page.route("**/api/v1/projects?*", route => route.fulfill({json:{items:[
    {id:"project-1",parent_project_id:null,name:"Community library",description:null,location:"Hamburg",building_type:"Public",status:"active",start_at:null,due_at:null,archived_at:null,created_at:"2026-12-01T00:00:00Z",updated_at:"2026-12-01T00:00:00Z"},
  ],limit:20,offset:0}}));
  await page.route("**/api/v1/files", route => route.fulfill({json:[
    {id:"file-1",project_id:"project-1",document_group_id:"group-1",version_number:1,original_name:"library-plan.pdf",content_type:"application/pdf",size_bytes:2048,sha256:"a".repeat(64),extraction_status:"extracted",page_count:3,created_at:"2026-12-21T00:00:00Z"},
  ]}));
  await page.route("**/api/v1/calculations/history?*", route => route.fulfill({json:{items:[
    {id:"calc-1",tool:"area.rectangle",title:"Reading room area",engine_version:"1",project_id:"project-1",created_at:"2026-12-22T00:00:00Z"},
  ],limit:5,offset:0}}));
  await page.goto("/");
  await page.getByRole("button",{name:"Continue with Google"}).click();
  await page.getByRole("button",{name:"Mock Google"}).click();
  await expect(page.getByRole("heading",{name:"Welcome back, Test."})).toBeVisible();
}

test("Phase G dashboard presents real workspace summaries and a persistent onboarding checklist", async ({page})=>{
  await installMockProviders(page);
  await expect(page.getByRole("region",{name:"Workspace overview"})).toBeVisible();
  await expect(page.getByText("Community library")).toBeVisible();
  await expect(page.getByText("Review floor plan")).toBeVisible();
  await expect(page.getByText("library-plan.pdf")).toBeVisible();
  await expect(page.getByText("Reading room area")).toBeVisible();
  await expect(page.getByRole("heading",{name:"Get started"})).toBeVisible();
  await page.getByRole("checkbox",{name:/Create your first project/}).check();
  await page.getByRole("navigation",{name:"Primary navigation"}).getByRole("button",{name:"Projects"}).click();
  await page.getByRole("navigation",{name:"Primary navigation"}).getByRole("button",{name:"Workspace"}).click();
  await expect(page.getByRole("checkbox",{name:/Create your first project/})).toBeChecked();
});

test("Phase G help guide is reachable and navigation exposes current page semantics",async({page})=>{
  await installMockProviders(page);
  const navigation=page.getByRole("navigation",{name:"Primary navigation"});
  await expect(navigation).toBeVisible();
  await expect(navigation.getByRole("button",{name:"Workspace"})).toHaveAttribute("aria-current","page");
  await navigation.getByRole("button",{name:"Help & guide"}).click();
  await expect(page.getByRole("heading",{name:"Help & user guide"})).toBeVisible();
  await expect(page.getByRole("heading",{name:"Keyboard & accessibility"})).toBeVisible();
  await expect(navigation.getByRole("button",{name:"Help & guide"})).toHaveAttribute("aria-current","page");
  await expect(page.locator(".skip-link")).toHaveAttribute("href","#main-content");
});

test("Phase G mobile shell fits a 320px viewport and keeps navigation scrollable",async({page})=>{
  await page.setViewportSize({width:320,height:780});
  await installMockProviders(page);
  const dimensions=await page.evaluate(()=>({viewport:window.innerWidth,document:document.documentElement.scrollWidth,nav:document.querySelector(".sidebar-nav")?.scrollWidth,navClient:document.querySelector(".sidebar-nav")?.clientWidth}));
  expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);
  expect(dimensions.nav).toBeGreaterThan(dimensions.navClient);
  await page.getByRole("navigation",{name:"Primary navigation"}).getByRole("button",{name:"Help & guide"}).click();
  await expect(page.getByRole("heading",{name:"Help & user guide"})).toBeVisible();
  await page.getByRole("button",{name:"تغییر زبان به فارسی"}).click();
  await expect(page.locator("html")).toHaveAttribute("dir","rtl");
  await expect(page.getByRole("heading",{name:"راهنما و آموزش استفاده"})).toBeVisible();
  const rtlWidth=await page.evaluate(()=>document.documentElement.scrollWidth);
  expect(rtlWidth).toBeLessThanOrEqual(320);
});

test("Phase G keyboard focus and dashboard text contrast remain visible",async({page})=>{
  await installMockProviders(page);
  const skip=page.locator(".skip-link");
  await page.keyboard.press("Tab");
  await expect(skip).toBeFocused();
  const contrast=await page.locator(".help-shortcut").evaluate(el=>{
    const parse=(value)=>value.match(/[\d.]+/g)?.map(Number).slice(0,3)??[0,0,0];
    const luminance=(rgb)=>rgb.map(value=>{value/=255;return value<=.04045?value/12.92:((value+.055)/1.055)**2.4;}).reduce((sum,value,index)=>sum+value*[.2126,.7152,.0722][index],0);
    const foreground=parse(getComputedStyle(el).color);
    const background=parse(getComputedStyle(el).backgroundColor);
    const a=luminance(foreground),b=luminance(background);
    return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  });
  expect(contrast).toBeGreaterThanOrEqual(4.5);
});


test("Phase H subscription page shows all tiers and honest payment availability",async({page})=>{
  await installMockProviders(page);
  await page.route("**/api/v1/subscription/plans",route=>route.fulfill({json:{
    plans:["free","student","professional","studio"].map(id=>({
      id,description:"Mock tier",monthly_price:null,currency:null,billing_available:false,
      limits:{ai_monthly_requests:30,ai_monthly_tokens:50000,ai_max_output_tokens:512,max_image_bytes:4194304,ai_requests_per_minute:5},
    })),
    billing_status:"not_configured",
    message:"International payment processing is not configured.",
  }}));
  await page.route("**/api/v1/subscription/me",route=>route.fulfill({json:{
    subscription:{plan:"free",status:"free",provider:"none",current_period_start:null,current_period_end:null,cancel_at_period_end:false,can_manage:true},
    plan:{id:"free",description:"Mock tier",monthly_price:null,currency:null,billing_available:false,limits:{}},
    billing_mode:"unavailable",
  }}));
  const navigation=page.getByRole("navigation",{name:"Primary navigation"});
  await navigation.getByRole("button",{name:"Plans & billing"}).click();
  await expect(page.getByRole("heading",{name:"Plans & subscription"})).toBeVisible();
  const cards=page.locator(".subscription-card");
  await expect(cards).toHaveCount(4);
  for(const [index,name] of ["Free","Student","Professional","Studio"].entries()) {
    await expect(cards.nth(index).getByRole("heading")).toHaveText(name);
  }
  await expect(page.getByText("No payment provider is connected. No real charge can be made.")).toBeVisible();
  await expect(page.getByRole("button",{name:"Select plan"}).first()).toBeDisabled();
});
