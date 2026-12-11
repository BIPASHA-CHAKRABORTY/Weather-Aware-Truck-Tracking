export const MAX_LOAD_LB = 150000;

export function validateForm({ origin, destination, departure, load }, now = new Date()) {
  const errors = {};
  const a = origin.label.trim();
  const b = destination.label.trim();
  if (a.length < 2) errors.origin = "Enter an origin.";
  if (b.length < 2) errors.destination = "Enter a destination.";
  else if (a.toLowerCase() === b.toLowerCase()) errors.destination = "Origin and destination must be different.";

  const when = new Date(departure);
  if (!departure || Number.isNaN(when.getTime())) errors.departure = "Choose a departure date and time.";
  else if (when.getTime() < now.getTime() - 5 * 60000) errors.departure = "Departure time is in the past.";
  else if (when.getTime() > now.getTime() + 30 * 86400000) errors.departure = "Departure must be within 30 days.";

  const weight = Number(load);
  if (String(load).trim() === "" || !Number.isInteger(weight) || weight < 0)
    errors.load_lb = "Enter the load weight in whole pounds (0 or more).";
  else if (weight > MAX_LOAD_LB) errors.load_lb = `Load cannot exceed ${MAX_LOAD_LB.toLocaleString("en-US")} lb.`;
  return errors;
}
