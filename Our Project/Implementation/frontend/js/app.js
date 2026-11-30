// Application shell: checks the signed-in user, builds the role-based menu and shows one view at a time.
import { api, esc } from "./api.js";
import * as dashboard from "./views/dashboard.js";
import * as courses from "./views/courses.js";
import * as attendance from "./views/attendance.js";
import * as bookings from "./views/bookings.js";
import * as announcements from "./views/announcements.js";
import * as campus from "./views/campus.js";
import * as admissions from "./views/admissions.js";
import * as users from "./views/users.js";

const VIEWS = [
  { id: "dashboard", label: "Dashboard", view: dashboard, roles: ["student", "faculty", "admin"] },
  { id: "courses", label: "Courses", view: courses, roles: ["student", "faculty", "admin"] },
  { id: "attendance", label: "Attendance", view: attendance, roles: ["student", "faculty", "admin"] },
  { id: "bookings", label: "Room booking", view: bookings, roles: ["student", "faculty", "admin"] },
  { id: "announcements", label: "Announcements", view: announcements, roles: ["student", "faculty", "admin"] },
  { id: "campus", label: "Campus map", view: campus, roles: ["student", "faculty", "admin"] },
  { id: "admissions", label: "Admissions", view: admissions, roles: ["admin"] },
  { id: "users", label: "Users", view: users, roles: ["admin"] },
];

const nav = document.getElementById("nav");
const root = document.getElementById("view");
let user;

async function start() {
  try {
    user = await api.get("/auth/me");
  } catch {
    location.replace("index.html");
    return;
  }
  document.getElementById("user-name").textContent = `${user.full_name} (${user.role})`;
  document.getElementById("logout").addEventListener("click", async () => {
    await api.post("/auth/logout");
    location.replace("index.html");
  });
  const allowed = VIEWS.filter((v) => v.roles.includes(user.role));
  nav.innerHTML = allowed.map((v) => `<a href="#${v.id}" data-id="${v.id}">${esc(v.label)}</a>`).join("");
  window.addEventListener("hashchange", show);
  show();
}

async function show() {
  const allowed = VIEWS.filter((v) => v.roles.includes(user.role));
  const current = allowed.find((v) => `#${v.id}` === location.hash) || allowed[0];
  nav.querySelectorAll("a").forEach((a) => a.classList.toggle("active", a.dataset.id === current.id));
  root.innerHTML = `<p class="muted">Loading…</p>`;
  try {
    await current.view.render(root, user);
  } catch (err) {
    if (err.status === 401) return location.replace("index.html");
    root.innerHTML = `<p class="error">${esc(err.message)}</p>`;
  }
  root.focus();
}

start();
