import { test, expect } from "@playwright/test";

test("failed Brief shows reason and requeues once", async ({ page }) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const c = {
    id: "case-retry", version: 2, status: "open", priority: "high", assignee: null,
    result: { score: .9, transaction: { amt: 950, category: "shopping_net" } },
    audit: [], feedback: [], brief_status: "failed",
    brief: { error_reason: "Brief cites a missing evidence field" },
  };
  const submissions = [];
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/auth/me") return route.fulfill({ json: {
      name: "alice", role: "analyst", csrf_token: "test",
    } });
    if (path === "/api/cases") return route.fulfill({ json: { items: [c], total: 1 } });
    if (path === "/api/cases/case-retry") return route.fulfill({ json: c });
    if (path === "/api/cases/case-retry/brief/retry") {
      submissions.push(route.request().postDataJSON());
      expect(route.request().headers()["x-csrf-token"]).toBe("test");
      c.brief_status = "pending"; c.brief = null; c.version++;
      return route.fulfill({ status: 202, json: c });
    }
    return route.fulfill({ status: 404, json: { detail: "Not found" } });
  });
  await page.goto("/");
  await page.locator(".open-case").first().click();
  await expect(page.getByText("Brief cites a missing evidence field", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Tạo lại Brief" }).click();
  await expect(page.getByRole("button", { name: "Tạo lại Brief" })).toHaveCount(0);
  await expect(page.getByText("Copilot đang xử lý.", { exact: false })).toBeVisible();
  expect(submissions).toEqual([{ expected_version: 2 }]);
  expect(errors).toEqual([]);
});
