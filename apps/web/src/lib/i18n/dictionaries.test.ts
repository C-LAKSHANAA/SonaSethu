import { describe, expect, it } from "vitest";
import { UI_LANGUAGES } from "@/lib/api/types";
import { dictionaries, translate } from "./dictionaries";

describe("translation dictionaries", () => {
  const enKeys = Object.keys(dictionaries["en-IN"]).sort();

  it.each(UI_LANGUAGES)("%s has exactly the same keys as en-IN", (lang) => {
    expect(Object.keys(dictionaries[lang]).sort()).toEqual(enKeys);
  });

  it.each(UI_LANGUAGES)("%s has no empty strings", (lang) => {
    for (const [k, v] of Object.entries(dictionaries[lang])) expect(v, k).not.toBe("");
  });

  it.each(UI_LANGUAGES)("%s keeps every {placeholder} used in English", (lang) => {
    for (const k of enKeys) {
      const ph = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort();
      const en = dictionaries["en-IN"][k as keyof (typeof dictionaries)["en-IN"]];
      const other = dictionaries[lang][k as keyof (typeof dictionaries)["en-IN"]];
      expect(ph(other), `${lang}:${k}`).toEqual(ph(en));
    }
  });

  it("interpolates placeholders and leaves numbers as given (already formatted)", () => {
    expect(translate("en-IN", "login.codeSent", { phone: "+91 98765 43210" })).toContain(
      "+91 98765 43210",
    );
  });
});
