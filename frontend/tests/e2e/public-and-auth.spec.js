import { expect, test } from "@playwright/test";

test("public landing page renders the trust message", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByText("A calm, trusted platform where every rupee is traceable.")
  ).toBeVisible();
  await expect(
    page.getByRole("banner").getByRole("link", { name: "Login" })
  ).toBeVisible();
});

test("login page exposes accessible credentials fields", async ({ page }) => {
  await page.goto("/login");

  await expect(page.getByRole("textbox", { name: /username or email/i })).toBeVisible();
  await expect(page.getByRole("textbox", { name: /password/i })).toBeVisible();
  await expect(page.getByRole("button", { name: /login/i })).toBeVisible();
});

test("protected user route redirects unauthenticated visitors", async ({ page }) => {
  await page.goto("/user/dashboard");

  await expect(page).toHaveURL(/\/login/);
});
