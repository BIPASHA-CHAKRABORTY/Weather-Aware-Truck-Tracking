import assert from "node:assert/strict";
import test from "node:test";
import { validateForm } from "./validate.js";

const now = new Date("2030-01-01T08:00:00Z");
const good = { origin: { label: "Chicago" }, destination: { label: "Denver" }, departure: "2030-01-01T10:00:00Z", load: "35000" };

test("accepts a valid form", () => assert.deepEqual(validateForm(good, now), {}));

test("rejects bad fields", () => {
  const errors = validateForm({ origin: { label: "" }, destination: { label: "" }, departure: "2029-12-31T00:00:00Z", load: "-5" }, now);
  assert.deepEqual(Object.keys(errors).sort(), ["departure", "destination", "load_lb", "origin"]);
  assert.ok(validateForm({ ...good, destination: { label: " chicago " } }, now).destination);
  assert.ok(validateForm({ ...good, load: "" }, now).load_lb);
});
