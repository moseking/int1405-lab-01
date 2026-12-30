"use strict";

const el = id => document.getElementById(id);
const form = el("register");
const fields = ["username", "email", "password", "confirm_password"];
const modes = ["traditional", "local"];
const totals = {attempts: 0, sent: 0, blocked: 0, received: 0};
let mode = "traditional";
let busy = false;

function validate(data) {
  const errors = {};
  if (!data.username.trim()) errors.username = "Hãy nhập tên người dùng.";
  if (!/^[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+$/.test(data.email.trim()))
    errors.email = "Email cần có dạng ten@example.org.";
  if (Array.from(data.password).length < 8)
    errors.password = "Mật khẩu cần ít nhất 8 ký tự.";
  if (!data.confirm_password || data.confirm_password !== data.password)
    errors.confirm_password = "Mật khẩu xác nhận chưa khớp.";
  return errors;
}

function showErrors(errors) {
  for (const name of fields) {
    el(name + "-error").textContent = errors[name] || "";
    el(name).setAttribute("aria-invalid", String(Boolean(errors[name])));
  }
}

function notice(state, title, message) {
  el("result").dataset.state = state;
  el("status").textContent = title;
  el("message").textContent = message;
}

function renderMetrics(row = {}) {
  for (const [key, value] of Object.entries(totals)) el(key).textContent = value;
  const time = (n, digits) => n == null ? "—" : n.toFixed(digits) + " ms";
  el("feedback").textContent = time(row.feedback_ms, 2);
  el("http").textContent = time(row.http_ms, 2);
  el("processing").textContent = time(row.processing_ms, 4);
  el("send-time").textContent = row.sent_at?.slice(11, 23) || "—";
  el("receive-time").textContent = row.received_at?.slice(11, 23) || "—";
}

function ready() {
  showErrors({});
  renderMetrics();
  notice("", mode === "local" ? "Kiểm tra trước tại Client" : "Kiểm tra tại Server",
    mode === "local" ? "Chỉ gửi khi cả bốn trường đều hợp lệ." : "Mỗi lượt thử đều gửi một yêu cầu HTTP.");
}

for (const name of modes) {
  el(name).onclick = () => {
    mode = name;
    modes.forEach(m => el(m).setAttribute("aria-pressed", String(m === mode)));
    ready();
  };
}
el("reset").onclick = () => {
  for (const key of Object.keys(totals)) totals[key] = 0;
  ready();
};
el("sample").onclick = () => {
  el("username").value = "ngocanh";
  el("email").value = "anh@example.org";
  el("password").value = el("confirm_password").value = "Lab01-demo";
  ready();
};
form.oninput = ready;
el("delay").onchange = ready;

function lock(value) {
  busy = value;
  document.querySelectorAll("button, select").forEach(item => item.disabled = value);
  for (const name of fields) el(name).readOnly = value;
}

async function post(data, row) {
  const body = JSON.stringify(data);
  row.sent_at = new Date().toISOString();
  row.sent = 1;
  totals.sent++;
  const start = performance.now();
  const response = await fetch("/api/register", {
    method: "POST", headers: {"Content-Type": "application/json"}, body,
    signal: AbortSignal.timeout(8000)
  });
  const raw = await response.text();
  row.http_ms = performance.now() - start;
  row.received_at = new Date().toISOString();
  row.status = response.status;
  const reply = JSON.parse(raw);
  if (Number.isInteger(reply.arrival_id)) {
    totals.received++;
    row.arrival_id = reply.arrival_id;
    row.processing_ms = reply.processing_ms;
  }
  showErrors(reply.errors);
  row.error_fields = Object.keys(reply.errors);
  notice(reply.ok ? "ok" : "error", "Server · HTTP " + response.status,
    reply.ok ? "Dữ liệu hợp lệ. Không tạo tài khoản thật." :
      reply.errors.form || "Server từ chối dữ liệu. Hãy sửa các ô báo lỗi.");
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (busy) return;
  const start = performance.now();
  const data = Object.fromEntries(new FormData(form));
  data.delay_ms = Number(el("delay").value);
  totals.attempts++;
  const row = {
    mode, delay_ms: data.delay_ms, sent: 0, blocked: 0, arrival_id: null,
    sent_at: null, received_at: null, http_ms: null, processing_ms: null,
    status: null, error_fields: []
  };
  lock(true);
  try {
    const errors = mode === "local" ? validate(data) : {};
    showErrors(errors);
    if (Object.keys(errors).length) {
      row.blocked = 1;
      totals.blocked++;
      row.error_fields = Object.keys(errors);
      notice("local", "Client đã chặn yêu cầu", "Có lỗi định dạng. Không gửi HTTP đến Server.");
    } else {
      notice("", "Đang chờ Server…", "Độ trễ mô phỏng " + data.delay_ms + " ms.");
      await post(data, row);
    }
  } catch (error) {
    row.failure = error.name;
    notice("error", "Chưa xác nhận được kết quả", "Kiểm tra kết nối hoặc phản hồi của Server.");
  } finally {
    // Stop after writing the outcome and field messages, before painting/counter updates.
    row.feedback_ms = performance.now() - start;
    renderMetrics(row);
    lock(false);
    // No form values are exposed to the measurement harness.
    window.dispatchEvent(new CustomEvent("registration-result", {detail: row}));
  }
});
ready();
