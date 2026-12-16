import { preview } from "vite";

const server = await preview({
  preview: {
    host: "0.0.0.0",
    port: 4173,
    strictPort: true,
  },
});

let shuttingDown = false;

async function shutdown() {
  if (shuttingDown) return;
  shuttingDown = true;

  await new Promise((resolve, reject) => {
    server.httpServer.close((error) => (error ? reject(error) : resolve()));
  });
}

for (const signal of ["SIGINT", "SIGTERM", "SIGBREAK"]) {
  process.on(signal, async () => {
    try {
      await shutdown();
      process.exit(0);
    } catch (error) {
      console.error("Unable to close the E2E preview server:", error);
      process.exit(1);
    }
  });
}
