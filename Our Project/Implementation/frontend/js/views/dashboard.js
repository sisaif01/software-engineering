// Dashboard: a role-specific overview (SRS 3.1).
import { api, esc, formatDate } from "../api.js";

export async function render(root, user) {
  const [notices, myBookings] = await Promise.all([api.get("/announcements"), api.get("/bookings/me")]);
  const upcoming = myBookings.filter((b) => b.status !== "cancelled" && new Date(b.end_time) > new Date());
  const stats = [];

  if (user.role === "student") {
    const [enrollments, summary] = await Promise.all([api.get("/enrollments/me"), api.get("/attendance/me/summary")]);
    const sessions = summary.reduce((n, s) => n + s.sessions, 0);
    const attended = summary.reduce((n, s) => n + s.attended, 0);
    stats.push(["Enrolled courses", enrollments.length],
      ["Attendance", sessions ? `${Math.round((100 * attended) / sessions)}%` : "–"]);
  } else {
    const teaching = await api.get("/courses/teaching");
    stats.push([user.role === "admin" ? "Courses" : "My courses", teaching.length]);
  }
  stats.push(["Upcoming bookings", upcoming.length], ["Announcements", notices.filter((n) => n.status === "published").length]);

  root.innerHTML = `
    <h1>Welcome, ${esc(user.full_name)}</h1>
    <div class="stats">${stats.map(([label, value]) => `<div class="stat"><div class="value">${esc(value)}</div><div class="muted">${esc(label)}</div></div>`).join("")}</div>
    <section class="card">
      <h2>Latest announcements</h2>
      ${notices.filter((n) => n.status === "published").slice(0, 3).map((n) => `
        <article class="announcement"><h3>${esc(n.title)}</h3><p>${esc(n.body)}</p>
        <p class="meta">${esc(n.author_name)} · ${formatDate(n.published_at)}</p></article>`).join("") || '<p class="muted">No announcements.</p>'}
    </section>
    <section class="card">
      <h2>My upcoming bookings</h2>
      ${upcoming.map((b) => `<p>${esc(b.room_label)} – ${formatDate(b.start_time)} (${esc(b.purpose)})</p>`).join("") || '<p class="muted">No upcoming bookings.</p>'}
    </section>`;
}
