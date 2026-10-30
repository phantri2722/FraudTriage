import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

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
  await page.getByLabel("Khóa truy cập chuyên viên").fill("invalid-test-token");
  await page.getByRole("button", { name: /Vào không gian/ }).click();
  await expect(page.getByRole("alert")).toContainText("credential");
  await expect(
    page.getByRole("heading", { name: "Hàng đợi điều tra." }),
  ).toHaveCount(0);
});

test("analyst reviews a real case with citations and atomic workflow audit", async ({
  page,
  request,
}) => {
  test.skip(
    !env.LEAD_API_KEY || !env.ANALYST_API_KEY,
    "Local Docker credentials required",
  );
  const id = `browser-${Date.now()}`;
  const lead = { Authorization: `Bearer ${env.LEAD_API_KEY}` };
  const response = await request.post("/api/transactions", {
    headers: lead,
    data: {
      transaction_id: id,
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
  // Wait for brief projection before recording a versioned analyst action.
  await expect
    .poll(
      async () =>
        (
          await (
            await request.get(`/api/cases/${id}`, { headers: lead })
          ).json()
        ).brief_status,
      { timeout: 45000 },
    )
    .toBe("completed");
  await page.goto("/");
  await page.getByLabel("Khóa truy cập chuyên viên").fill(env.ANALYST_API_KEY);
  await page.getByRole("button", { name: /Vào không gian/ }).click();
  await page
    .getByRole("button", { name: `Mở hồ sơ ${id}`, exact: true })
    .click();
  await expect(page.locator("#detail")).toContainText("Brief sẵn sàng");
  await expect(page.locator("#detail")).toContainText("Checklist điều tra");
  await page
    .getByLabel("Lý do / ghi chú")
    .fill("Nhận hồ sơ kiểm thử giao diện");
  await page.getByRole("button", { name: "Lưu vào hồ sơ →" }).click();
  await expect(page.locator(".success")).toContainText("Đã lưu");
  await page
    .locator('#action-form select[name="action"]')
    .selectOption("close");
  await page
    .getByLabel("Lý do / ghi chú")
    .fill("Chưa đủ bằng chứng trong hồ sơ mô phỏng");
  await page.getByRole("button", { name: "Lưu vào hồ sơ →" }).click();
  await expect(page.locator(".decision")).toContainText("inconclusive");
  await expect(page.locator(".audit")).toContainText("Chưa đủ bằng chứng");
  await page.getByText(/Nguồn tham chiếu/).click();
  await expect(page.locator(".sources article").first()).toBeVisible();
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
  expect(data.audit.map((a) => a.action)).toEqual(
    expect.arrayContaining(["created", "claim", "close"]),
  );
});
