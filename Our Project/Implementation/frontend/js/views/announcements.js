// Announcements: everyone reads; faculty and administrators publish, edit and withdraw.
import { api, esc, formatDate } from "../api.js";
import { badge, formData, run } from "./ui.js";

const AUDIENCE_LABEL = { all: "Everyone", students: "Students", faculty: "Faculty" };

export async function render(root, user) {
  const items = await api.get("/announcements");
  const canPublish = user.role !== "student";
  root.innerHTML = `
    <h1>Announcements</h1>
    ${canPublish ? `<section class="card"><h2>New announcement</h2>
      <form id="notice-form">
        <label for="n-title">Title</label><input id="n-title" name="title" required minlength="3" maxlength="200">
        <label for="n-body">Message</label><textarea id="n-body" name="body" required maxlength="5000"></textarea>
        <label for="n-audience">Audience</label>
        <select id="n-audience" name="audience"><option value="all">Everyone</option><option value="students">Students</option><option value="faculty">Faculty</option></select>
        <div class="form-actions"><button class="primary">Publish</button></div>
      </form></section>` : ""}
    <section class="card">
      ${items.map((n) => `<article class="announcement">
        <h3>${esc(n.title)} ${n.status === "withdrawn" ? badge("withdrawn") : ""}</h3>
        <p>${esc(n.body)}</p>
        <p class="meta">${esc(n.author_name)} · ${AUDIENCE_LABEL[n.audience]} · ${formatDate(n.published_at)}${n.updated_at ? ` · edited ${formatDate(n.updated_at)}` : ""}</p>
        ${canPublish && n.status === "published" ? `<button class="small" data-edit="${n.announcement_id}">Edit</button>
          <button class="small danger" data-withdraw="${n.announcement_id}">Withdraw</button>` : ""}
      </article>`).join("") || '<p class="muted">No announcements.</p>'}
    </section>`;

  root.querySelector("#notice-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (await run(root, () => api.post("/announcements", formData(event.target)))) render(root, user);
  });
  root.querySelectorAll("[data-edit]").forEach((b) => b.addEventListener("click", async () => {
    const item = items.find((n) => n.announcement_id === Number(b.dataset.edit));
    const body = prompt("Edit the message:", item.body);
    if (body === null || body === item.body) return;
    if (await run(root, () => api.patch(`/announcements/${item.announcement_id}`, { body }))) render(root, user);
  }));
  root.querySelectorAll("[data-withdraw]").forEach((b) => b.addEventListener("click", async () => {
    if (!confirm("Withdraw this announcement? Readers will no longer see it.")) return;
    if (await run(root, () => api.patch(`/announcements/${b.dataset.withdraw}`, { withdraw: true }))) render(root, user);
  }));
}
