export const miles = (v, digits = 0) =>
  `${Number(v).toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })} mi`;

export function duration(seconds) {
  const total = Math.round(seconds / 60);
  return `${Math.floor(total / 60)}h ${String(total % 60).padStart(2, "0")}m`;
}

const dateTime = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short",
});
export const time = (iso) => dateTime.format(new Date(iso));

export const value = (v, digits, unit) => (v === null || v === undefined ? "n/a" : `${v.toFixed(digits)} ${unit}`);

export const average = (v) => (v === null ? "n/a" : v.toFixed(2));

/** Value for <input type="datetime-local"> in the browser's zone. */
export function toLocalInput(date) {
  const shifted = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return shifted.toISOString().slice(0, 16);
}
