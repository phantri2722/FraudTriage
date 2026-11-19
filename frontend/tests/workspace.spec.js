import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

test("queue time sorting resets pagination and retains filters", async ({ page }) => {
  const queries = [];
  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname === "/api/auth/me")
      return route.fulfill({ json: { name: "analyst", role: "analyst", csrf_token: "test" } });
    if (url.pathname === "/api/cases") {
      queries.push(Object.fromEntries(url.searchParams));
      if (url.searchParams.get("page") === "2")
        await new Promise((resolve) => setTimeout(resolve, 200));
      return route.fulfill({ json: { items: [], total: 31 } });
    }
    return route.fulfill({ status: 404, json: { detail: "Not found" } });
  });
  await page.goto("/");
  await page.locator('select[name="priority"]').selectOption("high");
  await expect.poll(() => queries.at(-1)?.priority).toBe("high");
  await page.locator("#next").click();
  await expect.poll(() => queries.at(-1)?.page).toBe("2");
  await page.getByLabel("Sắp xếp").selectOption("newest");
  await expect.poll(() => queries.at(-1)).toMatchObject({ sort: "newest", priority: "high", page: "1" });
  await expect(page.locator(".summary-strip")).toContainText("Tiếp nhận mới nhất trước");
  await page.getByLabel("Sắp xếp").selectOption("oldest");
  await expect.poll(() => queries.at(-1)?.sort).toBe("oldest");
  await expect(page.getByLabel("Sắp xếp")).toHaveValue("oldest");
});

test("login fits common desktop and phone viewports", async ({ page }) => {
  for (const viewport of [
    { width: 1366, height: 768 },
    { width: 390, height: 844 },
    { width: 375, height: 667 },
  ]) {
    await page.setViewportSize(viewport);
    await page.goto("/");
    await expect(page.getByRole("button", { name: /Vào không gian/ })).toBeVisible();
    const scrollHeight = await page.evaluate(
      () => document.documentElement.scrollHeight,
    );
    expect(scrollHeight).toBeLessThanOrEqual(viewport.height);
  }
});

test("risk lead opens simulator and sends configured demo transactions", async ({ page }) => {
  const submitted = [];
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname === "/api/auth/me") {
      return route.fulfill({ json: { name: "lead", role: "lead", csrf_token: "test" } });
    }
    if (url.pathname === "/api/cases") {
      return route.fulfill({ json: { items: [], total: 0 } });
    }
    if (url.pathname === "/api/transactions" && route.request().method() === "POST") {
      submitted.push(route.request().postDataJSON());
      return route.fulfill({ status: 202, json: { id: submitted.at(-1).transaction_id } });
    }
    return route.fulfill({ status: 404, json: { detail: "Not found" } });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Môi trường mô phỏng" }).click();
  await page.getByLabel("Số giao dịch").fill("2");
  await page.getByLabel("Tốc độ mục tiêu (giao dịch/giây)").fill("5");
  await page.getByRole("button", { name: /Bắt đầu mô phỏng/ }).click();
  await expect(page.locator(".simulation-results article")).toHaveCount(2);
  expect(submitted).toHaveLength(2);
  expect(submitted.every((item) => item.amt === 950 && item.category === "shopping_net")).toBe(true);
  for (const item of submitted) {
    expect(item).toMatchObject({
      merchant_token: "web-merchant-demo", city_token: "web-city-demo",
      gender: "F", state: "CA", job: "Engineer", dob: "1985-06-15", city_pop: 100000,
      lat: 10, long: 106, merch_lat: 11, merch_long: 107,
    });
    expect(item.account_token).toMatch(/^web-account-/);
    expect(item).not.toHaveProperty("cc_num");
  }
  expect(submitted[0].account_token).toBe(submitted[1].account_token);
  expect(Date.parse(submitted[1].trans_date_trans_time)).toBeGreaterThan(
    Date.parse(submitted[0].trans_date_trans_time),
  );
  await expect(page.getByRole("button", { name: /Bắt đầu mô phỏng/ })).toBeEnabled();
  // Repeat unchanged form values: a fresh account must not reuse the old history.
  await page.getByRole("button", { name: /Bắt đầu mô phỏng/ }).click();
  await expect(page.locator(".simulation-results article")).toHaveCount(2);
  expect(submitted).toHaveLength(4);
  expect(submitted[2].account_token).not.toBe(submitted[0].account_token);
  expect(submitted[2].account_token).toBe(submitted[3].account_token);
  expect(Date.parse(submitted[3].trans_date_trans_time)).toBeGreaterThan(
    Date.parse(submitted[2].trans_date_trans_time),
  );
  expect(new Set(submitted.map((item) => item.transaction_id)).size).toBe(4);
  await page.getByRole("button", { name: "Hàng đợi điều tra" }).click();
  await expect(page.getByRole("heading", { name: "Hàng đợi điều tra." })).toBeVisible();
});

let env = {};
try {
  env = Object.fromEntries(
    readFileSync("../.env", "utf8")
      .split(/\r?\n/)
      .filter((x) => /^[A-Z_]+=/.test(x))
      .map((x) => [x.slice(0, x.indexOf("=")), x.slice(x.indexOf("=") + 1)]),
  );
} catch {
  /* Live workflow tests require local credentials; login rendering still runs. */
}

test("invalid credentials are rejected without exposing a workspace", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByLabel("Tên đăng nhập").fill("unknown-browser-test");
  await page
    .getByLabel("Mật khẩu", { exact: true })
    .fill("invalid-test-password");
  await page.getByRole("button", { name: /Vào không gian/ }).click();
  await expect(page.getByRole("alert")).toContainText("không đúng");
  await expect(
    page.getByRole("heading", { name: "Hàng đợi điều tra." }),
  ).toHaveCount(0);
});

test("analyst session survives reload, reads a transaction and performs audited review", async ({
  page,
  request,
}) => {
  test.skip(
    !env.LEAD_API_KEY || !env.ANALYST_PASSWORD,
    "Local Docker credentials required",
  );
  const id = `browser-${Date.now()}`;
  const lead = { Authorization: `Bearer ${env.LEAD_API_KEY}` };
  const response = await request.post("/api/transactions", {
    headers: lead,
    data: {
      transaction_id: id,
      account_token: `browser-account-${id}`,
      merchant_token: "browser-merchant",
      city_token: "browser-city",
      gender: "F",
      state: "CA",
      job: "Engineer",
      dob: "1985-06-15",
      city_pop: 100000,
      trans_date_trans_time: "2020-06-22T02:00:00",
      amt: 950,
      category: "shopping_net",
      lat: 10,
      long: 106,
      merch_lat: 11,
      merch_long: 107,
    },
  });
  expect(response.status()).toBe(202);
  await expect
    .poll(
      async () =>
        (await request.get(`/api/cases/${id}`, { headers: lead })).status(),
      { timeout: 30000 },
    )
    .toBe(200);
  // Authentication/review must work even while Gemini is slow or unavailable.
  await page.goto("/");
  await page.getByLabel("Tên đăng nhập").fill("analyst");
  await page.getByLabel("Mật khẩu", { exact: true }).fill(env.ANALYST_PASSWORD);
  await page.getByRole("button", { name: /Vào không gian/ }).click();
  await expect(
    page.getByRole("heading", { name: "Hàng đợi điều tra." }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Hàng đợi điều tra." }),
  ).toBeVisible();
  await page.getByLabel("Mã giao dịch", { exact: true }).fill(id);
  await page.getByRole("button", { name: "Tra cứu →", exact: true }).click();
  await expect(page.locator("#transaction-result")).toContainText(id);
  // Existing data can place this new case beyond the first page.
  const openCase = page.getByRole("button", {
    name: `Mở hồ sơ ${id}`,
    exact: true,
  });
  while ((await openCase.count()) === 0) {
    const pagination = page.locator(".pagination > span");
    const previous = await pagination.innerText();
    await expect(page.locator("#next")).toBeEnabled();
    await page.locator("#next").click();
    await expect(pagination).not.toHaveText(previous);
  }
  await openCase.click();
  await expect(page.locator("#detail")).toContainText("Investigation copilot");
  async function save(action, reason) {
    for (let attempt = 0; attempt < 2; attempt++) {
      await page
        .locator('#action-form select[name="action"]')
        .selectOption(action);
      if (action === "close") {
        await page.locator('#action-form select[name="evidence_source"]').selectOption("investigation");
        await page.locator('#action-form input[name="evidence_reference"]').fill(`browser-evidence-${id}`);
      }
      await page.getByLabel("Lý do / ghi chú").fill(reason);
      const response = page.waitForResponse(
        (r) =>
          r.url().includes(`/cases/${id}/actions`) &&
          r.request().method() === "POST",
      );
      await page.getByRole("button", { name: "Lưu vào hồ sơ →" }).click();
      const status = (await response).status();
      if (status === 409) {
        await expect(page.getByRole("alert")).toContainText("đã thay đổi");
        continue; // The UI reloads the current version after a legitimate brief-event race.
      }
      expect(status).toBe(200);
      await expect(page.locator(".success")).toContainText("Đã lưu");
      return;
    }
    throw new Error("Case continued to change during both attempts");
  }
  await save("claim", "Nhận hồ sơ kiểm thử giao diện");
  await save("close", "Chưa đủ bằng chứng trong hồ sơ mô phỏng");
  await expect(page.locator(".decision")).toContainText("inconclusive");
  await expect(page.locator(".audit")).toContainText("Chưa đủ bằng chứng");
  await page.screenshot({
    path: "../artifacts/dashboard-desktop.png",
    fullPage: true,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({
    path: "../artifacts/dashboard-mobile.png",
    fullPage: true,
  });
  const data = await (
    await request.get(`/api/cases/${id}`, { headers: lead })
  ).json();
  expect(data.status).toBe("closed");
  expect(data.latest_label).toMatchObject({
    evidence_source: "investigation",
    evidence_reference: `browser-evidence-${id}`,
    status: "pending",
  });
  expect(data.audit.map((a) => a.action)).toEqual(
    expect.arrayContaining(["created", "claim", "close"]),
  );
  await page.getByRole("button", { name: "Thoát", exact: true }).click();
  await expect(page.getByLabel("Tên đăng nhập")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Tên đăng nhập")).toBeVisible();
});

test("risk lead signs in with a password and receives the lead role", async ({
  page,
}) => {
  test.skip(!env.LEAD_PASSWORD, "Local Docker credentials required");
  await page.goto("/");
  await page.getByLabel("Tên đăng nhập").fill("lead");
  await page.getByLabel("Mật khẩu", { exact: true }).fill(env.LEAD_PASSWORD);
  await page.getByRole("button", { name: /Vào không gian/ }).click();
  await expect(page.locator(".user")).toContainText("Risk Lead");
  await page.getByRole("button", { name: "Thoát", exact: true }).click();
  await expect(page.getByLabel("Tên đăng nhập")).toBeVisible();
});
