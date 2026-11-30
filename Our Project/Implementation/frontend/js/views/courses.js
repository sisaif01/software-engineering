// Courses: catalog and enrollment for students, class lists for faculty, course management for administrators.
import { api, esc } from "../api.js";
import { badge, formData, run, table } from "./ui.js";

export async function render(root, user) {
  if (user.role === "student") return renderStudent(root);
  return renderStaff(root, user);
}

async function renderStudent(root) {
  const [catalog, mine] = await Promise.all([api.get("/courses"), api.get("/enrollments/me")]);
  const enrolledIds = new Set(mine.map((e) => e.course_id));
  root.innerHTML = `
    <h1>Courses</h1>
    <section class="card"><h2>My courses</h2>
      ${table(["Code", "Title", "Semester", ""], mine.map((e) => [esc(e.course_code), esc(e.course_title), esc(e.semester),
        `<button class="small danger" data-drop="${e.course_id}">Leave</button>`]), "You are not enrolled in any course.")}
    </section>
    <section class="card"><h2>Course catalog</h2>
      ${table(["Code", "Title", "Credits", "Lecturer", "Places", ""], catalog.map((c) => [esc(c.code), esc(c.title), c.credits,
        esc(c.faculty_name || "–"), c.capacity ? `${c.enrolled} / ${c.capacity}` : c.enrolled,
        enrolledIds.has(c.course_id) ? badge("active") : `<button class="small primary" data-enroll="${c.course_id}">Enroll</button>`]))}
    </section>`;

  root.querySelectorAll("[data-enroll]").forEach((b) => b.addEventListener("click", async () => {
    if (await run(root, () => api.post(`/courses/${b.dataset.enroll}/enroll`))) render(root, { role: "student" });
  }));
  root.querySelectorAll("[data-drop]").forEach((b) => b.addEventListener("click", async () => {
    if (!confirm("Leave this course?")) return;
    if (await run(root, () => api.delete(`/courses/${b.dataset.drop}/enroll`))) render(root, { role: "student" });
  }));
}

async function renderStaff(root, user) {
  const isAdmin = user.role === "admin";
  const courses = isAdmin ? await api.get("/courses?include_inactive=true") : await api.get("/courses/teaching");
  root.innerHTML = `
    <h1>${isAdmin ? "Course management" : "My courses"}</h1>
    ${isAdmin ? `<section class="card"><h2>Add a course</h2>
      <form id="course-form" class="form-grid">
        <div><label>Code</label><input name="code" required maxlength="20"></div>
        <div><label>Title</label><input name="title" required maxlength="200"></div>
        <div><label>Credits</label><input name="credits" type="number" min="1" max="10" value="3" required></div>
        <div><label>Semester</label><input name="semester" value="2026-Fall" required></div>
        <div><label>Capacity</label><input name="capacity" type="number" min="1"></div>
        <div><label>Faculty ID</label><input name="faculty_id" type="number" min="1"></div>
        <div class="form-actions"><button class="primary">Add course</button></div>
      </form></section>` : ""}
    <section class="card"><h2>Courses</h2>
      ${table(["Code", "Title", "Semester", "Enrolled", "Status", ""], courses.map((c) => [esc(c.code), esc(c.title), esc(c.semester),
        c.capacity ? `${c.enrolled} / ${c.capacity}` : c.enrolled, badge(c.is_active ? "active" : "inactive"),
        `<button class="small" data-students="${c.course_id}">Students</button>
         ${isAdmin ? `<button class="small" data-toggle="${c.course_id}" data-active="${c.is_active}">${c.is_active ? "Deactivate" : "Activate"}</button>` : ""}`]),
        "No courses assigned to you.")}
    </section>
    <section class="card hidden" id="student-list"></section>`;

  root.querySelector("#course-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = formData(event.target);
    const body = { ...data, credits: Number(data.credits), capacity: data.capacity ? Number(data.capacity) : null,
      faculty_id: data.faculty_id ? Number(data.faculty_id) : null };
    if (await run(root, () => api.post("/courses", body))) render(root, user);
  });
  root.querySelectorAll("[data-toggle]").forEach((b) => b.addEventListener("click", async () => {
    if (await run(root, () => api.patch(`/courses/${b.dataset.toggle}`, { is_active: b.dataset.active !== "true" }))) render(root, user);
  }));
  root.querySelectorAll("[data-students]").forEach((b) => b.addEventListener("click", async () => {
    const box = root.querySelector("#student-list");
    const students = await api.get(`/courses/${b.dataset.students}/students`);
    box.classList.remove("hidden");
    box.innerHTML = `<h2>Enrolled students</h2>${table(["ID", "Student number", "Name", "Email"],
      students.map((s) => [s.student_id, esc(s.student_number), esc(s.full_name), esc(s.email)]), "No students enrolled.")}`;
    box.scrollIntoView({ behavior: "smooth" });
  }));
}
