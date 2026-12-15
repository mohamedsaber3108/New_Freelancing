/** Which rows of a long list to draw. Pure, so a node test can check it.
 * Heights are per row (measured, or an estimate for rows not drawn yet). */

export type Window = { start: number; end: number; padTop: number; padBottom: number; total: number };

/** Lists shorter than this are drawn whole: windowing a short thread only adds risk. */
export const VIRTUALISE_FROM = 150;

export function windowFor(
  heights: number[],
  scrollTop: number,
  viewport: number,
  overscan = 6,
): Window {
  const n = heights.length;
  const offsets: number[] = new Array(n);
  let total = 0;
  for (let i = 0; i < n; i++) {
    offsets[i] = total;
    total += heights[i] ?? 0;
  }
  if (n === 0) return { start: 0, end: 0, padTop: 0, padBottom: 0, total: 0 };
  const top = Math.max(0, scrollTop);
  const bottom = top + Math.max(0, viewport);
  // last row that starts at or above the top edge
  let lo = 0;
  let hi = n - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if ((offsets[mid] ?? 0) <= top) lo = mid;
    else hi = mid - 1;
  }
  let end = lo;
  while (end < n && (offsets[end] ?? 0) < bottom) end++;
  const start = Math.max(0, lo - overscan);
  end = Math.min(n, end + overscan);
  const after = end < n ? (offsets[end] ?? total) : total;
  return { start, end, padTop: offsets[start] ?? 0, padBottom: total - after, total };
}

/** True when the reader is within `slack` pixels of the bottom, so a new row should keep them there. */
export function nearBottom(scrollTop: number, viewport: number, total: number, slack = 80): boolean {
  return total - (scrollTop + viewport) <= slack;
}
