# HopeLedger frontend

The HopeLedger web client is a React application built with Vite. It expects
the stable Django API v1 contract at the URL configured by
`VITE_API_BASE_URL`.

## Local setup

From this directory:

```powershell
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Adjust `.env.local` if the backend is running on a different host or port.
The backend should be started separately from the repository's `backend/`
directory.

## Verification

```powershell
npm run lint
npm run build
npx playwright install chromium
npm run test:e2e
```

The end-to-end tests use the Vite preview server. API-driven scenarios still
require a reachable backend and suitable test data. The contract checks can be
run independently with `npm run test:contracts`.
