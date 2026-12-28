/** Text formats shared across Altar. */

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const time = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" });

/** Format an ISO date and time as `11 Dec · 10:42`. */
export function formatTimestamp(iso: string): string {
  const date = new Date(iso);
  return `${day.format(date)} · ${time.format(date)}`;
}
