import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";

import { describe, expect, it } from "vitest";

// Guard rail: the Gemini key (or any Gemini endpoint) must never appear in frontend code.
// All model calls go through the backend.
const SRC = path.resolve(__dirname, "..");
const ROOT = path.resolve(SRC, "..");
const FORBIDDEN = [/GEMINI_API_KEY/, /generativelanguage\.googleapis\.com/, /@google\/genai/];

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = path.join(dir, name);
    if (statSync(full).isDirectory()) return files(full);
    return /\.(ts|tsx|js|jsx|html|json)$/.test(name) ? [full] : [];
  });
}

describe("frontend secrets", () => {
  it("never references the Gemini API key or Gemini endpoints", () => {
    const self = path.resolve(__filename);
    const candidates = [
      ...files(SRC).filter((f) => f !== self),
      path.join(ROOT, "index.html"),
      path.join(ROOT, "vite.config.ts"),
      path.join(ROOT, "package.json"),
    ];
    const offenders = candidates.filter((f) => FORBIDDEN.some((re) => re.test(readFileSync(f, "utf8"))));
    expect(offenders).toEqual([]);
  });

  it("only exposes VITE_-prefixed variables, none of them secret", () => {
    const keys = Object.keys(import.meta.env).filter((k) => k.startsWith("VITE_"));
    expect(keys.some((k) => /KEY|SECRET|TOKEN|GEMINI/i.test(k))).toBe(false);
  });
});
