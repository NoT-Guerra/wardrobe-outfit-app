import { describe, expect, it } from "vitest";

import { bringToFront, clamp, defaultPlacement, toRelative } from "./layout.js";

describe("layout helpers", () => {
  it("clamps", () => {
    expect(clamp(5, 0, 1)).toBe(1);
    expect(clamp(-1, 0, 1)).toBe(0);
  });

  it("converts pointer coordinates", () => {
    const rect = { left: 100, top: 50, width: 400, height: 200 };
    expect(toRelative(300, 150, rect)).toEqual({ x: 0.5, y: 0.5 });
    expect(toRelative(0, 999, rect)).toEqual({ x: 0, y: 1 });
  });

  it("places items by category", () => {
    expect(defaultPlacement({ id: 1, category: "shoes" }, []).y).toBeGreaterThan(
      defaultPlacement({ id: 2, category: "top" }, []).y,
    );
  });

  it("brings an item to the front", () => {
    const layout = [
      { item_id: 1, z: 0 },
      { item_id: 2, z: 1 },
      { item_id: 3, z: 2 },
    ];
    const result = bringToFront(layout, 1);
    expect(result.find((p) => p.item_id === 1).z).toBe(2);
    expect(result.map((p) => p.z).sort()).toEqual([0, 1, 2]);
  });
});
