// Room and laboratory booking: find a free room, book it, cancel; administrators review all bookings.
import { api, esc, formatDate, localInputValue } from "../api.js";
import { badge, run, table } from "./ui.js";

export async function render(root, user) {
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  tomorrow.setHours(10, 0, 0, 0);
  const mine = await api.get("/bookings/me");
  const pending = user.role === "admin" ? await api.get("/bookings?status=pending") : [];

  root.innerHTML = `
    <h1>Room booking</h1>
    <section class="card"><h2>Find a free room</h2>
      <form id="search-form" class="form-grid">
        <div><label>From</label><input type="datetime-local" name="start" value="${localInputValue(tomorrow)}" required></div>
        <div><label>To</label><input type="datetime-local" name="end" value="${localInputValue(new Date(tomorrow.getTime() + 2 * 3600000))}" required></div>
        <div><label>Room type</label><select name="type"><option value="">Any</option><option value="classroom">Classroom</option>
          <option value="laboratory">Laboratory</option><option value="hall">Hall</option><option value="office">Office</option></select></div>
        <div><label>Minimum seats</label><input type="number" name="min_capacity" min="1"></div>
        <div class="form-actions"><button class="primary">Search</button></div>
      </form>
      <div id="results"></div>
    </section>
    ${user.role === "admin" ? `<section class="card"><h2>Waiting for approval</h2>
      ${table(["Room", "Booked by", "From", "To", "Purpose", ""], pending.map((b) => [esc(b.room_label), esc(b.user_name),
        formatDate(b.start_time), formatDate(b.end_time), esc(b.purpose),
        `<button class="small primary" data-decide="${b.booking_id}" data-approve="true">Approve</button>
         <button class="small danger" data-decide="${b.booking_id}" data-approve="false">Reject</button>`]), "No bookings are waiting for approval.")}
      </section>` : ""}
    <section class="card"><h2>My bookings</h2>
      ${table(["Room", "From", "To", "Purpose", "Status", ""], mine.map((b) => [esc(b.room_label), formatDate(b.start_time),
        formatDate(b.end_time), esc(b.purpose), badge(b.status),
        ["pending", "approved"].includes(b.status) ? `<button class="small danger" data-cancel="${b.booking_id}">Cancel</button>` : ""]),
        "You have no bookings.")}
    </section>`;

  const form = root.querySelector("#search-form");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const params = new URLSearchParams({ start: form.start.value, end: form.end.value });
    if (form.type.value) params.set("type", form.type.value);
    if (form.min_capacity.value) params.set("min_capacity", form.min_capacity.value);
    let rooms = [];
    if (!(await run(root, async () => { rooms = await api.get(`/rooms/available?${params}`); }))) return;
    const results = root.querySelector("#results");
    results.innerHTML = table(["Building", "Room", "Type", "Seats", ""], rooms.map((r) => [esc(r.building_name), esc(r.room_no),
      esc(r.type), r.capacity, `<button class="small primary" data-book="${r.room_id}">Book</button>`]), "No room is free for the whole period.");
    results.querySelectorAll("[data-book]").forEach((b) => b.addEventListener("click", async () => {
      const purpose = prompt("Purpose of the booking:");
      if (!purpose) return;
      const body = { room_id: Number(b.dataset.book), start_time: form.start.value, end_time: form.end.value, purpose };
      let booking;
      if (await run(root, async () => { booking = await api.post("/bookings", body); })) {
        await render(root, user);
        root.querySelector("h1").insertAdjacentHTML("afterend", `<p class="notice" role="status">Booking ${booking.booking_id} for ${esc(booking.room_label)} is ${esc(booking.status)}.</p>`);
      }
    }));
  });

  root.querySelectorAll("[data-cancel]").forEach((b) => b.addEventListener("click", async () => {
    if (!confirm("Cancel this booking?")) return;
    if (await run(root, () => api.post(`/bookings/${b.dataset.cancel}/cancel`))) render(root, user);
  }));
  root.querySelectorAll("[data-decide]").forEach((b) => b.addEventListener("click", async () => {
    if (await run(root, () => api.post(`/bookings/${b.dataset.decide}/decision`, { approve: b.dataset.approve === "true" }))) render(root, user);
  }));
}
