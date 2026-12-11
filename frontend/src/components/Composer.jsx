import { useEffect, useRef, useState } from "react";

import { api } from "../api.js";
import { bringToFront, clamp, defaultPlacement, toRelative } from "../layout.js";
import ItemCard from "./ItemCard.jsx";

export default function Composer({ items, onError, initialLayout = [] }) {
  const [layout, setLayout] = useState(initialLayout);
  const [selected, setSelected] = useState(null);
  const [outfits, setOutfits] = useState([]);
  const [name, setName] = useState("");
  const board = useRef(null);
  const dragging = useRef(null);

  useEffect(() => {
    api.outfits().then(setOutfits).catch((e) => onError(e.message));
  }, [onError]);

  const byId = Object.fromEntries(items.map((i) => [i.id, i]));

  function add(item) {
    if (layout.some((p) => p.item_id === item.id)) return;
    setLayout((l) => [...l, defaultPlacement(item, l)]);
    setSelected(item.id);
  }

  function onPointerDown(e, id) {
    e.currentTarget.setPointerCapture(e.pointerId);
    dragging.current = id;
    setSelected(id);
    setLayout((l) => bringToFront(l, id));
  }

  function onPointerMove(e) {
    if (dragging.current === null) return;
    const pos = toRelative(e.clientX, e.clientY, board.current.getBoundingClientRect());
    setLayout((l) => l.map((p) => (p.item_id === dragging.current ? { ...p, ...pos } : p)));
  }

  function resize(delta) {
    setLayout((l) => l.map((p) => (p.item_id === selected ? { ...p, scale: clamp(p.scale + delta, 0.3, 3) } : p)));
  }

  async function save() {
    try {
      const saved = await api.saveOutfit({ name: name.trim() || "Untitled outfit", layout });
      setOutfits((o) => [saved, ...o]);
      setName("");
    } catch (err) {
      onError(`Could not save: ${err.message}`);
    }
  }

  async function removeOutfit(id) {
    await api.deleteOutfit(id).catch((e) => onError(e.message));
    setOutfits((o) => o.filter((x) => x.id !== id));
  }

  return (
    <section className="composer">
      <aside className="panel picker">
        <h2>Tap to add</h2>
        <div className="grid small">
          {items.map((item) => (
            <ItemCard key={item.id} item={item} compact onClick={() => add(item)} />
          ))}
        </div>
      </aside>

      <div className="board-wrap">
        <div className="board" ref={board} onPointerMove={onPointerMove} onPointerUp={() => (dragging.current = null)}>
          {layout.length === 0 && <p className="empty">Your outfit board is empty.</p>}
          {layout.map((p) => byId[p.item_id] && (
            <img
              key={p.item_id}
              src={api.imageUrl(p.item_id)}
              alt={byId[p.item_id].name}
              className={`piece${selected === p.item_id ? " selected" : ""}`}
              draggable={false}
              style={{
                left: `${p.x * 100}%`,
                top: `${p.y * 100}%`,
                zIndex: p.z,
                transform: `translate(-50%, -50%) scale(${p.scale})`,
              }}
              onPointerDown={(e) => onPointerDown(e, p.item_id)}
            />
          ))}
        </div>
        <div className="toolbar">
          <button onClick={() => resize(-0.1)} disabled={selected === null}>−</button>
          <button onClick={() => resize(0.1)} disabled={selected === null}>+</button>
          <button
            onClick={() => { setLayout((l) => l.filter((p) => p.item_id !== selected)); setSelected(null); }}
            disabled={selected === null}
          >
            Remove
          </button>
          <button onClick={() => setLayout([])}>Clear</button>
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Outfit name" maxLength={80} />
          <button className="primary" onClick={save} disabled={layout.length === 0}>Save outfit</button>
        </div>
      </div>

      <aside className="panel saved">
        <h2>Saved outfits</h2>
        {outfits.length === 0 && <p className="empty">None yet.</p>}
        <ul>
          {outfits.map((o) => (
            <li key={o.id}>
              <button className="link" onClick={() => setLayout(o.layout)}>{o.name}</button>
              <span className="count">{o.layout.length} pieces</span>
              <button aria-label={`Delete ${o.name}`} onClick={() => removeOutfit(o.id)}>×</button>
            </li>
          ))}
        </ul>
      </aside>
    </section>
  );
}
