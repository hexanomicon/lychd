/** Text formats shared across Altar. */

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const dayWithYear = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });
const time = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" });
const list = new Intl.ListFormat("en-GB", { type: "conjunction" });

/** Write a local date as an ISO date, such as `2026-12-31`. */
export const isoDay = (date: Date): string =>
  [date.getFullYear(), date.getMonth() + 1, date.getDate()].map((part) => String(part).padStart(2, "0")).join("-");

/** Format an ISO date, with or without a time, as `31 Dec`. Another year than this one is added. */
export function formatDay(iso: string): string {
  // A date without a time would be read as UTC, which can be the day before.
  const date = new Date(iso.includes("T") ? iso : `${iso}T00:00`);
  return (date.getFullYear() === new Date().getFullYear() ? day : dayWithYear).format(date);
}

/** Format an ISO date and time as `11 Dec · 10:42`. */
export function formatTimestamp(iso: string): string {
  const date = new Date(iso);
  return `${day.format(date)} · ${time.format(date)}`;
}

/** Say how long ago something happened: `Now`, `10:42`, `Yesterday` or `11 Dec`. */
export function formatLastSeen(iso: string, now = new Date()): string {
  const date = new Date(iso);
  if (now.getTime() - date.getTime() < 60_000) return "Now";
  if (isoDay(date) === isoDay(now)) return time.format(date);
  const yesterday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
  return isoDay(date) === isoDay(yesterday) ? "Yesterday" : formatDay(iso);
}

/** Join words as `a, b and c`. */
export const formatList = (items: string[]): string => list.format(items);
