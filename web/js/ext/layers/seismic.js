// Sismos: how a magnitude looks on the map (radius, colour) and which events show at a zoom. Shared by the layer and its legend.

/** Magnitude classes of the legend (lower bound, colour). Colours run from pale yellow to deep red. */
export const QUAKE_CLASSES = [
  { min: 2, color: "#ffd84a" },
  { min: 2.5, color: "#ffa23a" },
  { min: 3, color: "#f2622e" },
  { min: 3.5, color: "#d6203a" },
  { min: 4, color: "#8e0f5a" },
];

const classOf = (mag) => {
  let c = QUAKE_CLASSES[0];
  for (const k of QUAKE_CLASSES) if (mag >= k.min) c = k;
  return c;
};

function hexAlpha(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}

/** Radius in css px: grows with magnitude, a little with zoom. */
export function quakeRadius(mag, Rpx) {
  return (1.3 + (mag - 2) * 1.75) * Math.max(1, Math.min(2.2, 0.8 + Rpx / 25));
}

export function quakeStyle(mag, Rpx) {
  const c = classOf(mag);
  return { r: quakeRadius(mag, Rpx), fill: hexAlpha(c.color, 0.45), stroke: "rgba(15,10,10,.75)" };
}

/** Weakest magnitude drawn at this zoom: zoomed out only the stronger events (the file lists them strongest first). */
export function quakeMinMag(Rpx) {
  return Rpx < 3.6 ? 2.8 : Rpx < 7 ? 2.3 : 0;
}

/** Legend entries: class, colour and the radius at a medium zoom. */
export const quakeLegend = () => QUAKE_CLASSES.map((c) => ({ ...c, r: quakeRadius(c.min, 10), fill: hexAlpha(c.color, 0.6) }));
