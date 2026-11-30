// Attendance: QR check-in for students; sessions, live QR code and reports for faculty.
import { api, esc, formatDate, localInputValue } from "../api.js";
import { badge, flash, run, table } from "./ui.js";

let qrTimer = null;

export async function render(root, user) {
  clearInterval(qrTimer);
  if (user.role === "student") return renderStudent(root);
  return renderFaculty(root, user);
}

// ---------- student ----------
async function renderStudent(root) {
  const [records, summary] = await Promise.all([api.get("/attendance/me"), api.get("/attendance/me/summary")]);
  root.innerHTML = `
    <h1>Attendance</h1>
    <section class="card"><h2>Check in</h2>
      <p class="muted">Scan the QR code shown in class, or type the code below it.</p>
      <video id="scanner" class="hidden" playsinline muted></video>
      <form id="checkin-form">
        <label for="token">Attendance code</label>
        <input id="token" name="token" required autocomplete="off">
        <label><input type="checkbox" id="use-location" style="width:auto"> Share my location for this check-in</label>
        <div class="form-actions">
          <button type="button" id="scan">Scan QR code</button>
          <button class="primary">Check in</button>
        </div>
      </form>
    </section>
    <section class="card"><h2>Summary</h2>
      ${table(["Course", "Sessions", "Attended", "Rate"], summary.map((s) => [`${esc(s.course_code)} ${esc(s.course_title)}`,
        s.sessions, s.attended, `${s.rate_percent}%`]), "No sessions yet.")}
    </section>
    <section class="card"><h2>My records</h2>
      ${table(["Course", "Checked in", "Method", "Status"], records.map((r) => [esc(r.course_code), formatDate(r.check_in),
        esc(r.method.replace("_", " + ")), badge(r.status)]), "No attendance records yet.")}
    </section>`;

  const form = root.querySelector("#checkin-form");
  root.querySelector("#scan").addEventListener("click", () => scan(root, form.token));
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const body = { token: form.token.value.trim() };
    if (root.querySelector("#use-location").checked) {
      try {
        const pos = await new Promise((ok, fail) => navigator.geolocation.getCurrentPosition(ok, fail, { timeout: 10000 }));
        body.latitude = pos.coords.latitude;
        body.longitude = pos.coords.longitude;
      } catch {
        return flash(root, "Location is not available. Allow location access or check in without it.", false);
      }
    }
    if (await run(root, () => api.post("/attendance/check-in", body))) {
      await render(root, { role: "student" });
      flash(root, "Attendance recorded.", true);
    }
  });
}

// Uses the browser's built-in QR reader where available (e.g. Chrome on Android); otherwise students type the code.
async function scan(root, input) {
  if (!("BarcodeDetector" in window) || !navigator.mediaDevices?.getUserMedia) {
    return flash(root, "QR scanning is not supported on this browser. Please type the code shown under the QR image.", false);
  }
  const video = root.querySelector("#scanner");
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  } catch {
    return flash(root, "The camera could not be opened.", false);
  }
  video.srcObject = stream;
  video.classList.remove("hidden");
  await video.play();
  const detector = new BarcodeDetector({ formats: ["qr_code"] });
  const stop = () => { stream.getTracks().forEach((t) => t.stop()); video.classList.add("hidden"); };
  const tick = async () => {
    if (!video.isConnected) return stop();
    const codes = await detector.detect(video).catch(() => []);
    if (codes.length) { input.value = codes[0].rawValue; stop(); input.form.requestSubmit(); return; }
    requestAnimationFrame(tick);
  };
  tick();
}

// ---------- faculty / admin ----------
async function renderFaculty(root, user) {
  const [courses, rooms] = await Promise.all([api.get("/courses/teaching"), api.get("/rooms")]);
  const now = new Date();
  root.innerHTML = `
    <h1>Attendance</h1>
    <section class="card"><h2>Open an attendance session</h2>
      <form id="session-form" class="form-grid">
        <div><label>Course</label><select name="course_id" required>${courses.map((c) => `<option value="${c.course_id}">${esc(c.code)} – ${esc(c.title)}</option>`).join("")}</select></div>
        <div><label>Room</label><select name="room_id"><option value="">–</option>${rooms.map((r) => `<option value="${r.room_id}">${esc(r.building_name)} ${esc(r.room_no)}</option>`).join("")}</select></div>
        <div><label>Start</label><input type="datetime-local" name="start_time" value="${localInputValue(now)}" required></div>
        <div><label>End</label><input type="datetime-local" name="end_time" value="${localInputValue(new Date(now.getTime() + 90 * 60000))}" required></div>
        <div class="form-actions"><button class="primary">Open session</button></div>
      </form>
    </section>
    <section class="card hidden qr-box" id="qr-panel"></section>
    <section class="card"><h2>Sessions</h2>
      <label for="course-filter">Course</label>
      <select id="course-filter">${courses.map((c) => `<option value="${c.course_id}">${esc(c.code)} – ${esc(c.title)}</option>`).join("")}</select>
      <div id="session-list"></div>
    </section>
    <section class="card hidden" id="report"></section>`;

  const form = root.querySelector("#session-form");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const body = { course_id: Number(form.course_id.value), room_id: form.room_id.value ? Number(form.room_id.value) : null,
      start_time: form.start_time.value, end_time: form.end_time.value };
    let session;
    if (await run(root, async () => { session = await api.post("/sessions", body); }, "Session opened.")) {
      showQr(root, session);
      loadSessions(root, root.querySelector("#course-filter").value);
    }
  });
  const filter = root.querySelector("#course-filter");
  filter.addEventListener("change", () => loadSessions(root, filter.value));
  if (courses.length) loadSessions(root, filter.value);
}

async function loadSessions(root, courseId) {
  const list = root.querySelector("#session-list");
  const sessions = await api.get(`/courses/${courseId}/sessions`);
  list.innerHTML = table(["Start", "End", "Status", ""], sessions.map((s) => [formatDate(s.start_time), formatDate(s.end_time),
    badge(s.is_open ? "active" : "inactive"),
    `<button class="small" data-report="${s.session_id}">Report</button>
     ${s.is_open ? `<button class="small" data-qr="${s.session_id}">Show QR</button>
     <button class="small danger" data-close="${s.session_id}">Close</button>` : ""}`]), "No sessions for this course.");
  list.querySelectorAll("[data-qr]").forEach((b) => b.addEventListener("click", () =>
    showQr(root, sessions.find((s) => s.session_id === Number(b.dataset.qr)))));
  list.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", async () => {
    if (await run(root, () => api.post(`/sessions/${b.dataset.close}/close`), "Session closed.")) {
      clearInterval(qrTimer);
      root.querySelector("#qr-panel").classList.add("hidden");
      loadSessions(root, courseId);
    }
  }));
  list.querySelectorAll("[data-report]").forEach((b) => b.addEventListener("click", () => showReport(root, Number(b.dataset.report), courseId)));
}

// The QR code refreshes every few seconds so a photo of it stops working (Risk R7).
function showQr(root, session) {
  const panel = root.querySelector("#qr-panel");
  panel.classList.remove("hidden");
  const refresh = async () => {
    if (!panel.isConnected) return clearInterval(qrTimer);
    try {
      const { token, expires_in_seconds } = await api.get(`/sessions/${session.session_id}/qr`);
      panel.innerHTML = `<h2>${esc(session.course_code)} – scan to check in</h2>
        <img src="/api/sessions/${session.session_id}/qr.svg?t=${Date.now()}" alt="Attendance QR code">
        <p class="qr-token">${esc(token)}</p><p class="muted">Refreshes in ${expires_in_seconds} s</p>`;
    } catch (err) {
      clearInterval(qrTimer);
      panel.innerHTML = `<p class="error">${esc(err.message)}</p>`;
    }
  };
  clearInterval(qrTimer);
  refresh();
  qrTimer = setInterval(refresh, 5000);
}

async function showReport(root, sessionId, courseId) {
  const box = root.querySelector("#report");
  const [records, students] = await Promise.all([api.get(`/sessions/${sessionId}/attendance`), api.get(`/courses/${courseId}/students`)]);
  const byStudent = new Map(records.map((r) => [r.student_id, r]));
  box.classList.remove("hidden");
  box.innerHTML = `<h2>Attendance report</h2>${table(["Student", "Status", "Method", "Change"], students.map((s) => {
    const r = byStudent.get(s.student_id);
    return [`${esc(s.full_name)} <span class="muted">${esc(s.student_number)}</span>`, r ? badge(r.status) : badge("absent"),
      r ? esc(r.method.replace("_", " + ")) : "–",
      `<select data-student="${s.student_id}" data-current="${r ? r.status : ""}" aria-label="Status for ${esc(s.full_name)}">
         <option value="">–</option><option>present</option><option>late</option><option>absent</option></select>`];
  }), "No students enrolled.")}`;
  box.querySelectorAll("select[data-student]").forEach((select) => select.addEventListener("change", async () => {
    if (!select.value) return;
    let reason = null;
    if (select.dataset.current && select.dataset.current !== select.value) {
      reason = prompt("Reason for changing this record:");
      if (!reason) { select.value = ""; return; }
    }
    if (await run(box, () => api.post(`/sessions/${sessionId}/attendance`, { student_id: Number(select.dataset.student), status: select.value, reason }), "Attendance updated.")) {
      showReport(root, sessionId, courseId);
    }
  }));
  box.scrollIntoView({ behavior: "smooth" });
}
