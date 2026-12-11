// Thin wrapper around the FastAPI backend.
const BASE = import.meta.env.VITE_API_URL ?? "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, options);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* not JSON */
    }
    throw new Error(detail);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  meta: () => request("/meta"),
  items: (category) => request(`/items${category ? `?category=${category}` : ""}`),
  imageUrl: (id) => `${BASE}/items/${id}/image`,
  addItem: (formData) => request("/items", { method: "POST", body: formData }),
  deleteItem: (id) => request(`/items/${id}`, { method: "DELETE" }),
  outfits: () => request("/outfits"),
  saveOutfit: (outfit) =>
    request("/outfits", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(outfit),
    }),
  deleteOutfit: (id) => request(`/outfits/${id}`, { method: "DELETE" }),
  suggestions: (params) => request(`/suggestions?${new URLSearchParams(params)}`),
};
