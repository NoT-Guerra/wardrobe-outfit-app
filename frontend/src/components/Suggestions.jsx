import { useState } from "react";

import { api } from "../api.js";
import ItemCard from "./ItemCard.jsx";

export default function Suggestions({ items, onError }) {
  const [params, setParams] = useState({ temp: "", season: "", formality: "" });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const byId = Object.fromEntries(items.map((i) => [i.id, i]));

  async function run(extra = {}) {
    setLoading(true);
    const query = Object.fromEntries(Object.entries({ ...params, ...extra }).filter(([, v]) => v !== ""));
    try {
      setResult(await api.suggestions(query));
    } catch (err) {
      onError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function useLocation() {
    navigator.geolocation?.getCurrentPosition(
      (pos) => run({ temp: "", lat: pos.coords.latitude.toFixed(3), lon: pos.coords.longitude.toFixed(3) }),
      () => onError("Location permission denied: type the temperature instead."),
    );
  }

  const set = (key) => (e) => setParams((p) => ({ ...p, [key]: e.target.value }));

  return (
    <section className="suggestions">
      <form className="panel controls" onSubmit={(e) => { e.preventDefault(); run(); }}>
        <label>
          Temperature °C
          <input type="number" value={params.temp} onChange={set("temp")} placeholder="e.g. 12" />
        </label>
        <button type="button" onClick={useLocation}>📍 Use local weather</button>
        <select value={params.season} onChange={set("season")}>
          <option value="">Current season</option>
          {["spring", "summer", "autumn", "winter"].map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={params.formality} onChange={set("formality")}>
          <option value="">Any occasion</option>
          {["casual", "smart", "formal", "sport"].map((f) => <option key={f}>{f}</option>)}
        </select>
        <button className="primary" disabled={loading}>{loading ? "Thinking…" : "Suggest outfits"}</button>
      </form>

      {result && (
        <div className="results">
          <p className="summary">
            {result.temperature !== null ? `${result.temperature}°C · ` : ""}{result.season}
            {result.note ? ` · ${result.note}` : ""}
          </p>
          {result.suggestions.length === 0 && (
            <p className="empty">No complete outfit fits these conditions. Add more garments or relax the filters.</p>
          )}
          {result.suggestions.map((s, idx) => (
            <article key={s.item_ids.join("-")} className="panel suggestion">
              <header>
                <strong>#{idx + 1}</strong>
                <meter min="0" max="1" value={s.score} title={`score ${s.score}`} />
              </header>
              <div className="grid small">
                {s.item_ids.map((id) => byId[id] && <ItemCard key={id} item={byId[id]} compact />)}
              </div>
              {s.reasons.length > 0 && (
                <ul className="reasons">{s.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
