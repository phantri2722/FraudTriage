import { test, expect } from "@playwright/test";

test.setTimeout(20000);

const ratio = (a,b) => ({ numerator:a, denominator:b, value:b ? a/b : null });
function report() {
  return { generated_at:new Date().toISOString(), predictions:100, verified_scored:10,
    label_coverage:ratio(10,100), review_precision:ratio(8,10), false_alert_share:ratio(2,10),
    low_fraud_sample:ratio(1,5), labels_pending:2, recall_note:"Chưa ước lượng recall toàn hệ thống.",
    cohorts:[{ model_version:"model-v1", routing_version:"route-v1", predictions:100, verified:10, tp:8, fp:2, fn:1 }],
    briefs_completed:20, briefs_rated:4, helpful:ratio(3,4), relevant_sources:ratio(4,6),
    direct_sources:ratio(3,6), missing_guidance_reports:1, reasons:{ wrong_topic:2 },
    source_rating_note:"Tỷ lệ trên lượt chấm, không mặc định Precision@6.",
    unscored:1, briefs_failed:2, scoring_p95_ms:25, brief_p95_ms:1500, assignments_pending:1,
  };
}

test("monitoring shows sample denominators and confirmed conclusions", async ({page}) => {
  const errors = []; page.on("pageerror", (e) => errors.push(e.message));
  const requests = [];
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url());
    if (path.pathname === "/api/auth/me") return route.fulfill({ json:{name:"bob",role:"lead",csrf_token:"test"} });
    if (path.pathname === "/api/cases") return route.fulfill({json:{items:[],total:0}});
    if (path.pathname === "/api/monitoring/quality") {
      requests.push(path.searchParams.get("days"));
      return route.fulfill({json:{report:report(),outbox_pending:0,refresh_interval_seconds:300}});
    }
    if (path.pathname === "/api/reviews/labels") return route.fulfill({json:{total:1,items:[{
      id:"label-1",transaction_id:"case-1",actor:"alice",outcome:"confirmed_fraud",status:"approved",
      evidence_source:"investigation",evidence_reference:"evidence-123",reason:"Verified transaction",version:1,
    }]}});
    return route.fulfill({status:404,json:{detail:"Not found"}});
  });
  await page.goto("/");
  await page.getByRole("button", {name:"Monitoring & Đánh giá"}).click();
  await expect(page.getByText("80.0% · 8/10",{exact:true})).toBeVisible();
  await page.getByLabel("Khoảng thời gian").selectOption("30");
  await expect.poll(() => requests.includes("30")).toBe(true);
  await page.getByRole("tab",{name:"Retrieval & Brief"}).click();
  await expect(page.getByText("75.0% · 3/4",{exact:true})).toBeVisible();
  await page.getByRole("tab",{name:"Kết luận",exact:true}).click();
  await expect(page.getByText("Verified transaction",{exact:true})).toBeVisible();
  await expect(page.getByText("evidence-123",{exact:false})).toHaveCount(0);
  await expect(page.locator(".adjudication-form")).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("case feedback submits exact job/chunk and retains revision identity", async ({page}) => {
  const submissions = [];
  const c = { id:"case-1", version:2,status:"investigating",priority:"high",assignee:"alice",
    result:{score:.9,transaction:{amt:100,category:"shopping_net"}}, audit:[],
    brief_status:"completed",feedback:[],brief:{job_id:"job-1",index_id:"index-1",model:"test-model",
      summary:"Kiểm tra giao dịch",observations:[],
      checklist:[{action:"Đề nghị xác minh khách hàng",chunk_ids:[42]}],limitations:[],
      citations:[{chunk_id:"unused",document_id:"playbook",heading:"Nguồn không dùng",content:"Không dùng"},
        {chunk_id:42,document_id:"playbook",heading:"Xác minh khách hàng",content:"Nội dung nguồn"}]} };
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/auth/me") return route.fulfill({json:{name:"alice",role:"analyst",csrf_token:"test"}});
    if (path === "/api/cases") return route.fulfill({json:{items:[c],total:1}});
    if (path === "/api/cases/case-1") return route.fulfill({json:c});
    if (path === "/api/cases/case-1/feedback") {
      const body = route.request().postDataJSON(); submissions.push(body);
      c.feedback = [{...body,id:"feedback-1",actor:"alice"}];
      return route.fulfill({json:c.feedback[0]});
    }
    return route.fulfill({status:404,json:{detail:"Not found"}});
  });
  await page.goto("/");
  await page.getByRole("button",{name:"Mở hồ sơ case-1"}).click();
  const form = page.locator("#retrieval-feedback");
  await expect(form.locator('select[name^="chunk-"]')).toHaveCount(1);
  await expect(page.getByText("Nguồn không dùng",{exact:true})).toHaveCount(0);
  await expect(page.locator(".limitations")).toHaveCount(0);
  await page.locator(".sources summary").click();
  await expect(page.locator("#source-0")).toContainText("Xác minh khách hàng");
  await expect(page.locator(".citation-links a")).toHaveAttribute("href", "#source-0");
  await form.locator('[name="chunk-0"]').selectOption("2");
  await form.getByRole("button",{name:"Gửi đánh giá nguồn"}).click();
  await expect(page.getByText("Đã lưu đánh giá.",{exact:false})).toBeVisible();
  expect(submissions[0]).toMatchObject({brief_job_id:"job-1",target:"retrieval",judgments:[{chunk_id:"42",grade:2}],supersedes:null});
  await form.locator('[name="chunk-0"]').selectOption("0");
  await form.getByRole("button",{name:"Cập nhật đánh giá nguồn"}).click();
  await expect.poll(() => submissions.length).toBe(2);
  expect(submissions[1].supersedes).toBe("feedback-1");
});

test("mobile monitoring displays unknown metrics without inventing zero percent", async ({page}) => {
  await page.setViewportSize({width:390,height:844});
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/auth/me") return route.fulfill({json:{name:"alice",role:"analyst",csrf_token:"test"}});
    if (path === "/api/cases") return route.fulfill({json:{items:[],total:0}});
    const d = report(); d.review_precision = ratio(0,0);
    return route.fulfill({json:{report:d,refresh_interval_seconds:300}});
  });
  await page.goto("/");
  await page.getByRole("button",{name:"Monitoring & Đánh giá"}).click();
  await expect(page.getByText("Chưa có đánh giá",{exact:true})).toBeVisible();
  await expect(page.getByRole("button",{name:"Tổng hợp ngay"})).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test("operations shows active alerts and clears them on refresh", async ({page}) => {
  let alerts = ["cases_outbox_stalled", "scoring_latency_high"];
  await page.clock.install();
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/auth/me") return route.fulfill({json:{name:"alice",role:"analyst",csrf_token:"test"}});
    if (path === "/api/cases") return route.fulfill({json:{items:[],total:0}});
    if (path === "/api/monitoring/quality") {
      return route.fulfill({json:{report:report(),outbox_pending:1,alerts,refresh_interval_seconds:300}});
    }
    return route.fulfill({status:404});
  });
  await page.goto("/");
  await page.getByRole("button", {name:"Monitoring & Đánh giá"}).click();
  await page.getByRole("tab", {name:"Vận hành"}).click();
  const notices = page.getByRole("alert");
  await expect(notices.filter({hasText:"Outbox Cases tồn"})).toBeVisible();
  await expect(notices.filter({hasText:"Độ trễ chấm điểm cao"})).toBeVisible();
  alerts = [];
  await page.clock.runFor(31_000);
  await expect(notices).toHaveCount(0);
});

test("analyst claims a Low audit and submits a conclusion without an evidence reference", async ({page}) => {
  const assignment = {id:"low-1",transaction_id:"low-1",status:"pending",assignee:null,
    version:1,probability:.01,result:{transaction:{amt:100,category:"shopping_net"}}};
  let proposed = null;
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/auth/me") return route.fulfill({json:{name:"alice",role:"analyst",csrf_token:"test"}});
    if (path === "/api/cases") return route.fulfill({json:{items:[],total:0}});
    if (path === "/api/monitoring/quality") return route.fulfill({json:{report:report(),refresh_interval_seconds:300}});
    if (path === "/api/reviews/assignments") return route.fulfill({json:{items:[assignment],total:1}});
    if (path === "/api/reviews/labels") return route.fulfill({json:{items:[],total:0}});
    if (path.endsWith("/claim")) {
      Object.assign(assignment,{assignee:"alice",version:2});
      return route.fulfill({json:assignment});
    }
    if (path.endsWith("/labels")) {
      proposed = route.request().postDataJSON(); assignment.status = "submitted";
      return route.fulfill({json:{id:"label-1"}});
    }
    return route.fulfill({status:404,json:{detail:"Unexpected endpoint"}});
  });
  await page.goto("/");
  await page.getByRole("button",{name:"Monitoring & Đánh giá"}).click();
  await page.getByRole("tab",{name:"Kiểm định Low"}).click();
  await page.getByRole("button",{name:"Xem và kiểm định"}).click();
  await expect(page.locator("#assignment-label")).toHaveCount(0);
  await page.getByRole("button",{name:"Nhận kiểm định"}).click();
  await page.getByRole("combobox",{name:"Kết luận",exact:true}).selectOption("legitimate");
  await expect(page.getByLabel("Tham chiếu bằng chứng")).toHaveCount(0);
  await page.getByLabel("Lý do",{exact:true}).fill("Khách hàng xác nhận đã giao dịch");
  await page.getByRole("button",{name:"Xác nhận kết luận"}).click();
  await expect(page.locator(".success")).toContainText("Đã lưu kết luận");
  expect(proposed).toMatchObject({outcome:"legitimate",supersedes:null});
  expect(proposed).not.toHaveProperty("evidence_reference");
});
