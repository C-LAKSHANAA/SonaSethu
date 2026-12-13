import { describe, expect, it } from "vitest";
import { parseCount, parseGramsToMg, parsePercentToBp, parsePurityPpt, parseRupeesToPaise } from "./parse";

describe("parseGramsToMg (what a person types -> integer mg, string maths only)", () => {
  it.each([
    ["100", 100000],
    ["100.000", 100000],
    ["100.5", 100500],
    ["95.2", 95200],
    ["87.203", 87203],
    ["0.001", 1],
    [".5", 500],
    ["  1.374 ", 1374],
    ["100 g", 100000],
    ["100g", 100000],
    ["१००.५", 100500],
    ["೯೫.೨", 95200],
    ["1,000.5", 1000500],
    ["0", 0],
  ])("%j -> %i mg", (input, mg) => {
    expect(parseGramsToMg(input)).toEqual({ ok: true, value: mg });
  });

  it("never goes through floats: 0.1+0.2 style values are exact", () => {
    expect(parseGramsToMg("0.3")).toEqual({ ok: true, value: 300 });
    expect(parseGramsToMg("4.35")).toEqual({ ok: true, value: 4350 });
    expect(parseGramsToMg("1.005")).toEqual({ ok: true, value: 1005 });
  });

  it.each([
    ["", "EMPTY"],
    ["   ", "EMPTY"],
    ["1.0005", "TOO_PRECISE"],
    ["-1", "INVALID"],
    ["1.2.3", "INVALID"],
    ["abc", "INVALID"],
    ["1e3", "INVALID"],
    ["12 kg", "INVALID"],
    ["99999999", "TOO_LARGE"],
  ])("rejects %j as %s", (input, reason) => {
    expect(parseGramsToMg(input)).toEqual({ ok: false, reason });
  });

  it("can require a positive value", () => {
    expect(parseGramsToMg("0", { min: 1 })).toEqual({ ok: false, reason: "TOO_SMALL" });
  });
});

describe("parsePercentToBp", () => {
  it.each([
    ["3", 300],
    ["3.3", 330],
    ["3.30", 330],
    ["0.05", 5],
    ["3%", 300],
    ["100", 10000],
  ])("%j -> %i bp", (s, bp) => expect(parsePercentToBp(s)).toEqual({ ok: true, value: bp }));
  it.each([
    ["3.305", "TOO_PRECISE"],
    ["101", "TOO_LARGE"],
    ["-1", "INVALID"],
    ["", "EMPTY"],
  ])("rejects %j as %s", (s, r) => expect(parsePercentToBp(s)).toEqual({ ok: false, reason: r }));
});

describe("parseRupeesToPaise", () => {
  it.each([
    ["450", 45000],
    ["450.5", 45050],
    ["₹ 1,250.75", 125075],
    ["0.01", 1],
  ])("%j -> %i paise", (s, p) => expect(parseRupeesToPaise(s)).toEqual({ ok: true, value: p }));
  it.each([
    ["1.005", "TOO_PRECISE"],
    ["x", "INVALID"],
  ])("rejects %j", (s, r) => expect(parseRupeesToPaise(s)).toEqual({ ok: false, reason: r }));
});

describe("parsePurityPpt", () => {
  it.each([
    ["916", 916],
    ["999", 999],
    ["750", 750],
    ["1000", 1000],
  ])("%j -> %i", (s, v) => expect(parsePurityPpt(s)).toEqual({ ok: true, value: v }));
  it.each([
    ["91.6", "INVALID"],
    ["1001", "TOO_LARGE"],
    ["0", "TOO_SMALL"],
    ["", "EMPTY"],
  ])("rejects %j as %s", (s, r) => expect(parsePurityPpt(s)).toEqual({ ok: false, reason: r }));
});

describe("parseCount", () => {
  it.each([
    ["0", 0],
    ["12", 12],
    ["१२", 12],
  ])("%j -> %i", (s, v) => expect(parseCount(s)).toEqual({ ok: true, value: v }));
  it.each([
    ["1.5", "INVALID"],
    ["-2", "INVALID"],
    ["10000", "TOO_LARGE"],
  ])("rejects %j", (s, r) => expect(parseCount(s)).toEqual({ ok: false, reason: r }));
  it("treats empty as 0 only when allowed", () => {
    expect(parseCount("", { emptyAsZero: true })).toEqual({ ok: true, value: 0 });
    expect(parseCount("")).toEqual({ ok: false, reason: "EMPTY" });
  });
});
