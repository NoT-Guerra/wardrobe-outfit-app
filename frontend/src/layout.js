// Pure helpers for the outfit board (unit-tested with vitest).

export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

/** Pointer position -> relative board coordinates in [0, 1]. */
export function toRelative(clientX, clientY, rect) {
  return {
    x: clamp((clientX - rect.left) / rect.width, 0, 1),
    y: clamp((clientY - rect.top) / rect.height, 0, 1),
  };
}

/** Default position for a newly added item, based on its category. */
export function defaultPlacement(item, existing) {
  const y = { outerwear: 0.3, top: 0.28, dress: 0.4, bottom: 0.62, shoes: 0.88, accessory: 0.12 }[item.category] ?? 0.5;
  const x = item.category === "outerwear" ? 0.5 : item.category === "accessory" ? 0.8 : 0.5;
  const z = item.category === "outerwear" ? 5 : existing.length;
  return { item_id: item.id, x, y, scale: 1, z };
}

/** Bring one placement to the front, keeping z values compact. */
export function bringToFront(layout, itemId) {
  const others = layout.filter((p) => p.item_id !== itemId).sort((a, b) => a.z - b.z);
  const target = layout.find((p) => p.item_id === itemId);
  return [...others, target].filter(Boolean).map((p, i) => ({ ...p, z: i }));
}
