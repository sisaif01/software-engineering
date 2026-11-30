// Admissions (administrators): record applicants, move them through review and create student accounts.
import { api, esc, formatDate } from "../api.js";
import { badge, formData, run, table } from "./ui.js";

const NEXT = { submitted: ["under_review", "rejected"], under_review: ["accepted", "rejected"], accepted: [], rejected: [] };

export async function render(root, user) {
  const [applicants, departments] = await Promise.all([api.get("/applicants"), api.get("/departments")]);
  const deptName = Object.fromEntries(departments.map((d) => [d.dept_id, d.name]));
  root.innerHTML = `
    <h1>Admissions</h1>
    <section class="card"><h2>New application</h2>
      <form id="applicant-form" class="form-grid">
        <div><label>Full name</label><input name="full_name" required></div>
        <div><label>Email</label><input name="email" type="email" required></div>
        <div><label>Department</label><select name="dept_id"><option value="">–</option>
          ${departments.map((d) => `<option value="${d.dept_id}">${esc(d.name)}</option>`).join("")}</select></div>
        <div class="form-actions"><button class="primary">Add application</button></div>
      </form>
    </section>
    <section class="card"><h2>Applications</h2>
      ${table(["Reference", "Name", "Department", "Received", "Status", ""], applicants.map((a) => [esc(a.application_ref),
        `${esc(a.full_name)}<br><span class="muted">${esc(a.email)}</span>`, esc(deptName[a.dept_id] || "–"), formatDate(a.created_at),
        badge(a.status),
        NEXT[a.status].map((s) => `<button class="small" data-id="${a.applicant_id}" data-status="${s}">${s === "under_review" ? "Start review" : s === "accepted" ? "Accept" : "Reject"}</button>`).join(" ") +
        (a.status === "accepted" && !a.student_id ? `<button class="small primary" data-convert="${a.applicant_id}">Create student account</button>` : "") +
        (a.student_id ? '<span class="muted">Student account created</span>' : "")]), "No applications yet.")}
    </section>`;

  root.querySelector("#applicant-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const d = formData(event.target);
    if (await run(root, () => api.post("/applicants", { ...d, dept_id: d.dept_id ? Number(d.dept_id) : null }))) render(root, user);
  });
  root.querySelectorAll("[data-status]").forEach((b) => b.addEventListener("click", async () => {
    if (await run(root, () => api.post(`/applicants/${b.dataset.id}/status`, { status: b.dataset.status }))) render(root, user);
  }));
  root.querySelectorAll("[data-convert]").forEach((b) => b.addEventListener("click", async () => {
    const password = prompt("Initial password for the new student account (at least 8 characters):");
    if (!password) return;
    if (await run(root, () => api.post(`/applicants/${b.dataset.convert}/convert`, { initial_password: password }))) render(root, user);
  }));
}
