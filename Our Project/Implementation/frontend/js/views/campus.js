// Campus map: buildings on a map, search by name, room details; administrators add buildings.
import { api, esc } from "../api.js";
import { formData, run, table } from "./ui.js";

export async function render(root, user, query = "") {
  const buildings = await api.get(`/buildings${query ? `?q=${encodeURIComponent(query)}` : ""}`);
  root.innerHTML = `
    <h1>Campus map</h1>
    <section class="card">
      <form id="map-search" class="form-grid">
        <div><label for="q">Search for a building</label><input id="q" name="q" value="${esc(query)}" placeholder="e.g. Library"></div>
        <div class="form-actions"><button class="primary">Search</button></div>
      </form>
      <div class="campus-map" role="img" aria-label="Campus map with ${buildings.length} buildings">
        ${buildings.filter((b) => b.map_x !== null && b.map_y !== null).map((b) =>
          `<button class="marker" data-building="${b.building_id}" style="left:${b.map_x}%;top:${b.map_y}%">${esc(b.name)}</button>`).join("")}
      </div>
    </section>
    <section class="card" id="details"><p class="muted">Select a building to see its rooms.</p></section>
    ${user.role === "admin" ? `<section class="card"><h2>Add a building</h2>
      <form id="building-form" class="form-grid">
        <div><label>Name</label><input name="name" required></div>
        <div><label>Floors</label><input name="floors" type="number" min="1" value="1"></div>
        <div><label>Map position across (0–100)</label><input name="map_x" type="number" min="0" max="100"></div>
        <div><label>Map position down (0–100)</label><input name="map_y" type="number" min="0" max="100"></div>
        <div style="grid-column:1/-1"><label>Description</label><input name="description"></div>
        <div class="form-actions"><button class="primary">Add building</button></div>
      </form></section>` : ""}`;

  const show = (id) => {
    const b = buildings.find((x) => x.building_id === id);
    root.querySelectorAll(".marker").forEach((m) => m.classList.toggle("selected", Number(m.dataset.building) === id));
    root.querySelector("#details").innerHTML = `<h2>${esc(b.name)}</h2><p>${esc(b.description || "")}</p>
      <p class="muted">${b.floors} floor${b.floors === 1 ? "" : "s"}</p>
      ${table(["Room", "Type", "Seats"], b.rooms.map((r) => [esc(r.room_no), esc(r.type), r.capacity]), "No rooms listed.")}`;
  };
  root.querySelectorAll(".marker").forEach((m) => m.addEventListener("click", () => show(Number(m.dataset.building))));
  if (query && buildings.length) show(buildings[0].building_id);

  root.querySelector("#map-search").addEventListener("submit", (event) => {
    event.preventDefault();
    render(root, user, event.target.q.value.trim());
  });
  root.querySelector("#building-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const d = formData(event.target);
    const body = { name: d.name, floors: Number(d.floors || 1), description: d.description || null,
      map_x: d.map_x ? Number(d.map_x) : null, map_y: d.map_y ? Number(d.map_y) : null };
    if (await run(root, () => api.post("/buildings", body))) render(root, user);
  });
}
