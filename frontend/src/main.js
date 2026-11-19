import "./style.css";
import "./workspace.css";
import { bindFeedback, citedSources, feedbackForms } from "./feedback.js";
import { monitoring, resetMonitoring } from "./monitoring.js";

const root = document.querySelector("#app");
const state = {
  csrf: "",
  user: null,
  page: 1,
  total: 0,
  items: [],
  selected: null,
  priority: "",
  status: "",
  assignee: "",
  sort: "priority",
  message: "",
  error: "",
  busy: false,
  refreshing: false,
  refreshPending: false,
  transaction: null,
  screen: "queue",
  simulation: { running: false, results: [], error: "", config: null },
};
const statuses = {
  open: "Mới tiếp nhận",
  investigating: "Đang điều tra",
  awaiting_info: "Chờ thông tin",
  escalated: "Đã chuyển cấp",
  closed: "Đã kết thúc",
};
const priorities = {
  high: "High",
  medium: "Medium",
  exception: "Ngoại lệ",
  low: "Low",
};
const briefStatuses = {
  pending: "Đang tạo brief",
  completed: "Brief sẵn sàng",
  failed: "Brief thất bại",
};
const reviewStatuses = {
  pending: "Chờ xác minh", approved: "Đã xác minh", rejected: "Không chấp nhận",
  disputed: "Cần làm rõ", superseded: "Đã có kết luận mới",
};
const esc = (value) =>
  String(value ?? "—").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const date = (value) => (value ? new Date(value).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" }) : "—");
const score = (value) => (value == null ? "Chưa có" : Number(value).toFixed(4));
const badge = (value) =>
  `<span class="badge ${esc(value)}">${esc(priorities[value] || statuses[value] || value)}</span>`;

async function api(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(state.csrf ? { "X-CSRF-Token": state.csrf } : {}),
      ...options.headers,
    },
  });
  let body;
  try {
    body = await response.json();
  } catch {
    body = { detail: "Dịch vụ chưa sẵn sàng." };
  }
  if (!response.ok) {
    if (response.status === 401) {
      state.user = null;
      state.csrf = "";
    }
    throw new Error(
      response.status === 409
        ? "Hồ sơ đã thay đổi. Tải lại và xem lịch sử trước khi gửi lại."
        : typeof body.detail === "string"
          ? body.detail
          : `Yêu cầu chưa hợp lệ (${response.status}).`,
    );
  }
  return body;
}

function login() {
  root.innerHTML = `<main class="login"><div class="login-hero"><div class="brandmark">FT<span>↗</span><strong>FraudTriage</strong></div>
    <div class="eyebrow">FRAUDTRIAGE / INVESTIGATION WORKSPACE</div>
    <h1>Dữ kiện rõ ràng.<br>Điều tra có căn cứ.</h1>
    <p class="intro">Theo dõi giao dịch cần xem xét, đọc checklist có nguồn và ghi nhận quyết định của chuyên viên.</p>
    <div class="login-principles"><span>01 <b>Ưu tiên hồ sơ</b></span><span>02 <b>Đối chiếu dữ kiện</b></span><span>03 <b>Quyết định có căn cứ</b></span></div></div>
    <form id="login-form" class="login-card"><div class="eyebrow">KHÔNG GIAN LÀM VIỆC</div><h2>Chào mừng trở lại</h2><p class="login-card-intro">Đăng nhập để tiếp tục phiên điều tra của bạn.</p><label for="username">Tên đăng nhập</label>
      <input id="username" name="username" type="text" autocomplete="username" placeholder="analyst hoặc lead" required maxlength="64">
      <label for="password">Mật khẩu</label>
      <input id="password" name="password" type="password" autocomplete="current-password" placeholder="Nhập mật khẩu của bạn" required maxlength="256">
      <button type="submit">Vào không gian điều tra <span>→</span></button>
      ${state.error ? `<p role="alert" class="error">${esc(state.error)}</p>` : ""}
      <small>Đăng nhập bằng tài khoản Analyst hoặc Risk Lead được cấp.</small>
    </form><div class="login-footer">Hỗ trợ con người ra quyết định · Không tự động chặn thanh toán</div></main>`;
  document.querySelector("#login-form").onsubmit = async (event) => {
    event.preventDefault();
    const fields = new FormData(event.target);
    event.target.querySelector("button").disabled = true;
    try {
      state.user = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          username: fields.get("username"),
          password: fields.get("password"),
        }),
      });
      if (!["analyst", "lead"].includes(state.user.role))
        throw new Error("Cần tài khoản Analyst hoặc Risk Lead.");
      state.csrf = state.user.csrf_token;
      state.error = "";
      await refresh();
    } catch (error) {
      state.user = null;
      state.error = error.message;
      login();
    }
  };
}

function chrome() {
  return `<header><a class="wordmark" href="/">FT<span>↗</span> <strong>FraudTriage</strong></a>
    <nav aria-label="Điều hướng chính"><button type="button" class="nav-item ${state.screen === "queue" ? "nav-active" : ""}" data-screen="queue" ${state.screen === "queue" ? 'aria-current="page"' : ""}>Hàng đợi điều tra</button>
      <button type="button" class="nav-item ${state.screen === "simulator" ? "nav-active" : ""}" data-screen="simulator" ${state.screen === "simulator" ? 'aria-current="page"' : ""}>Môi trường mô phỏng</button>
      <button type="button" class="nav-item ${state.screen === "monitoring" ? "nav-active" : ""}" data-screen="monitoring" ${state.screen === "monitoring" ? 'aria-current="page"' : ""}>Monitoring & Đánh giá</button></nav>
    <div class="user"><span class="avatar">${state.user.role === "lead" ? "RL" : "AN"}</span>
      <div>${state.user.role === "lead" ? "Risk Lead" : "Analyst"}<small>${esc(state.user.name)}</small></div>
      <button id="logout" class="quiet">Thoát</button></div></header>`;
}

function shell() {
  if (state.screen === "monitoring") {
    const monitoringUser = state.user;
    monitoring({ root, api, chrome, bindChrome, user: state.user,
      isActive: () => state.user === monitoringUser && state.screen === "monitoring",
      openCase: async (id) => {
        try {
          state.selected = await api(`/cases/${encodeURIComponent(id)}`);
          state.screen = "queue"; state.error = ""; shell();
        } catch {
          try {
            state.transaction = await api(`/transactions/${encodeURIComponent(id)}`);
            state.selected = null; state.screen = "queue"; state.error = ""; shell();
          } catch (error) { state.error = error.message; state.screen = "queue"; shell(); }
        }
      },
    });
    return;
  }
  if (state.screen === "simulator") {
    simulator();
    return;
  }
  root.innerHTML = `${chrome()}<main class="workspace-main"><div class="page-title"><div><div class="eyebrow">REVIEW & INVESTIGATE</div>
      <h1>Hàng đợi điều tra<span class="title-dot">.</span></h1>
      <p>Ưu tiên đúng hồ sơ. Đối chiếu dữ kiện. Ghi nhận từng quyết định.</p></div>
      <button id="refresh" class="secondary">↻ Tải lại</button></div>
    <section class="summary-strip"><div><span>Hồ sơ theo bộ lọc</span><strong>${state.total}</strong></div>
      <div><span>Thứ tự xem xét</span><strong class="summary-text">${state.sort === "newest" ? "Tiếp nhận mới nhất trước" : state.sort === "oldest" ? "Tiếp nhận cũ nhất trước" : "High → Ngoại lệ → Medium"}</strong></div>
      <div><span>Copilot</span><strong class="summary-text"><i class="live-dot"></i> Hoạt động độc lập với scoring</strong></div></section>
    <div id="notice" aria-live="polite">${state.error ? `<p class="error" role="alert">${esc(state.error)}</p>` : ""}
      ${state.message ? `<p class="success">${esc(state.message)}</p>` : ""}</div>
    <div class="panels"><section class="queue panel"><div class="panel-heading"><h2>Hồ sơ cần xem xét</h2><span>${state.total} kết quả</span></div>
      <form id="filters" class="filters"><label>Mức ưu tiên<select name="priority"><option value="">Tất cả mức</option>
      ${["high", "medium", "exception"].map((x) => `<option value="${x}" ${state.priority === x ? "selected" : ""}>${priorities[x]}</option>`).join("")}</select></label>
      <label>Trạng thái<select name="status"><option value="">Tất cả trạng thái</option>
      ${Object.entries(statuses)
        .map(
          ([x, label]) =>
            `<option value="${x}" ${state.status === x ? "selected" : ""}>${label}</option>`,
        )
        .join("")}</select></label>
      <label>Phụ trách<select name="assignee"><option value="">Tất cả</option><option value="${esc(state.user.name)}" ${state.assignee ? "selected" : ""}>Của tôi</option></select></label>
      <label>Sắp xếp<select name="sort">${[["priority", "Theo mức ưu tiên"], ["newest", "Tiếp nhận mới nhất"], ["oldest", "Tiếp nhận cũ nhất"]].map(([value, label]) => `<option value="${value}" ${state.sort === value ? "selected" : ""}>${label}</option>`).join("")}</select></label></form>
      <div class="table-scroll"><table><thead><tr><th>Giao dịch / danh mục</th><th>Ưu tiên</th><th>Score</th><th>Trạng thái</th><th></th></tr></thead>
      <tbody>${
        state.items
          .map(
            (
              c,
            ) => `<tr class="${state.selected?.id === c.id ? "selected" : ""}"><td><strong title="${esc(c.id)}">${esc(c.id)}</strong>
        <small>${esc(c.result.transaction?.category)} · ${date(c.opened_at)}</small></td><td>${badge(c.priority)}</td>
        <td class="mono">${score(c.result.score)}</td><td><span class="status-label">${esc(statuses[c.status])}</span><small>${esc(c.assignee || "Chưa nhận việc")}</small></td>
        <td><button class="open-case quiet" data-id="${esc(c.id)}" aria-label="Mở hồ sơ ${esc(c.id)}">↗</button></td></tr>`,
          )
          .join("") ||
        '<tr><td colspan="5"><div class="empty"><span>◎</span><h3>Chưa có hồ sơ phù hợp</h3><p>Thử đổi bộ lọc hoặc gửi giao dịch từ simulator.</p></div></td></tr>'
      }</tbody></table></div>
      <div class="pagination"><span>Trang ${state.page} / ${Math.max(1, Math.ceil(state.total / 15))}</span><div>
        <button id="prev" class="quiet" ${state.page <= 1 ? "disabled" : ""}>← Trước</button>
        <button id="next" class="quiet" ${state.page * 15 >= state.total ? "disabled" : ""}>Sau →</button></div></div>
    </section><aside class="detail panel" id="detail">${details()}</aside></div>
    <section class="lookup panel"><div><h2>Tra cứu giao dịch</h2><p>Theo dõi trạng thái tiếp nhận và kết quả scoring bằng mã giao dịch.</p></div>
      <form id="lookup"><input name="id" aria-label="Mã giao dịch" placeholder="Transaction ID" required><button class="secondary">Tra cứu →</button></form>
      <div id="transaction-result">${state.transaction ? `<pre>${esc(JSON.stringify(state.transaction, null, 2))}</pre>` : ""}</div></section>
    <footer>FraudTriage · Quyết định thuộc về chuyên viên.<span>Risk score là tín hiệu để xem xét, chưa xác nhận gian lận.</span></footer></main>`;
  bind();
}

function simulator() {
  const sim = state.simulation;
  const config = sim.config || {
    count: 5,
    rate: 2,
    amt: 950,
    category: "shopping_net",
    time: new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
      .toISOString()
      .slice(0, 16),
  };
  root.innerHTML = `${chrome()}<main class="workspace-main simulator-main">
    <div class="page-title"><div><div class="eyebrow">SIMULATION WORKSPACE</div>
      <h1>Môi trường mô phỏng<span class="title-dot">.</span></h1>
      <p>Gửi giao dịch giả lập vào pipeline tiếp nhận và scoring đang chạy.</p></div></div>
    <div class="simulator-grid"><section class="panel simulator-panel"><h2>Cấu hình lượt gửi</h2>
      <p class="simulator-note">Tối đa 20 giao dịch mỗi lượt. Tốc độ thực tế có thể thấp hơn khi mạng hoặc API chậm.</p>
      ${state.user.role === "lead" ? `<form id="simulation-form" class="simulation-form">
        <label>Số giao dịch<input name="count" type="number" min="1" max="20" step="1" value="${esc(config.count)}" required ${sim.running ? "disabled" : ""}></label>
        <label>Tốc độ mục tiêu (giao dịch/giây)<input name="rate" type="number" min="0.2" max="5" step="0.1" value="${esc(config.rate)}" required ${sim.running ? "disabled" : ""}></label>
        <label>Số tiền mẫu<input name="amt" type="number" min="0.01" max="1000000" step="0.01" value="${esc(config.amt)}" required ${sim.running ? "disabled" : ""}></label>
        <label>Danh mục<select name="category" ${sim.running ? "disabled" : ""}>${["shopping_net", "grocery_pos", "gas_transport", "misc_net", "entertainment"].map((item) => `<option value="${item}" ${config.category === item ? "selected" : ""}>${item}</option>`).join("")}</select></label>
        <label class="simulation-wide">Thời gian giao dịch mẫu<input name="time" type="datetime-local" value="${esc(config.time)}" required ${sim.running ? "disabled" : ""}></label>
        <button type="submit" class="simulation-wide" ${sim.running ? "disabled" : ""}>${sim.running ? "Đang gửi…" : "Bắt đầu mô phỏng →"}</button>
      </form>` : `<div class="brief-placeholder">Chỉ Risk Lead được gửi giao dịch giả lập. Analyst có thể xem và xử lý hồ sơ trong hàng đợi điều tra.</div>`}
      <small class="simulator-note">Giao dịch dùng tọa độ mẫu, không chứa thông tin khách hàng thật. Giữ tab mở cho đến khi gửi xong.</small>
    </section><section class="panel simulator-panel" aria-live="polite"><div class="panel-heading simulator-heading"><h2>Kết quả lượt gửi</h2><span>${sim.results.length}${sim.config ? ` / ${sim.config.count}` : ""}</span></div>
      ${sim.error ? `<p role="alert" class="error">${esc(sim.error)}</p>` : ""}
      ${sim.results.length ? `<div class="simulation-results">${sim.results.map((item, index) => `<article><div><strong>${index + 1}. ${esc(item.id)}</strong><span>${esc(item.status)}</span></div>${item.risk ? `<small>Ưu tiên: ${esc(priorities[item.risk] || item.risk)}</small>` : ""}<button type="button" class="quiet simulation-check" data-id="${esc(item.id)}">Xem trạng thái ↗</button></article>`).join("")}</div>` : `<div class="empty"><span>◎</span><h3>Chưa có lượt mô phỏng</h3><p>Chọn cấu hình rồi bắt đầu gửi giao dịch.</p></div>`}
      <p class="simulator-note">Giao dịch được xử lý bất đồng bộ. Hồ sơ cần review sẽ xuất hiện trong hàng đợi điều tra.</p>
    </section></div></main>`;
  bindChrome();
  document.querySelector("#simulation-form")?.addEventListener("submit", runSimulation);
  document.querySelectorAll(".simulation-check").forEach((button) => {
    button.onclick = async () => {
      try {
        const result = await api(`/transactions/${encodeURIComponent(button.dataset.id)}`);
        const item = sim.results.find((entry) => entry.id === button.dataset.id);
        item.status = result.processing;
        item.risk = result.risk;
        sim.error = "";
      } catch (error) {
        sim.error = error.message;
      }
      if (state.user && state.screen === "simulator") simulator();
      else if (!state.user) login();
    };
  });
}

async function runSimulation(event) {
  event.preventDefault();
  const fields = new FormData(event.target);
  const config = {
    count: Number(fields.get("count")),
    rate: Number(fields.get("rate")),
    amt: Number(fields.get("amt")),
    category: fields.get("category"),
    time: fields.get("time"),
  };
  const sim = state.simulation;
  sim.config = config;
  sim.results = [];
  sim.error = "";
  sim.running = true;
  simulator();
  const started = performance.now();
  // A repeated demo starts a fresh history; transactions within it share an account.
  const accountToken = `web-account-${crypto.randomUUID()}`;
  // Use UTC arithmetic only to preserve the form's naive source-local components.
  const sourceTime = Date.parse(`${config.time}Z`);
  for (let index = 0; index < config.count; index++) {
    const delay = started + (index * 1000) / config.rate - performance.now();
    if (delay > 0) await new Promise((resolve) => setTimeout(resolve, delay));
    const id = `web-${crypto.randomUUID()}`;
    try {
      await api("/transactions", {
        method: "POST",
        body: JSON.stringify({
          transaction_id: id,
          // Keep source-local wall time, advancing by one second per transaction.
          trans_date_trans_time: new Date(
            sourceTime + index * 1000,
          ).toISOString().slice(0, 19),
          account_token: accountToken,
          merchant_token: "web-merchant-demo",
          city_token: "web-city-demo",
          gender: "F",
          state: "CA",
          job: "Engineer",
          dob: "1985-06-15",
          city_pop: 100000,
          amt: config.amt,
          category: config.category,
          lat: 10,
          long: 106,
          merch_lat: 11,
          merch_long: 107,
        }),
      });
      sim.results.push({ id, status: "Đã tiếp nhận" });
    } catch (error) {
      sim.error = `Dừng sau ${sim.results.length} giao dịch: ${error.message}`;
      break;
    }
    if (state.screen === "simulator") simulator();
  }
  sim.running = false;
  if (state.user && state.screen === "simulator") simulator();
  else if (!state.user) login();
}

function details() {
  const c = state.selected;
  if (!c)
    return '<div class="empty detail-empty"><span>↗</span><div class="eyebrow">CASE WORKSPACE</div><h2>Chọn một hồ sơ</h2><p>Dữ liệu giao dịch, brief có nguồn và lịch sử điều tra sẽ xuất hiện tại đây.</p></div>';
  const b = c.brief ? { ...c.brief, citations: citedSources(c.brief) } : c.brief,
    tx = c.result.transaction || {};
  const canEdit =
    c.status !== "closed" &&
    (state.user.role === "lead" || c.assignee === state.user.name);
  const actions =
    c.status === "closed"
      ? []
      : [
          "claim",
          ...(canEdit
            ? [
                "note",
                "request_info",
                "escalate",
                ...(c.status !== "escalated" || state.user.role === "lead"
                  ? ["close"]
                  : []),
              ]
            : []),
        ];
  const names = {
    claim: "Nhận việc",
    note: "Ghi chú",
    request_info: "Yêu cầu thông tin",
    escalate: "Chuyển cấp",
    close: "Kết thúc hồ sơ",
  };
  return `<div class="detail-top"><div class="eyebrow">CASE / ${esc(c.id)}</div><h2>Hồ sơ điều tra ${badge(c.priority)}</h2>
    <div class="detail-status">${esc(statuses[c.status])} · ${esc(c.assignee || "Chưa phân công")} · v${c.version}</div></div>
    <div class="facts"><div><span>Số tiền theo nguồn</span><strong>${esc(tx.amt)}</strong></div><div><span>Risk score</span><strong class="mono">${score(c.result.score)}</strong></div>
    <div><span>Danh mục</span><strong>${esc(tx.category)}</strong></div><div><span>Thời gian nguồn</span><strong>${esc(tx.trans_date_trans_time)}</strong></div></div>
    <details class="model-info"><summary>Thông tin scoring & dữ liệu gốc</summary><pre>${esc(JSON.stringify(c.result, null, 2))}</pre></details>
    <section class="brief"><div class="section-heading"><h3>Investigation copilot</h3><span class="brief-state ${esc(c.brief_status)}">${esc(briefStatuses[c.brief_status])}</span></div>
      ${
        c.brief_status === "completed"
          ? `<p class="brief-summary">${esc(b.summary)}</p>
        <h4>Quan sát từ dữ liệu</h4><ul>${b.observations.map((o) => `<li>${esc(o.text)}<small>${esc(o.evidence_paths.join(", "))}</small></li>`).join("")}</ul>
        <h4>Checklist điều tra</h4><ol>${b.checklist
          .map(
            (step) =>
              `<li>${esc(step.action)}<div class="citation-links">${step.chunk_ids
                .map((id) => {
                  const index = b.citations.findIndex((x) => String(x.chunk_id) === String(id));
                  return `<a href="#source-${index}">[${index + 1}]</a>`;
                })
                .join(" ")}</div></li>`,
          )
          .join("")}</ol>
        ${b.limitations.length ? `<div class="limitations"><h4>Giới hạn thông tin</h4><ul>${b.limitations.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
        <details class="sources"><summary>Nguồn tham chiếu · ${b.citations.length} đoạn</summary>${b.citations
          .map(
            (d, i) =>
              `<article id="source-${i}"><h4>[${i + 1}] ${esc(d.document_id)} / ${esc(d.heading)}</h4><p>${esc(d.content)}</p><small>${esc(d.chunk_id)}</small></article>`,
          )
          .join("")}
          <small>Model: ${esc(b.model)} · Prompt: ${esc(b.prompt_version)}<br>Index: ${esc(b.index_id)}</small></details>`
          : `<div class="brief-placeholder">${
              c.brief_status === "failed"
                ? `Không tạo được Brief: ${esc(b.error_reason || b.error || "Không rõ nguyên nhân")}. Bạn vẫn có thể điều tra và ghi nhận quyết định.<button id="retry-brief" type="button" ${state.busy ? "disabled" : ""}>Tạo lại Brief</button>`
                : "Copilot đang xử lý. Bạn có thể tiếp tục review dữ liệu trong lúc chờ."
            }</div>`
      }</section>
    ${feedbackForms(c, state.user)}
    ${
      c.status === "closed"
        ? `<div class="decision">Kết quả chuyên viên: <strong>${esc(c.outcome)}</strong>
          <small>Kết luận dùng cho đánh giá chất lượng: ${esc(reviewStatuses[c.latest_label?.status] || "Chưa có đề xuất xác minh")}</small></div>
          ${state.user.role === "lead" || c.assignee === state.user.name ? `<details class="label-correction"><summary>Bổ sung bằng chứng / điều chỉnh kết luận</summary>
          <form id="label-correction" class="quality-form" data-request-id="${crypto.randomUUID()}">
          <label>Kết luận<select name="outcome"><option value="inconclusive">Chưa đủ căn cứ</option><option value="legitimate">Giao dịch hợp lệ</option><option value="confirmed_fraud">Có gian lận</option></select></label>
          <label>Nguồn bằng chứng<select name="evidence_source"><option value="investigation">Điều tra</option><option value="customer_verification">Xác minh khách hàng</option><option value="chargeback">Đối soát / chargeback</option><option value="other">Nguồn khác</option></select></label>
          <label>Tham chiếu bằng chứng<input name="evidence_reference" minlength="5" maxlength="1000" required></label>
          <label>Lý do<textarea name="reason" minlength="5" maxlength="4000" required></textarea></label><button>Gửi kết luận mới để xác minh</button></form></details>` : ""}`
        : `<section class="actions"><h3>Ghi nhận xử lý</h3><form id="action-form"><label>Thao tác<select name="action">${actions.map((x) => `<option value="${x}">${names[x]}</option>`).join("")}</select></label>
      <label id="outcome-label" hidden>Kết quả<select name="outcome"><option value="inconclusive">Chưa đủ căn cứ</option><option value="legitimate">Hợp lệ theo đánh giá chuyên viên</option><option value="confirmed_fraud">Gian lận theo đánh giá chuyên viên</option></select></label>
      <div id="evidence-fields" hidden><label>Nguồn bằng chứng<select name="evidence_source"><option value="investigation">Điều tra</option><option value="customer_verification">Xác minh khách hàng</option><option value="chargeback">Đối soát / chargeback</option><option value="other">Nguồn khác</option></select></label>
        <label>Tham chiếu bằng chứng<input name="evidence_reference" minlength="5" maxlength="1000" placeholder="Mã hồ sơ xác minh / đối soát"></label>
        <small>Kết luận sẽ được gửi để người khác xác minh trước khi tính chất lượng.</small></div>
      <label>Lý do / ghi chú<textarea name="reason" minlength="5" maxlength="4000" required placeholder="Ghi rõ dữ kiện đã đối chiếu và lý do cho bước tiếp theo…"></textarea></label>
      <button type="submit" ${state.busy ? "disabled" : ""}>${state.busy ? "Đang lưu…" : "Lưu vào hồ sơ →"}</button></form></section>`
    }
    <section class="audit"><h3>Lịch sử xử lý</h3>${c.audit
      .slice()
      .reverse()
      .map(
        (a) =>
          `<article><div><strong>${esc(a.actor)}</strong><span>${esc(a.action)} · v${a.version}</span></div><p>${esc(a.reason)}</p><small>${date(a.at)}</small></article>`,
      )
      .join("")}</section>`;
}

function bindChrome() {
  document.querySelector("#logout").onclick = async () => {
    try {
      await api("/auth/logout", { method: "POST" });
      state.csrf = "";
      state.user = null;
      state.selected = null;
      state.transaction = null;
      state.items = [];
      state.screen = "queue";
      state.simulation = { running: false, results: [], error: "", config: null };
      state.error = "";
      state.message = "";
      resetMonitoring();
      login();
    } catch (error) {
      state.error = error.message;
      if (state.user) shell();
      else login();
    }
  };
  document.querySelectorAll(".nav-item").forEach((button) => {
    button.onclick = () => {
      if (state.screen === button.dataset.screen) return;
      state.screen = button.dataset.screen;
      if (state.screen === "queue") refresh(false);
      else shell();
    };
  });
}

function bind() {
  bindChrome();
  if (state.selected) bindFeedback(state.selected, api, async (message) => {
    state.message = message; await refresh(false);
  });
  document.querySelector("#label-correction")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.target, fields = Object.fromEntries(new FormData(form));
    form.querySelector("button").disabled = true;
    try {
      await api(`/reviews/assignments/${encodeURIComponent(state.selected.id)}/labels`, {
        method: "POST", body: JSON.stringify({ ...fields, request_id: form.dataset.requestId,
          supersedes: state.selected.latest_label?.id || null }),
      });
      state.message = "Đã gửi kết luận mới. Kết luận đã xác minh trước đó được giữ đến khi bản mới được duyệt.";
      await refresh(false);
    } catch (error) { state.error = error.message; shell(); }
  });
  document.querySelector("#refresh").onclick = () => refresh();
  document.querySelector("#filters").onchange = (event) => {
    state[event.target.name] = event.target.value;
    state.page = 1;
    refresh();
  };
  document.querySelector("#prev").onclick = () => {
    state.page--;
    refresh();
  };
  document.querySelector("#next").onclick = () => {
    state.page++;
    refresh();
  };
  document.querySelectorAll(".open-case").forEach(
    (el) =>
      (el.onclick = async () => {
        try {
          state.selected = await api(
            `/cases/${encodeURIComponent(el.dataset.id)}`,
          );
          state.error = "";
          shell();
        } catch (error) {
          state.error = error.message;
          shell();
        }
      }),
  );
  document.querySelector("#lookup").onsubmit = async (event) => {
    event.preventDefault();
    try {
      state.transaction = await api(
        `/transactions/${encodeURIComponent(new FormData(event.target).get("id").trim())}`,
      );
      state.error = "";
    } catch (error) {
      state.error = error.message;
      state.transaction = null;
    }
    shell();
  };
  const retryBrief = document.querySelector("#retry-brief");
  if (retryBrief) retryBrief.onclick = async () => {
    if (state.busy) return;
    const selected = state.selected;
    state.busy = true;
    state.error = "";
    shell();
    try {
      const result = await api(`/cases/${encodeURIComponent(selected.id)}/brief/retry`, {
        method: "POST",
        body: JSON.stringify({ expected_version: selected.version }),
      });
      if (state.selected?.id === selected.id) state.selected = result;
      state.message = "Đã gửi yêu cầu tạo lại Brief.";
    } catch (error) {
      state.error = error.message;
    } finally {
      state.busy = false;
      shell();
    }
  };
  const form = document.querySelector("#action-form");
  if (form) {
    form.elements.action.onchange = () => {
      document.querySelector("#outcome-label").hidden =
        form.elements.action.value !== "close";
      document.querySelector("#evidence-fields").hidden = form.elements.action.value !== "close";
      form.elements.evidence_reference.required = form.elements.action.value === "close";
    };
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (state.busy) return;
      const input = Object.fromEntries(new FormData(form));
      const body = {
        action: input.action,
        reason: input.reason,
        expected_version: state.selected.version,
      };
      if (input.action === "close") {
        body.outcome = input.outcome;
        body.evidence_source = input.evidence_source;
        body.evidence_reference = input.evidence_reference;
      }
      state.busy = true;
      state.error = "";
      state.message = "";
      shell();
      try {
        await api(`/cases/${encodeURIComponent(state.selected.id)}/actions`, {
          method: "POST",
          body: JSON.stringify(body),
        });
        state.message = "Đã lưu thao tác và lịch sử xử lý.";
      } catch (error) {
        state.error = error.message;
      }
      state.busy = false;
      await refresh(false);
    };
  }
}

async function refresh(clearError = true) {
  if (state.refreshing) {
    if (clearError) state.refreshPending = true;
    return;
  }
  state.refreshing = true;
  if (clearError) {
    state.error = "";
    state.message = "";
  }
  try {
    const query = new URLSearchParams({ page: state.page, page_size: 15, sort: state.sort });
    for (const key of ["priority", "status", "assignee"])
      if (state[key]) query.set(key, state[key]);
    const result = await api(`/cases?${query}`);
    state.items = result.items;
    state.total = result.total;
    if (state.selected)
      state.selected = await api(
        `/cases/${encodeURIComponent(state.selected.id)}`,
      );
  } catch (error) {
    state.error = error.message;
  } finally {
    state.refreshing = false;
  }
  if (state.refreshPending && state.user) {
    state.refreshPending = false;
    return refresh();
  }
  if (state.user) shell();
  else login();
}

async function start() {
  sessionStorage.removeItem("fraud-token");
  try {
    state.user = await api("/auth/me");
    state.csrf = state.user.csrf_token || "";
    if (!["analyst", "lead"].includes(state.user.role)) state.user = null;
  } catch {
    state.user = null;
  }
  if (state.user) await refresh();
  else login();
  // Only poll while idle; preserve an analyst's form and version until an explicit reload.
  setInterval(async () => {
    if (
      !state.user ||
      state.selected ||
      state.busy ||
      state.screen !== "queue" ||
      document.hidden ||
      state.error
    )
      return;
    await refresh(false);
  }, 10000);
}
start();
