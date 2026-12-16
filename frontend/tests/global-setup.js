/* global process */

import { execFile, spawn } from "node:child_process";
import { promisify } from "node:util";
import { setTimeout as delay } from "node:timers/promises";

const execFileAsync = promisify(execFile);
const previewUrl = "http://127.0.0.1:4173";

async function isPreviewReady() {
  try {
    const response = await fetch(previewUrl);
    return response.ok;
  } catch {
    return false;
  }
}

async function waitForPreview() {
  for (let attempt = 0; attempt < 120; attempt += 1) {
    if (await isPreviewReady()) return;
    await delay(250);
  }

  throw new Error(`The E2E preview server did not start at ${previewUrl}.`);
}

async function stopPreview(child) {
  if (child.exitCode !== null) return;

  if (process.platform === "win32") {
    await execFileAsync("taskkill", ["/PID", String(child.pid), "/T", "/F"]).catch(
      () => undefined,
    );
    return;
  }

  child.kill("SIGTERM");
  await Promise.race([new Promise((resolve) => child.once("exit", resolve)), delay(5000)]);
  if (child.exitCode === null) child.kill("SIGKILL");
}

export default async function globalSetup() {
  if (process.env.E2E_BASE_URL) return;

  if (process.env.REUSE_E2E_SERVER === "true" && (await isPreviewReady())) {
    return;
  }

  const child = spawn(process.execPath, ["scripts/e2e-server.mjs"], {
    cwd: process.cwd(),
    stdio: "inherit",
    windowsHide: true,
  });

  await waitForPreview().catch(async (error) => {
    await stopPreview(child);
    throw error;
  });

  return async () => stopPreview(child);
}
