const esc = (value) => String(value ?? "").replace(/[&<>"']/g,
  (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export const reasonNames = {
  wrong_topic: "Sai chủ đề", not_applicable: "Không áp dụng cho case", outdated: "Tài liệu lỗi thời",
  duplicate: "Trùng nội dung", missing_guidance: "Thiếu hướng dẫn", wrong_facts: "Sai dữ kiện",
  unsupported_claim: "Nhận định thiếu căn cứ", missing_steps: "Thiếu bước điều tra", unclear: "Khó hiểu",
};

export function citedSources(brief) {
  const ids = new Set((brief.checklist || []).flatMap((step) => step.chunk_ids.map(String)));
  return (brief.citations || []).filter((source) => ids.has(String(source.chunk_id)));
}

export function feedbackForms(c, user) {
  if (c.brief_status !== "completed" || !c.brief?.job_id) return "";
  if (user.role !== "lead" && c.assignee !== user.name)
    return '<p class="muted">Nhận hồ sơ để gửi đánh giá nguồn và brief.</p>';
  const previous = (target) => (c.feedback || []).find((f) => f.actor === user.name
    && f.target === target && f.brief_job_id === c.brief.job_id);
  const b = previous("brief"), r = previous("retrieval");
  return `<section class="feedback-section"><h3>Đánh giá để cải thiện Copilot</h3>
    <p>Đánh giá riêng nội dung brief và từng nguồn. Bạn có thể cập nhật; lịch sử vẫn được giữ.</p>
    <form id="brief-feedback" class="quality-form" data-previous="${esc(b?.id)}">
      <label>Brief có hữu ích không?<select name="helpful" required>
        <option value="">Chọn đánh giá</option><option value="true" ${b?.helpful === true ? "selected" : ""}>Hữu ích</option>
        <option value="false" ${b?.helpful === false ? "selected" : ""}>Chưa hữu ích</option></select></label>
      <label>Vấn đề nếu có<select name="reason"><option value="">Không có</option>
        ${["wrong_facts", "unsupported_claim", "missing_steps", "unclear"].map((key) =>
          `<option value="${key}" ${b?.reasons.includes(key) ? "selected" : ""}>${reasonNames[key]}</option>`).join("")}</select></label>
      <label>Nhận xét<textarea name="comment" maxlength="4000">${esc(b?.comment)}</textarea></label>
      <button type="submit" class="secondary">${b ? "Cập nhật" : "Gửi"} đánh giá brief</button>
    </form>
    <form id="retrieval-feedback" class="quality-form" data-previous="${esc(r?.id)}">
      <h4>Nguồn có phù hợp với hồ sơ này không?</h4>
      ${citedSources(c.brief).map((d, i) => {
        const old = r?.judgments.find((j) => j.chunk_id === String(d.chunk_id));
        return `<label><a href="#source-${i}">[${i+1}] ${esc(d.heading || d.document_id)}</a>
          <select name="chunk-${i}"><option value="">Chưa đánh giá</option>
          ${[[2, "Phù hợp, hỗ trợ trực tiếp"], [1, "Liên quan một phần"], [0, "Không phù hợp"]]
            .map(([grade, label]) => `<option value="${grade}" ${old?.grade === grade ? "selected" : ""}>${label}</option>`).join("")}
          </select></label>`;
      }).join("")}
      <label>Có thiếu hướng dẫn cần thiết không?<select name="missing_guidance">
        ${[["unknown", "Chưa rõ"], ["no", "Không"], ["yes", "Có"]].map(([value, label]) =>
          `<option value="${value}" ${r?.missing_guidance === value ? "selected" : ""}>${label}</option>`).join("")}</select></label>
      <label>Vấn đề nếu có<select name="reason"><option value="">Không có</option>
        ${["wrong_topic", "not_applicable", "outdated", "duplicate", "missing_guidance"].map((key) =>
          `<option value="${key}" ${r?.reasons.includes(key) ? "selected" : ""}>${reasonNames[key]}</option>`).join("")}</select></label>
      <label>Hướng dẫn còn thiếu / nhận xét<textarea name="comment" maxlength="4000">${esc(r?.comment)}</textarea></label>
      <button type="submit" class="secondary">${r ? "Cập nhật" : "Gửi"} đánh giá nguồn</button>
    </form><p id="feedback-notice" role="status"></p></section>`;
}

export function bindFeedback(c, api, reload) {
  for (const target of ["brief", "retrieval"]) {
    const form = document.querySelector(`#${target}-feedback`);
    if (!form) continue;
    // Keep one request ID across network retries; changed contents get a new key.
    let requestId = crypto.randomUUID(), previousPayload = "";
    form.onsubmit = async (event) => {
      event.preventDefault();
      const fields = new FormData(form);
      const body = { brief_job_id: c.brief.job_id, target,
        reasons: fields.get("reason") ? [fields.get("reason")] : [],
        comment: fields.get("comment"), supersedes: form.dataset.previous || null };
      if (target === "brief") body.helpful = fields.get("helpful") === "true";
      else {
        body.missing_guidance = fields.get("missing_guidance");
        body.judgments = citedSources(c.brief).flatMap((d, i) => fields.get(`chunk-${i}`) === "" ? []
          : [{ chunk_id: String(d.chunk_id), grade: Number(fields.get(`chunk-${i}`)) }]);
      }
      const serialized = JSON.stringify(body);
      if (previousPayload && previousPayload !== serialized) requestId = crypto.randomUUID();
      previousPayload = serialized;
      body.request_id = requestId;
      const button = form.querySelector("button");
      button.disabled = true;
      const notice = document.querySelector("#feedback-notice");
      try {
        await api(`/cases/${encodeURIComponent(c.id)}/feedback`, { method: "POST", body: JSON.stringify(body) });
        await reload("Đã lưu đánh giá. Số liệu tổng hợp cập nhật sau vài phút.");
      } catch (error) {
        notice.textContent = error.message;
        button.disabled = false;
      }
    };
  }
}
