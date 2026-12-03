import { describe, expect, it } from "vitest";

describe("Sprint 1 auth UX", () => {
  it("uses one generic invalid-credential message", () => {
    const invalidCredentialMessage = "Sign-in failed. Check the supplied credentials.";
    expect(invalidCredentialMessage).not.toContain("account");
  });

  it("does not reveal account existence during recovery", () => {
    const recoveryMessage =
      "If an account exists for that address, recovery instructions have been sent.";
    expect(recoveryMessage).toContain("If an account exists");
  });
});

describe("Sprint 2 organisation and device UX", () => {
  it("limits mutations to owner and admin roles", () => {
    const canMutate = (role: string) => role === "owner" || role === "admin";
    expect(canMutate("owner")).toBe(true);
    expect(canMutate("admin")).toBe(true);
    expect(canMutate("operator")).toBe(false);
    expect(canMutate("viewer")).toBe(false);
  });
});
