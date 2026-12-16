export const API_V1 = Object.freeze({
  version: "v1",
  basePath: "/api/v1",
  routes: Object.freeze({
    contract: "/",
    health: "/health/",
    publicCampaigns: "/charities/campaigns/public/",
    publicLedger: "/donations/ledger/",
  }),
});

export function normalizeApiBaseUrl(value) {
  const base = String(value || "").trim().replace(/\/+$/, "");
  if (!base) return "";
  return base.endsWith("/v1") ? base : `${base}/v1`;
}

export function apiV1Path(route) {
  return route.startsWith("/") ? route : `/${route}`;
}
