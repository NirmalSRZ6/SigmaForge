import { memo } from "react";
// Decorative wireframe landscape. Coordinates are independent of system data.
function point(i: number, j: number) {
  const x = i * 9 + j * 2;
  const peak = (a: number, b: number, width: number) =>
    Math.exp(-(((x - a) / width) ** 2 + ((j - b) / 17) ** 2));
  const y =
    114 +
    j * 2.7 -
    139 * peak(388, 23, 103) -
    77 * peak(166, 39, 91) -
    116 * peak(610, 42, 116) +
    9 * Math.sin(x / 34 + j / 7);
  return [x, +y.toFixed(2)];
}
const range = (n: number) => Array.from({ length: n }, (_, i) => i);
const rows = range(65);
const cols = range(80);
function Terrain() {
  return (
    <svg className="terrain" aria-hidden="true" viewBox="0 0 600 240" preserveAspectRatio="none">
      <defs>
        <linearGradient id="mesh" x2="0" y2="1">
          <stop stopColor="#57ffde" />
          <stop offset="1" stopColor="#0a645e" />
        </linearGradient>
      </defs>
      <g stroke="url(#mesh)" fill="none" strokeWidth=".7">
        {rows.map((j) => (
          <polyline key={j} points={cols.map((i) => point(i - 16, j)).join(" ")} />
        ))}
        {cols.map((i) => (
          <polyline opacity=".6" key={i} points={rows.map((j) => point(i - 16, j)).join(" ")} />
        ))}
      </g>
      {[
        [10, 37],
        [39, 21],
        [50, 33],
        [27, 15],
        [54, 46],
        [22, 49],
        [33, 41],
      ].map(([i, j]) => {
        const [x, y] = point(i, j);
        return (
          <g key={i} fill="#80ffe0">
            <circle cx={x} cy={y} r="7" opacity=".15" />
            <circle cx={x} cy={y} r="2.4" />
          </g>
        );
      })}
    </svg>
  );
}

export default memo(Terrain);
