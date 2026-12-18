import assert from "node:assert/strict";
import { once } from "node:events";
import { createHash } from "node:crypto";
import { createServer } from "node:http";

async function listen(server) {
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return server.address().port;
}

async function close(server) {
  if (server.listening) {
    const closed = once(server, "close");
    server.close();
    server.closeAllConnections();
    await closed;
  }
}

function digest(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

async function verifyProxy() {
  const received = [];
  const upstreamError = { error: { code: "test_error", message: "Lỗi thử nghiệm" } };
  const backend = createServer(async (request, response) => {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    received.push({
      method: request.method,
      url: request.url,
      contentType: request.headers["content-type"],
      body: Buffer.concat(chunks),
    });
    response.writeHead(422, {
      "content-type": "application/json",
      "x-upstream": "test-backend",
    });
    response.end(JSON.stringify(upstreamError));
  });
  const frontend = createServer();
  let app;
  try {
    const backendPort = await listen(backend);
    process.env.BACKEND_ORIGIN = `http://127.0.0.1:${backendPort}`;
    process.env.BACKEND_PROXY_TIMEOUT_MS = "120000";
    process.env.NEXT_STANDALONE = "0";
    process.env.NEXT_TELEMETRY_DISABLED = "1";

    const { default: next } = await import("next");
    const frontendPort = await listen(frontend);
    app = next({
      dev: true,
      webpack: true,
      hostname: "127.0.0.1",
      port: frontendPort,
      httpServer: frontend,
    });
    await app.prepare();
    frontend.on("request", app.getRequestHandler());

    const origin = `http://127.0.0.1:${frontendPort}`;
    const jsonBody = { dish_id: "bun_moc", selected_portion: "standard" };
    const image = Buffer.alloc(15_000_000, 0x61);
    const form = new FormData();
    form.append("image", new Blob([image], { type: "image/jpeg" }), "meal.jpg");
    form.append("use_photo_anyway", "true");

    const responses = [
      await fetch(`${origin}/api/v1/meals?date=2026-12-18&tag=a&tag=b`),
      await fetch(`${origin}/api/v1/meals/confirm`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(jsonBody),
      }),
      await fetch(`${origin}/api/v1/meals/scan`, { method: "POST", body: form }),
    ];

    for (const response of responses) {
      assert.equal(response.status, 422);
      assert.equal(response.headers.get("x-upstream"), "test-backend");
      assert.deepEqual(await response.json(), upstreamError);
    }

    assert.equal(received.length, 3);
    assert.equal(received[0].method, "GET");
    const getUrl = new URL(received[0].url, origin);
    assert.equal(getUrl.pathname, "/api/v1/meals");
    assert.equal(getUrl.searchParams.get("date"), "2026-12-18");
    assert.deepEqual(getUrl.searchParams.getAll("tag"), ["a", "b"]);
    assert.equal(received[1].method, "POST");
    assert.equal(received[1].url, "/api/v1/meals/confirm");
    assert.deepEqual(JSON.parse(received[1].body.toString()), jsonBody);

    assert.equal(received[2].method, "POST");
    assert.equal(received[2].url, "/api/v1/meals/scan");
    const forwardedForm = await new Response(received[2].body, {
      headers: { "content-type": received[2].contentType },
    }).formData();
    const forwardedImage = forwardedForm.get("image");
    assert.equal(forwardedImage.name, "meal.jpg");
    assert.equal(forwardedImage.size, image.length);
    assert.equal(digest(Buffer.from(await forwardedImage.arrayBuffer())), digest(image));
    assert.equal(forwardedForm.get("use_photo_anyway"), "true");
  } finally {
    await close(frontend);
    await app?.close();
    await close(backend);
  }
}

let exitCode = 0;
try {
  await verifyProxy();
  console.log("API proxy test passed (GET, JSON and 15 MB multipart upload).");
} catch (error) {
  console.error(error);
  exitCode = 1;
}

// The Next.js development server can retain file watchers after app.close().
process.exit(exitCode);
