/* global process */

import { expect, test } from "@playwright/test";

const login = process.env.E2E_LOGIN;
const password = process.env.E2E_PASSWORD;
const expectedRole = process.env.E2E_EXPECTED_ROLE || "NORMAL_USER";

const expectedRoutes = {
  CHARITY: /\/charity\/dashboard/,
  SUPERADMIN: /\/superadmin\/dashboard/,
  VERIFICATION_OFFICER: /\/superadmin\/dashboard/,
  NORMAL_USER: /\/user\/dashboard/,
};

test("staging user can sign in and reach the protected workspace", async ({ page }) => {
  test.skip(
    !process.env.E2E_BASE_URL || !login || !password,
    "Authenticated staging credentials and E2E_BASE_URL are required.",
  );

  await page.goto("/login");
  await page.getByRole("textbox", { name: /username or email/i }).fill(login);
  await page.getByRole("textbox", { name: /password/i }).fill(password);
  await page.getByRole("button", { name: /^login$/i }).click();

  await expect(page).toHaveURL(expectedRoutes[expectedRole] || expectedRoutes.NORMAL_USER);
  await expect
    .poll(() => page.evaluate(() => localStorage.getItem("charity_access_token")))
    .not.toBeNull();
});
