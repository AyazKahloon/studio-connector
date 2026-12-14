import { describe, expect, it } from "vitest";
import { readGreeting } from "./greeting";

describe("readGreeting", () => {
  it("prefers structuredContent", () => {
    expect(
      readGreeting({ structuredContent: { message: "Hi", served_at: "t" }, content: [{ type: "text", text: "x" }] }),
    ).toEqual({ message: "Hi", served_at: "t" });
  });
  it("falls back to the first text block", () => {
    expect(readGreeting({ content: [{ type: "text", text: "Hello" }] })).toEqual({ message: "Hello", served_at: "" });
  });
  it("returns null for nothing", () => {
    expect(readGreeting(undefined)).toBeNull();
  });
});
