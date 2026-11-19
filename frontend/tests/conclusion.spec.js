import { test, expect } from "@playwright/test";

for (const correction of [false, true]) {
  test(`${correction ? "correct" : "close"} case without evidence reference`, async ({ page }) => {
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const c = {
      id: "case-1", version: 2, status: correction ? "closed" : "investigating",
      assignee: "alice", priority: "high", outcome: "inconclusive",
      result: { score: .9, transaction: { amt: 950, category: "shopping_net" } },
      audit: [], feedback: [], brief_status: "failed", brief: { error: "TimeoutError" },
    };
    let submitted;
    await page.route("**/api/**", async (route) => {
      const path = new URL(route.request().url()).pathname;
      if (path === "/api/auth/me") return route.fulfill({ json: {
        name: "alice", role: "analyst", csrf_token: "test",
      } });
      if (path === "/api/cases") return route.fulfill({ json: { items: [c], total: 1 } });
      if (path === "/api/cases/case-1") return route.fulfill({ json: c });
      if (path.endsWith("/actions") || path.endsWith("/labels")) {
        submitted = route.request().postDataJSON();
        c.status = "closed"; c.version++;
        return route.fulfill({ json: c });
      }
      return route.fulfill({ status: 404, json: { detail: "Not found" } });
    });
    await page.goto("/");
    await page.locator(".open-case").first().click();
    if (correction) {
      await page.getByText("Điều chỉnh kết luận", { exact: true }).click();
    } else {
      await page.locator('#action-form [name="action"]').selectOption("close");
    }
    const form = page.locator(correction ? "#label-correction" : "#action-form");
    await expect(page.getByLabel("Tham chiếu bằng chứng")).toHaveCount(0);
    await form.locator('[name="reason"]').fill("Đã xem xét dữ liệu giao dịch");
    await form.locator("button").click();
    await expect.poll(() => submitted).toBeTruthy();
    expect(submitted).not.toHaveProperty("evidence_reference");
    expect(submitted.reason).toBe("Đã xem xét dữ liệu giao dịch");
    expect(errors).toEqual([]);
  });
}
