export const pct = (v?: number | null) => (v == null ? "—" : `${(v * 100).toFixed(1)}%`);
export function partition<T extends { id: string }>(ids: string[], rows: T[], hit: boolean) {
  const set = new Set(ids);
  return rows.filter((row) => set.has(row.id) === hit);
}
