import { reasonNames } from "./feedback.js";

const esc = (value) => String(value ?? "—").replace(/[&<>"']/g,
  (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const date = (value) => value ? new Date(value).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" }) : "—";
const outcomes = { confirmed_fraud: "Có gian lận", legitimate: "Giao dịch hợp lệ", inconclusive: "Chưa đủ căn cứ" };
const statuses = { pending: "Chờ xử lý", approved: "Đã xác minh", rejected: "Không chấp nhận",
  disputed: "Cần làm rõ", submitted: "Chờ xác minh", completed: "Hoàn tất", superseded: "Đã có kết luận mới" };
const sources = { investigation: "Kết quả điều tra", customer_verification: "Xác minh khách hàng",
  chargeback: "Đối soát / chargeback", other: "Nguồn khác" };
const view = { days: 7, tab: "fraud", page: 1, selected: null, latestLabel: null,
  data: null, error: "", message: "", loading: false, labelFilter: "pending", request: 0 };

function rate(metric) {
  if (!metric?.denominator) return "Chưa có đánh giá";
  return `${(metric.value*100).toFixed(1)}% · ${metric.numerator}/${metric.denominator}`;
}
const card = (title, value, note="") => `<article class="quality-card"><span>${esc(title)}</span>
  <strong>${esc(value)}</strong>${note ? `<small>${esc(note)}</small>` : ""}</article>`;

export function resetMonitoring() {
  Object.assign(view, { selected: null, latestLabel: null, data: null, error: "", message: "", page: 1 });
  view.request++;
}

export async function monitoring({ root, api, chrome, bindChrome, user, openCase, isActive }) {
  const active = () => user && isActive();
  function paint() {
    if (!active()) return;
    const d = view.data?.quality?.report;
    const pages = Math.max(1, Math.ceil((view.data?.list?.total || 0)/20));
    root.innerHTML = `${chrome()}<main class="workspace-main monitoring-main">
      <div class="page-title"><div><div class="eyebrow">THEO DÕI SAU TRIỂN KHAI</div>
        <h1>Monitoring & Đánh giá<span class="title-dot">.</span></h1>
        <p>Theo dõi chất lượng và xem lại phản hồi của chuyên viên.</p></div>
        <button id="monitoring-reload" class="secondary" ${view.loading ? "disabled" : ""}>Tải lại</button></div>
      <div class="monitoring-toolbar"><label>Khoảng thời gian<select id="quality-days">
        ${[7,30,90].map((days) => `<option value="${days}" ${view.days === days ? "selected" : ""}>${days} ngày gần nhất</option>`).join("")}</select></label>
        <small>${d ? `Số liệu cập nhật: ${date(d.generated_at)} · Theo thời điểm nhận kết quả scoring` : "Chưa có báo cáo tổng hợp."}</small>
        ${user.role === "lead" ? '<button id="quality-refresh" class="quiet">Tổng hợp ngay</button>' : ""}</div>
      <div class="quality-tabs" role="tablist" aria-label="Nội dung monitoring">
        ${[["fraud","Fraud"],["rag","Retrieval & Brief"],["operations","Vận hành"],["labels","Duyệt kết luận"],["assignments","Kiểm định Low"],["feedback","Phản hồi"]]
          .map(([key,label]) => `<button role="tab" aria-selected="${view.tab === key}" data-quality-tab="${key}" class="${view.tab === key ? "nav-active" : "quiet"}">${label}</button>`).join("")}</div>
      ${view.error ? `<p class="error" role="alert">${esc(view.error)}</p>` : ""}
      ${view.message ? `<p class="success" role="status">${esc(view.message)}</p>` : ""}
      ${view.loading ? '<p role="status">Đang tải…</p>' : ""}
      ${d && Date.now()-Date.parse(d.generated_at) > (view.data.quality.refresh_interval_seconds*3+60)*1000
        ? '<p class="error">Báo cáo đã lâu chưa cập nhật. Kiểm tra tiến trình tổng hợp.</p>' : ""}
      ${renderTab(d)}
      ${["labels", "assignments", "feedback"].includes(view.tab) ? `<div class="pagination">
        <span>Trang ${view.page}/${pages} · ${view.data?.list?.total || 0} kết quả · Danh sách toàn bộ thời gian</span>
        <div><button id="quality-prev" class="quiet" ${view.page <= 1 ? "disabled" : ""}>← Trước</button>
        <button id="quality-next" class="quiet" ${view.page >= pages ? "disabled" : ""}>Sau →</button></div></div>` : ""}
      ${view.selected ? renderAssignment(user) : ""}
    </main>`;
    bindChrome();
    document.querySelector("#monitoring-reload").onclick = load;
    document.querySelector("#quality-days").onchange = (e) => { view.days = Number(e.target.value); load(); };
    document.querySelectorAll("[data-quality-tab]").forEach((button) => button.onclick = () => {
      view.tab = button.dataset.qualityTab; view.page = 1; view.selected = null; load();
    });
    document.querySelector("#quality-prev")?.addEventListener("click", () => { view.page--; load(); });
    document.querySelector("#quality-next")?.addEventListener("click", () => { view.page++; load(); });
    document.querySelector("#quality-label-filter")?.addEventListener("change", (e) => {
      view.labelFilter = e.target.value; view.page = 1; load();
    });
    document.querySelector("#quality-refresh")?.addEventListener("click", async (event) => {
      event.target.disabled = true;
      try { await api("/monitoring/refresh", { method: "POST" }); view.message = "Đã tổng hợp số liệu mới."; }
      catch (error) { view.error = error.message; }
      await load(false);
    });
    document.querySelectorAll("[data-open-case]").forEach((button) => button.onclick = () => openCase(button.dataset.openCase));
    document.querySelectorAll("[data-assignment]").forEach((button) => button.onclick = async () => {
      view.selected = view.data.list.items.find((row) => row.id === button.dataset.assignment);
      view.latestLabel = null;
      try {
        const labels = await api(`/reviews/labels?transaction_id=${encodeURIComponent(view.selected.id)}&page_size=1`);
        view.latestLabel = labels.items[0] || null; view.error = "";
      } catch (error) { view.error = error.message; view.selected = null; }
      paint();
    });
    document.querySelector("#assignment-claim")?.addEventListener("click", async (event) => {
      event.target.disabled = true;
      try {
        view.selected = await api(`/reviews/assignments/${encodeURIComponent(view.selected.id)}/claim`, {
          method: "POST", body: JSON.stringify({ expected_version: view.selected.version }),
        }); view.error = "";
      } catch (error) { view.error = error.message; }
      paint();
    });
    document.querySelector("#assignment-label")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const fields = Object.fromEntries(new FormData(event.target));
      const button = event.target.querySelector("button"); button.disabled = true;
      try {
        await api(`/reviews/assignments/${encodeURIComponent(view.selected.id)}/labels`, {
          method: "POST", body: JSON.stringify({ ...fields, request_id: event.target.dataset.requestId,
            supersedes: view.latestLabel?.id || null }),
        });
        view.selected = null; view.message = "Đã gửi kết luận, đang chờ người khác xác minh."; await load();
      } catch (error) { view.error = error.message; paint(); }
    });
    document.querySelectorAll(".adjudication-form").forEach((form) => form.onsubmit = async (event) => {
      event.preventDefault();
      form.querySelector("button").disabled = true;
      const row = view.data.list.items.find((item) => item.id === form.dataset.id);
      const fields = Object.fromEntries(new FormData(form));
      try {
        await api(`/reviews/labels/${encodeURIComponent(row.id)}/adjudications`, {
          method: "POST", body: JSON.stringify({ ...fields, expected_version: row.version }),
        }); view.message = "Đã lưu kết quả xác minh. Báo cáo sẽ cập nhật trong lần tổng hợp tiếp theo.";
      } catch (error) { view.error = error.message; }
      await load(false);
    });
  }
  async function load(clearError = true) {
    const request = ++view.request;
    view.loading = true;
    if (clearError) view.error = "";
    paint();
    const tab = view.tab, days = view.days, page = view.page;
    try {
      const listPath = tab === "labels" ? `/reviews/labels?page=${page}${view.labelFilter ? `&status=${view.labelFilter}` : ""}`
        : ["assignments", "feedback"].includes(tab) ? `/reviews/${tab}?page=${page}` : null;
      const [quality, list] = await Promise.all([
        api(`/monitoring/quality?days=${days}`), listPath ? api(listPath) : Promise.resolve(null),
      ]);
      if (request !== view.request) return;
      if (view.tab === tab && view.days === days) view.data = { quality, list };
    } catch (error) { if (request === view.request) view.error = error.message; }
    if (request !== view.request) return;
    view.loading = false; paint();
  }
  function renderTab(d) {
    const list = view.data?.list?.items || [];
    if (["fraud","rag","operations"].includes(view.tab) && !d)
      return '<section class="panel quality-empty">Báo cáo sẽ xuất hiện sau lần tổng hợp đầu tiên (thường trong 5 phút). Lead có thể chọn “Tổng hợp ngay”.</section>';
    if (view.tab === "fraud") return `<div class="quality-grid">
      ${card("Giao dịch đã xử lý", d.predictions)}${card("Đã xác minh kết luận", rate(d.label_coverage))}
      ${card("Cảnh báo đúng trong số đã xác minh", rate(d.review_precision))}
      ${card("Cảnh báo sai trong số đã xác minh", rate(d.false_alert_share))}
      ${card("Fraud trong mẫu Low đã xác minh", rate(d.low_fraud_sample), "Chỉ áp dụng cho mẫu đã kiểm định")}
      ${card("Kết luận chờ làm rõ / xác minh", d.labels_pending)}</div>
      <p class="quality-note">${esc(d.recall_note)} Kết quả còn tạm thời khi nhãn chưa đầy đủ. Thống kê nhóm được review có thể thiên lệch.</p>
      <section class="panel quality-table"><h2>Theo phiên bản model và ngưỡng cảnh báo</h2>
      <div class="table-scroll"><table><thead><tr><th>Model / ngưỡng</th><th>Giao dịch</th><th>Đã xác minh</th><th>Cảnh báo đúng / sai</th><th>Fraud trong Low</th></tr></thead><tbody>
      ${d.cohorts.map((c) => `<tr><td>${esc(c.model_version)}<small>${esc(c.routing_version)}</small></td><td>${c.predictions}</td><td>${c.verified}</td><td>${c.tp} / ${c.fp}</td><td>${c.fn}</td></tr>`).join("") || '<tr><td colspan="5">Chưa có dữ liệu.</td></tr>'}
      </tbody></table></div></section>`;
    if (view.tab === "rag") return `<div class="quality-grid">
      ${card("Brief tạo thành công", d.briefs_completed)}${card("Brief có đánh giá", d.briefs_rated)}
      ${card("Brief hữu ích", rate(d.helpful))}${card("Nguồn liên quan", rate(d.relevant_sources))}
      ${card("Nguồn hỗ trợ trực tiếp", rate(d.direct_sources))}${card("Báo thiếu hướng dẫn", d.missing_guidance_reports)}</div>
      <p class="quality-note">${esc(d.source_rating_note)} Một brief có thể được nhiều người chấm. Phản hồi tự nguyện có thể chưa đại diện cho mọi người dùng.</p>
      <section class="panel quality-table"><h2>Vấn đề được phản ánh</h2>${Object.entries(d.reasons).map(([key,count]) =>
        `<p>${esc(reasonNames[key] || key)} <strong>${count}</strong></p>`).join("") || '<p>Chưa có phản hồi về lỗi.</p>'}</section>
      <section class="panel quality-table"><h2>Đánh giá tự động trên brief đã phục vụ</h2>
        ${view.data.quality.judge ? `<p>Lần chấm: ${date(view.data.quality.judge.generated_at)} · Judge: ${esc(view.data.quality.judge.identity.judge_model)}</p>
          <p>${view.data.quality.judge.summary.ragas_completed}/${view.data.quality.judge.summary.cases} mẫu chấm đủ; ${view.data.quality.judge.judge_error_count} lỗi chấm.</p>
          ${Object.entries(view.data.quality.judge.summary).filter(([key]) => key.startsWith("ragas_") && key !== "ragas_completed").map(([key,value]) =>
            `<p>${esc(({ ragas_faithfulness: "Mức có căn cứ", ragas_response_relevancy: "Mức đáp ứng yêu cầu", ragas_context_precision_without_reference: "Độ phù hợp nguồn (ước lượng)", ragas_context_relevance: "Độ liên quan ngữ cảnh" })[key] || key)}: <strong>${value == null ? "Chưa có điểm" : Number(value).toFixed(3)}</strong></p>`).join("")}`
          : '<p>Chưa có lượt chấm tự động. Phản hồi chuyên viên vẫn được tổng hợp bình thường.</p>'}
        <small>Điểm judge là tín hiệu bổ sung. Mẫu và thời gian chấm có thể khác bộ lọc báo cáo hiện tại.</small></section>`;
    if (view.tab === "operations") return `<div class="quality-grid">
      ${card("Giao dịch chưa chấm được", d.unscored)}${card("Brief thất bại", d.briefs_failed)}
      ${card("Scoring p95", d.scoring_p95_ms == null ? "Chưa có dữ liệu" : `${Math.round(d.scoring_p95_ms)} ms`, "Từ tiếp nhận đến chấm xong")}
      ${card("Brief p95", d.brief_p95_ms == null ? "Chưa có dữ liệu" : `${(d.brief_p95_ms/1000).toFixed(1)} giây`)}
      ${card("Outbox Cases chờ gửi", view.data.quality.outbox_pending)}${card("Mẫu Low chưa hoàn tất", d.assignments_pending)}</div>
      <p class="quality-note">Chỉ số từ kết quả đã nhận. Khi worker ngừng chạy, cần xem thêm heartbeat, queue và cảnh báo Prometheus; số lỗi thấp chưa có nghĩa hệ thống đang hoạt động.</p>
      ${d.usage ? `<section class="panel quality-table"><h2>Token và chi phí ghi nhận</h2>
        <p>${d.usage.input_tokens.toLocaleString("vi-VN")} token đầu vào · ${d.usage.output_and_thought_tokens.toLocaleString("vi-VN")} token đầu ra và suy luận · ${d.usage.captured_calls} lượt gọi có thông tin sử dụng.</p>
        <p>Chi phí ước tính: <strong>${d.usage.estimated_usd == null ? "Chưa cấu hình bảng giá" : `$${d.usage.estimated_usd.toFixed(4)} USD`}</strong> · ${d.usage.priced_calls}/${d.usage.captured_calls} lượt có giá.</p>
        <small>Chỉ tính lượt sinh brief và xếp hạng nguồn có ghi nhận token. Chưa gồm embedding, judge, lỗi thiếu usage hoặc các lần retry không lưu được; đây chưa phải tổng hóa đơn.</small></section>` : ""}`;
    if (view.tab === "labels") return `<section class="panel quality-table"><h2>Xác minh kết luận fraud</h2>
      <label>Trạng thái<select id="quality-label-filter">${[["pending","Chờ xử lý"],["disputed","Cần làm rõ"],["approved","Đã xác minh"],["rejected","Không chấp nhận"],["","Tất cả"]].map(([value,label]) => `<option value="${value}" ${view.labelFilter === value ? "selected" : ""}>${label}</option>`).join("")}</select></label>
      <p>Lead kiểm tra bằng chứng trước khi duyệt. Người đưa ra kết luận không tự xác minh kết luận của mình.</p>
      ${list.map((r) => `<article class="quality-review"><h3>${esc(r.transaction_id)} · ${esc(outcomes[r.outcome])}</h3>
        <p>${esc(r.actor)} · ${date(r.created_at)} · ${esc(statuses[r.status])}</p>
        <p>${esc(sources[r.evidence_source])}: ${esc(r.evidence_reference)}</p><p>${esc(r.reason)}</p>
        <button data-open-case="${esc(r.transaction_id)}" class="quiet">Xem hồ sơ / dữ kiện</button>
        ${user.role === "lead" && r.actor !== user.name && ["pending","disputed"].includes(r.status)
          ? `<form class="adjudication-form quality-form" data-id="${esc(r.id)}"><label>Kết quả xác minh<select name="decision">
            <option value="approved">Chấp nhận kết luận</option><option value="disputed">Cần làm rõ thêm</option><option value="rejected">Không chấp nhận</option></select></label>
            <label>Lý do xác minh<textarea name="reason" minlength="5" maxlength="4000" required></textarea></label><button>Lưu xác minh</button></form>` : ""}
      </article>`).join("") || '<p>Chưa có kết luận ở trạng thái này.</p>'}</section>`;
    if (view.tab === "assignments") return `<section class="panel quality-table"><h2>Kiểm định giao dịch Low</h2>
      <p>Mẫu ngẫu nhiên giúp tìm fraud bị bỏ sót. Kết luận ở đây không đổi risk gốc.</p>
      ${list.map((r) => `<article class="quality-review"><strong>${esc(r.id)}</strong>
        <p>${esc(statuses[r.status])} · ${esc(r.assignee || "Chưa phân công")} · Xác suất chọn ${(r.probability*100).toFixed(2)}%</p>
        <button class="secondary" data-assignment="${esc(r.id)}">Xem và kiểm định</button></article>`).join("") || '<p>Chưa có mẫu Low được chọn. Mặc định lấy ngẫu nhiên 1% giao dịch Low mới.</p>'}</section>`;
    return `<section class="panel quality-table"><h2>Phản hồi gần đây</h2><p>Gồm cả lịch sử cập nhật; số liệu tổng hợp chỉ tính bản mới nhất của mỗi người trên mỗi brief.</p>
      ${list.map((r) => `<article class="quality-review"><h3>${esc(r.transaction_id)} · ${r.target === "brief" ? "Brief" : "Nguồn retrieval"}</h3>
        <p>${esc(r.actor)} · ${date(r.created_at)}${r.supersedes ? " · Bản cập nhật" : ""}</p>
        <p>${r.target === "brief" ? (r.helpful ? "Hữu ích" : "Chưa hữu ích") : `${r.judgments.length} đoạn được chấm${r.missing_guidance === "yes" ? " · Có thiếu hướng dẫn" : ""}`}</p>
        <p>${esc(r.reasons.map((key) => reasonNames[key] || key).join(", "))}</p><p>${esc(r.comment)}</p>
        <button class="quiet" data-open-case="${esc(r.transaction_id)}">Mở hồ sơ</button></article>`).join("") || '<p>Chưa có phản hồi.</p>'}</section>`;
  }
  // Refresh after a navigation; do not keep sensitive records across logout.
  await load();
}

function renderAssignment(user) {
  const r = view.selected;
  const canEdit = r.status !== "completed" && (r.assignee === user.name || user.role === "lead");
  return `<section class="panel quality-table"><h2>Kiểm định ${esc(r.id)}</h2>
    <p>${esc(statuses[r.status])} · ${esc(r.assignee || "Chưa phân công")}</p>
    <pre>${esc(JSON.stringify(r.result.transaction || {}, null, 2))}</pre>
    ${r.status !== "completed" ? `<button id="assignment-claim" class="secondary">Nhận kiểm định</button>` : ""}
    ${canEdit ? `<form id="assignment-label" class="quality-form" data-request-id="${crypto.randomUUID()}">
      <label>Kết luận<select name="outcome" required><option value="">Chọn kết luận</option>${Object.entries(outcomes).map(([key,label]) => `<option value="${key}">${label}</option>`).join("")}</select></label>
      <label>Nguồn bằng chứng<select name="evidence_source">${Object.entries(sources).map(([key,label]) => `<option value="${key}">${label}</option>`).join("")}</select></label>
      <label>Tham chiếu bằng chứng<input name="evidence_reference" minlength="5" maxlength="1000" required placeholder="Mã hồ sơ xác minh / đối soát"></label>
      <label>Lý do<textarea name="reason" minlength="5" maxlength="4000" required></textarea></label><button>Gửi kết luận để xác minh</button>
    </form>` : ""}</section>`;
}
