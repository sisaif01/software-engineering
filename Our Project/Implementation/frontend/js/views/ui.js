// Helpers shared by the views.
import { esc } from "../api.js";

export function table(headers, rows, empty = "Nothing to show yet.") {
  if (!rows.length) return `<p class="muted">${esc(empty)}</p>`;
  return `<div class="table-wrap"><table><thead><tr>${headers.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((cells) => `<tr>${cells.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

const BADGE = { approved: "ok", present: "ok", published: "ok", accepted: "ok", active: "ok",
  pending: "warn", late: "warn", under_review: "warn", submitted: "warn",
  rejected: "err", cancelled: "err", absent: "err", withdrawn: "err", dropped: "err", inactive: "err" };

export function badge(value) {
  return `<span class="badge ${BADGE[value] || ""}">${esc(String(value).replace("_", " "))}</span>`;
}

// Show a success or error message at the top of a container.
export function flash(container, message, ok = true) {
  const box = container.querySelector(".flash") || container.insertAdjacentElement("afterbegin", document.createElement("div"));
  box.className = `flash ${ok ? "notice" : "error"}`;
  box.setAttribute("role", ok ? "status" : "alert");
  box.textContent = message;
}

// Run an action from a button, showing its result.
export async function run(container, action, successMessage) {
  try {
    await action();
    if (successMessage) flash(container, successMessage, true);
    return true;
  } catch (err) {
    flash(container, err.message, false);
    return false;
  }
}

export function formData(form) {
  return Object.fromEntries(new FormData(form).entries());
}
