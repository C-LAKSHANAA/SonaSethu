import { describe, expect, it } from "vitest";
import { normalisePhone, isValidCode, normaliseCode } from "./validate";

describe("normaliseCode (what the code box does to typed input)", () => {
  it.each([
    ["१२३४५६", "123456"],
    ["೧೨೩೪೫೬", "123456"],
    ["123 456", "123456"],
    ["1234567", "123456"],
    ["12a4", "124"],
  ])("%j -> %j", (input, out) => expect(normaliseCode(input)).toBe(out));
});

describe("normalisePhone (Indian mobile -> E.164)", () => {
  it.each([
    ["9876543210", "+919876543210"],
    ["+91 98765 43210", "+919876543210"],
    ["091-98765-43210", "+919876543210"],
    ["919876543210", "+919876543210"],
    ["0 9876543210", "+919876543210"],
    ["६७८९०१२३४५", "+916789012345"], // Devanagari digits from a Hindi keyboard
    ["೯೮೭೬೫೪೩೨೧೦", "+919876543210"], // Kannada digits
  ])("%s -> %s", (input, out) => {
    expect(normalisePhone(input)).toBe(out);
  });

  it.each(["", "12345", "1234567890", "+1 415 555 0100", "98765abc10", "98765432101"])(
    "rejects %j",
    (bad) => {
      expect(normalisePhone(bad)).toBeNull();
    },
  );
});

describe("isValidCode (six digits)", () => {
  it.each(["123456", "000000"])("accepts %s", (c) => expect(isValidCode(c)).toBe(true));
  it.each(["12345", "1234567", "12a456", " 123456", "१२३४५६"])("rejects %j", (c) =>
    expect(isValidCode(c)).toBe(false),
  );
});
