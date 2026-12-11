import { useState } from "react";

import { api } from "../api.js";
import ItemCard from "./ItemCard.jsx";

const CATEGORIES = ["top", "bottom", "dress", "shoes", "outerwear", "accessory"];
const SEASONS = ["spring", "summer", "autumn", "winter"];

export default function Wardrobe({ items, onChange, onError }) {
  const [filter, setFilter] = useState("all");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState(null);

  async function upload(e) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    try {
      await api.addItem(data);
      form.reset();
      setPreview(null);
      onChange();
    } catch (err) {
      onError(`Upload failed: ${err.message}`);
    } finally {
      setBusy(false);
    }
  }

  async function remove(item) {
    if (!window.confirm(`Delete "${item.name}"?`)) return;
    try {
      await api.deleteItem(item.id);
      onChange();
    } catch (err) {
      onError(err.message);
    }
  }

  const visible = filter === "all" ? items : items.filter((i) => i.category === filter);

  return (
    <section className="wardrobe">
      <form className="panel upload" onSubmit={upload}>
        <h2>Add a garment</h2>
        <label className="file">
          {preview ? <img src={preview} alt="preview" /> : <span>📷 Choose a photo</span>}
          <input
            type="file"
            name="image"
            accept="image/*"
            capture="environment"
            required
            onChange={(e) => setPreview(e.target.files[0] ? URL.createObjectURL(e.target.files[0]) : null)}
          />
        </label>
        <input name="name" placeholder="Name, e.g. Blue oxford shirt" required maxLength={80} />
        <select name="category" required defaultValue="top">
          {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
        </select>
        <label>
          Warmth
          <select name="warmth" defaultValue="2">
            <option value="1">light</option>
            <option value="2">medium</option>
            <option value="3">heavy</option>
          </select>
        </label>
        <select name="formality" defaultValue="casual">
          {["casual", "smart", "formal", "sport"].map((f) => <option key={f}>{f}</option>)}
        </select>
        <fieldset>
          <legend>Seasons</legend>
          {SEASONS.map((s) => (
            <label key={s} className="check">
              <input type="checkbox" name="seasons" value={s} defaultChecked /> {s}
            </label>
          ))}
        </fieldset>
        <label className="check">
          <input type="checkbox" name="remove_bg" value="true" defaultChecked /> Remove background
        </label>
        <button type="submit" disabled={busy}>{busy ? "Uploading…" : "Add to wardrobe"}</button>
      </form>

      <div className="collection">
        <div className="filters">
          {["all", ...CATEGORIES].map((c) => (
            <button key={c} className={filter === c ? "active" : ""} onClick={() => setFilter(c)}>
              {c} ({c === "all" ? items.length : items.filter((i) => i.category === c).length})
            </button>
          ))}
        </div>
        {visible.length === 0 ? (
          <p className="empty">No garments yet. Add your first one!</p>
        ) : (
          <div className="grid">
            {visible.map((item) => (
              <ItemCard key={item.id} item={item}>
                <button className="delete" aria-label={`Delete ${item.name}`} onClick={() => remove(item)}>
                  🗑
                </button>
              </ItemCard>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
