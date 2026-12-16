import assert from "node:assert/strict";
import test from "node:test";

import { API_V1, apiV1Path, normalizeApiBaseUrl } from "../../src/api/apiContract.js";

test("web client uses the stable v1 API contract", () => {
  assert.equal(API_V1.version, "v1");
  assert.equal(API_V1.basePath, "/api/v1");
  assert.equal(apiV1Path(API_V1.routes.health), "/health/");
  assert.equal(apiV1Path("charities/campaigns/public/"), "/charities/campaigns/public/");
  assert.equal(normalizeApiBaseUrl("https://api.example.test/api"), "https://api.example.test/api/v1");
  assert.equal(normalizeApiBaseUrl("https://api.example.test/api/v1/"), "https://api.example.test/api/v1");
});

test("live v1 API contract returns the required public shape when configured", async (t) => {
  const baseUrl = process.env.API_CONTRACT_BASE_URL?.trim();
  if (!baseUrl) {
    t.skip("API_CONTRACT_BASE_URL is not configured.");
    return;
  }

  const response = await fetch(`${baseUrl.replace(/\/+$/, "")}/`);
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.version, "v1");
  assert.equal(body.status, "stable");
});
