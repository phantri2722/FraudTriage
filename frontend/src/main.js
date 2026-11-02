import "./style.css";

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
  message: "",
  error: "",
  busy: false,
  refreshing: false,
  transaction: null,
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
const esc = (value) =>
  String(value ?? "—").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const date = (value) => (value ? new Date(value).toLocaleString("vi-VN") : "—");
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
  root.innerHTML = `<main class="login"><div class="login-hero"><div class="brandmark">FT<span>↗</span></div>
    <div class="eyebrow">FRAUDTRIAGE / INVESTIGATION WORKSPACE</div>
    <h1>Dữ kiện rõ ràng.<br>Điều tra có căn cứ.</h1>
    <p class="intro">Theo dõi giao dịch cần xem xét, đọc checklist có nguồn và ghi nhận quyết định của chuyên viên.</p></div>
    <form id="login-form" class="login-card"><label for="username">Tên đăng nhập</label>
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

function shell() {
  root.innerHTML = `<header><a class="wordmark" href="/">FT<span>↗</span> <strong>FraudTriage</strong></a>
    <nav><span class="nav-active">Hàng đợi điều tra</span><span class="workspace">Môi trường mô phỏng</span></nav>
    <div class="user"><span class="avatar">${state.user.role === "lead" ? "RL" : "AN"}</span>
      <div>${state.user.role === "lead" ? "Risk Lead" : "Analyst"}<small>${esc(state.user.name)}</small></div>
      <button id="logout" class="quiet">Thoát</button></div></header>
    <main class="workspace-main"><div class="page-title"><div><div class="eyebrow">REVIEW & INVESTIGATE</div>
      <h1>Hàng đợi điều tra<span class="title-dot">.</span></h1>
      <p>Ưu tiên đúng hồ sơ. Đối chiếu dữ kiện. Ghi nhận từng quyết định.</p></div>
      <button id="refresh" class="secondary">↻ Tải lại</button></div>
    <section class="summary-strip"><div><span>Hồ sơ theo bộ lọc</span><strong>${state.total}</strong></div>
      <div><span>Thứ tự xem xét</span><strong class="summary-text">High → Ngoại lệ → Medium</strong></div>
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
      <label>Phụ trách<select name="assignee"><option value="">Tất cả</option><option value="${esc(state.user.name)}" ${state.assignee ? "selected" : ""}>Của tôi</option></select></label></form>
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

function details() {
  const c = state.selected;
  if (!c)
    return '<div class="empty detail-empty"><span>↗</span><div class="eyebrow">CASE WORKSPACE</div><h2>Chọn một hồ sơ</h2><p>Dữ liệu giao dịch, brief có nguồn và lịch sử điều tra sẽ xuất hiện tại đây.</p></div>';
  const b = c.brief,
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
                  const index = b.citations.findIndex((x) => x.chunk_id === id);
                  return `<a href="#source-${index}">[${index + 1}]</a>`;
                })
                .join(" ")}</div></li>`,
          )
          .join("")}</ol>
        <div class="limitations"><h4>Giới hạn thông tin</h4><ul>${b.limitations.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
        <details class="sources"><summary>Nguồn tham chiếu · ${b.citations.length} đoạn</summary>${b.citations
          .map(
            (d, i) =>
              `<article id="source-${i}"><h4>[${i + 1}] ${esc(d.document_id)} / ${esc(d.heading)}</h4><p>${esc(d.content)}</p><small>${esc(d.chunk_id)}</small></article>`,
          )
          .join("")}
          <small>Model: ${esc(b.model)} · Prompt: ${esc(b.prompt_version)}<br>Index: ${esc(b.index_id)}</small></details>`
          : `<div class="brief-placeholder">${
              c.brief_status === "failed"
                ? `Không tạo được brief (${esc(b?.error)}). Bạn vẫn có thể điều tra và ghi nhận quyết định.`
                : "Copilot đang xử lý. Bạn có thể tiếp tục review dữ liệu trong lúc chờ."
            }</div>`
      }</section>
    ${
      c.status === "closed"
        ? `<div class="decision">Kết quả chuyên viên: <strong>${esc(c.outcome)}</strong></div>`
        : `<section class="actions"><h3>Ghi nhận xử lý</h3><form id="action-form"><label>Thao tác<select name="action">${actions.map((x) => `<option value="${x}">${names[x]}</option>`).join("")}</select></label>
      <label id="outcome-label" hidden>Kết quả<select name="outcome"><option value="inconclusive">Chưa đủ căn cứ</option><option value="legitimate">Hợp lệ theo đánh giá chuyên viên</option><option value="confirmed_fraud">Gian lận theo đánh giá chuyên viên</option></select></label>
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

function bind() {
  document.querySelector("#logout").onclick = async () => {
    try {
      await api("/auth/logout", { method: "POST" });
      state.csrf = "";
      state.user = null;
      state.selected = null;
      state.transaction = null;
      state.items = [];
      state.error = "";
      state.message = "";
      login();
    } catch (error) {
      state.error = error.message;
      if (state.user) shell();
      else login();
    }
  };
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
  const form = document.querySelector("#action-form");
  if (form) {
    form.elements.action.onchange = () => {
      document.querySelector("#outcome-label").hidden =
        form.elements.action.value !== "close";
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
      if (input.action === "close") body.outcome = input.outcome;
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
  if (state.refreshing) return;
  state.refreshing = true;
  if (clearError) {
    state.error = "";
    state.message = "";
  }
  try {
    const query = new URLSearchParams({ page: state.page, page_size: 15 });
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
      document.hidden ||
      state.error
    )
      return;
    await refresh(false);
  }, 10000);
}
start();
