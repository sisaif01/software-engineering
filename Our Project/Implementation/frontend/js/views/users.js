// User management (administrators): search, create and deactivate accounts.
import { api, esc } from "../api.js";
import { badge, formData, run, table } from "./ui.js";

export async function render(root, user, query = "") {
  const [users, departments] = await Promise.all([api.get(`/users${query ? `?q=${encodeURIComponent(query)}` : ""}`), api.get("/departments")]);
  root.innerHTML = `
    <h1>Users</h1>
    <section class="card"><h2>Create an account</h2>
      <form id="user-form" class="form-grid">
        <div><label>Full name</label><input name="full_name" required></div>
        <div><label>Email</label><input name="email" type="email" required></div>
        <div><label>Initial password</label><input name="password" type="password" minlength="8" required></div>
        <div><label>Role</label><select name="role"><option value="student">Student</option><option value="faculty">Faculty</option><option value="admin">Administrator</option></select></div>
        <div><label>Student number / Employee ID</label><input name="identifier"></div>
        <div><label>Department</label><select name="dept_id"><option value="">–</option>
          ${departments.map((d) => `<option value="${d.dept_id}">${esc(d.name)}</option>`).join("")}</select></div>
        <div class="form-actions"><button class="primary">Create account</button></div>
      </form>
    </section>
    <section class="card"><h2>All users</h2>
      <form id="user-search" class="form-grid">
        <div><label for="uq">Search by name or email</label><input id="uq" name="q" value="${esc(query)}"></div>
        <div class="form-actions"><button>Search</button></div>
      </form>
      ${table(["Name", "Email", "Role", "ID", "Status", ""], users.map((u) => [esc(u.full_name), esc(u.email), esc(u.role),
        esc(u.student_number || u.employee_id || "–"), badge(u.is_active ? "active" : "inactive"),
        u.user_id === user.user_id ? "" : `<button class="small ${u.is_active ? "danger" : ""}" data-toggle="${u.user_id}" data-active="${u.is_active}">${u.is_active ? "Deactivate" : "Activate"}</button>`]))}
    </section>`;

  root.querySelector("#user-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const d = formData(event.target);
    const body = { full_name: d.full_name, email: d.email, password: d.password, role: d.role,
      dept_id: d.dept_id ? Number(d.dept_id) : null,
      student_number: d.role === "student" ? d.identifier : null, employee_id: d.role === "faculty" ? d.identifier : null };
    if (await run(root, () => api.post("/users", body))) render(root, user);
  });
  root.querySelector("#user-search").addEventListener("submit", (event) => {
    event.preventDefault();
    render(root, user, event.target.q.value.trim());
  });
  root.querySelectorAll("[data-toggle]").forEach((b) => b.addEventListener("click", async () => {
    const activate = b.dataset.active !== "true";
    if (!activate && !confirm("Deactivate this account? Their academic records are kept.")) return;
    if (await run(root, () => api.patch(`/users/${b.dataset.toggle}`, { is_active: activate }))) render(root, user, query);
  }));
}
