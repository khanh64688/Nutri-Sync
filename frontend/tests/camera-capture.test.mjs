import assert from "node:assert/strict";
import { once } from "node:events";
import { createServer } from "node:http";
import { chromium, devices, webkit } from "playwright";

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

const phoReview = {
  dish_id: "pho_ga", dish_name: "Phở gà", dish_type: "soup_dish",
  base_calories: 500, base_macronutrients: { protein_g: 25, carbs_g: 55, fat_g: 15 },
  portion_coefficients: { small: 0.8, standard: 1, large: 1.3 },
  tolerance_percentage: 20,
  toppings: [{
    topping_id: "them_thit_ga", name: "Thịt gà thêm", additional_calories: 100,
    additional_macronutrients: { protein_g: 10, carbs_g: 0, fat_g: 4 },
  }],
};
const comTamReview = {
  dish_id: "com_tam_suon", dish_name: "Cơm tấm sườn nướng", dish_type: "dry_dish",
  base_calories: 620, base_macronutrients: { protein_g: 28, carbs_g: 84, fat_g: 18, fiber_g: 2.5 },
  portion_coefficients: { small: 0.8, standard: 1, large: 1.3 },
  tolerance_percentage: 12,
  toppings: [{
    topping_id: "them_trung_op_la", name: "Trứng ốp la", additional_calories: 90,
    additional_macronutrients: { protein_g: 6.5, carbs_g: 0.5, fat_g: 7 },
  }],
};
const recognized = {
  scan_id: "scan-recognized",
  status: "recognized",
  source: "jev",
  dish_name: "Phở gà",
  dish_id: "pho_ga",
  nutrition_estimation: {
    calories: { min_kcal: 400, nominal_kcal: 500, max_kcal: 600, tolerance_percentage: 20 },
    macronutrients: { protein_g: 25, carbs_g: 55, fat_g: 15 },
    weight_gram: 500,
    portion_applied: "standard",
    portion_multiplier: 1,
    applied_toppings: [],
  },
  alternatives: [{ dish_id: "com_tam_suon", dish_name: "Cơm tấm sườn nướng", score: 0.2 }],
  review_options: [phoReview, comTamReview],
};

const corrected = {
  scan_id: recognized.scan_id, status: "recognized", source: "vlm",
  dish_id: comTamReview.dish_id, dish_name: comTamReview.dish_name,
  nutrition_estimation: {
    calories: { min_kcal: 516, nominal_kcal: 586, max_kcal: 656, tolerance_percentage: 12 },
    macronutrients: { protein_g: 28.9, carbs_g: 67.7, fat_g: 21.4, fiber_g: 2 },
    weight_gram: 360, portion_applied: "small", portion_multiplier: 0.8,
    applied_toppings: ["them_trung_op_la"],
  },
  review_options: [comTamReview],
};

// Small, valid WebP and HEIC fixtures. WebKit can decode WebP even when its
// Canvas implementation cannot encode it, and HEIC support varies by platform.
const WEBP = Buffer.from("UklGRkYAAABXRUJQVlA4IDoAAABwAwCdASogADAAPm02l0ikIyIhJWgAgA2JZwB2APwAAIPB43AA/qTX//4VfG5C1v//8D8unDEAAAAA", "base64");
const HEIC = Buffer.from(
  "AAAAHGZ0eXBoZWljAAAAAG1pZjFoZWljbWlhZgAAAX1tZXRhAAAAAAAAACFoZGxyAAAAAAAAAABwaWN0AAAAAAAAAAAAAAAAAAAAACJpbG9jAAAAAERAAAEAAQAAAAABoQABAAAAAAAAAB4AAAAjaWluZgAAAAAAAQAAABVpbmZlAgAAAAABAABodmMxAAAAAA5waXRtAAAAAAABAAAA/WlwcnAAAADdaXBjbwAAAHZodmNDAQNwAAAAkAAAAAAAHvAA/P34+AAADwNgAAEAGEABDAH//wNwAAADAJAAAAMAAAMAHroCQGEAAQAqQgEBA3AAAAMAkAAAAwAAAwAeoCCBBZbq5Ka5uAhoMCAAAAMDIAAAAwAhYgABAAZEAcFzwIkAAAATY29scm5jbHgAAQANAAaAAAAAFGlzcGUAAAAAAAAAQAAAAEAAAAAoY2xhcAAAACAAAAABAAAAMAAAAAH////gAAAAAv////AAAAACAAAAEHBpeGkAAAAAAwgICAAAABhpcG1hAAAAAAAAAAEAAQWBAgMFhAAAACZtZGF0AAAAGigBrw7gV4YDkVfZ6f//tujkPvQDX3GIk/fA",
  "base64",
);

async function uploadFromPicker(page, buttonName, file) {
  const chooser = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: buttonName, exact: true }).click();
  await (await chooser).setFiles(file);
}

async function createPhoto(page, type, width, height, withFood = false) {
  const dataUrl = await page.evaluate(async ({ type, width, height, withFood }) => {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    if (withFood) {
      const photo = new Image();
      photo.src = "/meal-example.jpg";
      await photo.decode();
      context.drawImage(photo, 0, 0, width, height);
    } else {
      context.fillStyle = "#d29959";
      context.fillRect(width / 4, height / 4, width / 2, height / 2);
    }
    return canvas.toDataURL(type, 0.95);
  }, { type, width, height, withFood });
  assert.ok(dataUrl.startsWith(`data:${type};`));
  return Buffer.from(dataUrl.split(",")[1], "base64");
}

async function inspectJpeg(page, file) {
  assert.equal(file.name, "meal.jpg");
  assert.equal(file.type, "image/jpeg");
  assert.ok(file.size > 0 && file.size <= 500_000);
  return page.evaluate(async (base64) => {
    const bytes = Uint8Array.from(atob(base64), (character) => character.charCodeAt(0));
    const bitmap = await createImageBitmap(new Blob([bytes], { type: "image/jpeg" }));
    const canvas = document.createElement("canvas");
    const context = canvas.getContext("2d");
    context.drawImage(bitmap, 0, 0);
    const pixel = Array.from(context.getImageData(0, 0, 1, 1).data);
    const size = { width: bitmap.width, height: bitmap.height, pixel };
    bitmap.close();
    return size;
  }, Buffer.from(await file.arrayBuffer()).toString("base64"));
}

async function verifyMealReview(page, api, received, photo) {
  await page.reload();
  const scan = page.getByRole("button", { name: "Quét món ăn", exact: true });
  const save = page.getByRole("button", { name: "Xác nhận & Lưu", exact: true });
  const wrongDish = page.getByRole("button", { name: "Sai món", exact: true });
  const chooseNone = page.getByRole("button", { name: "Không phải các món này", exact: true });

  api.scanReply = { status: 200, body: recognized };
  await uploadFromPicker(page, "Chọn ảnh", photo);
  await scan.click();
  await page.getByRole("heading", { name: "Phở gà" }).waitFor();
  const scanCount = received.length;
  assert.equal(await page.getByRole("button", { name: "Vừa", exact: true }).getAttribute("aria-pressed"), "true");
  await page.getByText(/Món nước có biên độ sai số rộng hơn/).waitFor();
  await page.getByRole("button", { name: "Lớn", exact: true }).click();
  await page.getByText("520 – 780 kcal").waitFor();
  await page.getByRole("checkbox", { name: /Thịt gà thêm/ }).check();
  await page.getByText("600 – 900 kcal").waitFor();
  await page.getByText("42,5 g", { exact: true }).waitFor();

  await wrongDish.click();
  await page.getByRole("button", { name: "Cơm tấm sườn nướng" }).click();
  await page.getByRole("heading", { name: "Cơm tấm sườn nướng" }).waitFor();
  assert.equal(await page.getByRole("button", { name: "Vừa", exact: true }).getAttribute("aria-pressed"), "true");
  assert.ok(!(await page.getByRole("checkbox", { name: /Trứng ốp la/ }).isChecked()));
  await page.getByText("546 – 694 kcal").waitFor();
  await page.getByRole("button", { name: "Nhỏ", exact: true }).click();
  await page.getByRole("checkbox", { name: /Trứng ốp la/ }).check();
  await page.getByText("516 – 656 kcal").waitFor();
  assert.equal(received.length, scanCount, "Local review edits must not request recognition");
  assert.equal(api.rejects.length, 0);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

  api.confirmReply = { status: 500, body: { error: { code: "save_failed", message: "Không thể lưu bữa ăn." } } };
  await save.click();
  await page.getByText("Không thể lưu bữa ăn.", { exact: true }).waitFor();
  assert.ok(await page.getByRole("checkbox", { name: /Trứng ốp la/ }).isChecked());
  assert.equal(await page.getByRole("button", { name: "Nhỏ", exact: true }).getAttribute("aria-pressed"), "true");

  const confirmed = {
    meal_id: "meal-1", logged_at: "2026-12-19T04:00:00Z", dish_id: comTamReview.dish_id,
    dish_name: comTamReview.dish_name, portion: "small", confirmed_calories: 586,
    confirmed_macronutrients: corrected.nutrition_estimation.macronutrients, applied_toppings: ["them_trung_op_la"],
  };
  api.confirmReply = { status: 201, body: confirmed };
  let releaseConfirm;
  api.confirmGate = new Promise((resolve) => { releaseConfirm = resolve; });
  try {
    await save.click();
    const saving = page.getByRole("button", { name: "Đang lưu…" });
    await saving.waitFor();
    assert.ok(await saving.isDisabled());
    assert.ok(await page.getByRole("button", { name: "Chụp lại" }).isDisabled());
    assert.ok(await page.getByRole("checkbox", { name: /Trứng ốp la/ }).isDisabled());
  } finally {
    releaseConfirm();
    api.confirmGate = null;
  }
  await page.getByText("Đã lưu bữa ăn", { exact: true }).waitFor();
  await page.getByText("586 kcal", { exact: true }).waitFor();
  assert.equal(await save.count(), 0);
  const selection = {
    scan_id: recognized.scan_id, dish_id: comTamReview.dish_id, dish_name: comTamReview.dish_name,
    selected_portion: "small", selected_toppings: ["them_trung_op_la"],
  };
  assert.deepEqual(api.confirms, [selection, selection]);
  assert.equal(received.length, scanCount);

  // Unsupported dishes have no estimate. Only an explicit manual calorie entry enables saving.
  api.scanReply = { status: 200, body: { scan_id: "manual", status: "unsupported", unsupported_dish_name: "Bánh lạ" } };
  await uploadFromPicker(page, "Chọn ảnh mới", photo);
  await scan.click();
  await page.getByText("Chưa hỗ trợ tính calo").waitFor();
  assert.equal(await save.count(), 0);
  await page.getByRole("button", { name: "Nhập calo thủ công" }).click();
  const calories = page.getByRole("spinbutton", { name: "Lượng calo của bạn (kcal)" });
  assert.ok(await save.isDisabled());
  await calories.fill("5001");
  assert.ok(await save.isDisabled());
  await calories.fill("432");
  api.confirmReply = { status: 201, body: {
    meal_id: "meal-2", dish_id: null, dish_name: "Bánh lạ", portion: null,
    confirmed_calories: 432, confirmed_macronutrients: null,
  } };
  await save.click();
  await page.getByText("432 kcal", { exact: true }).waitFor();
  assert.deepEqual(api.confirms[2], { scan_id: "manual", dish_id: null, dish_name: "Bánh lạ", custom_calories: 432 });

  // Retake override sends the prepared photo again only after an explicit tap.
  api.scanReply = { status: 200, body: { scan_id: "retake-review", status: "needs_retake", needs_retake: true, retake_reason: "dark" } };
  await uploadFromPicker(page, "Chọn ảnh mới", photo);
  await scan.click();
  await page.getByRole("heading", { name: "Ảnh quá tối" }).waitFor();
  const previousUpload = received.at(-1);
  api.scanReply = { status: 200, body: { ...recognized, scan_id: "override" } };
  await page.getByRole("button", { name: "Dùng ảnh này" }).click();
  await page.getByRole("heading", { name: "Phở gà" }).waitFor();
  assert.equal(api.overrides.at(-1), "true");
  assert.deepEqual(await previousUpload.arrayBuffer(), await received.at(-1).arrayBuffer());

  // Rejection reuses the scan session, retains review on provider failure, then applies new results.
  const beforeReject = received.length;
  await wrongDish.click();
  api.rejectReply = { status: 502, body: { error: { code: "recognition_failed", message: "Không thể nhận dạng món ăn." } } };
  await chooseNone.click();
  await page.getByText("Không thể nhận dạng món ăn.", { exact: true }).waitFor();
  api.rejectReply = { status: 200, body: { ...corrected, scan_id: "override" } };
  await chooseNone.click();
  await page.getByRole("heading", { name: "Cơm tấm sườn nướng" }).waitFor();
  assert.equal(received.length, beforeReject);
  assert.deepEqual(api.rejects, Array(2).fill({ path: "/api/v1/meals/scan/override/reject", body: { rejected_dish_id: "pho_ga" } }));
  assert.ok(await page.getByRole("checkbox", { name: /Trứng ốp la/ }).isChecked());
  assert.equal(await page.getByRole("button", { name: "Nhỏ", exact: true }).getAttribute("aria-pressed"), "true");
  await page.getByText("516 – 656 kcal").waitFor();

  api.confirmReply = { status: 404, body: { error: { code: "scan_not_found", message: "Phiên quét đã hết hạn." } } };
  await save.click();
  await page.getByText("Phiên quét đã hết hạn.", { exact: true }).waitFor();
  assert.deepEqual(api.confirms[3], { ...selection, scan_id: "override" });
  assert.ok(await save.isDisabled());
  assert.equal(received.length, beforeReject);
  api.scanReply = { status: 200, body: { ...recognized, scan_id: "fresh" } };
  await page.getByRole("button", { name: "Quét lại ảnh" }).click();
  await page.getByRole("heading", { name: "Phở gà" }).waitFor();
  assert.equal(received.length, beforeReject + 1);
  api.confirmReply = { status: 409, body: { error: { code: "scan_confirmed", message: "Bữa ăn đã được xác nhận." } } };
  await save.click();
  await page.getByText("Đã lưu bữa ăn", { exact: true }).waitFor();
  assert.equal(await save.count(), 0);
}

async function verifyScan() {
  const received = [];
  const api = {
    scanReply: { status: 200, body: recognized },
    rejectReply: { status: 200, body: corrected },
    confirmReply: { status: 201, body: null },
    overrides: [], rejects: [], confirms: [], confirmGate: null,
  };
  let releaseFirst;
  const firstScan = new Promise((resolve) => { releaseFirst = resolve; });

  const backend = createServer(async (request, response) => {
    assert.equal(request.method, "POST");
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const bytes = Buffer.concat(chunks);
    let reply;
    if (request.url === "/api/v1/meals/scan") {
      const form = await new Response(bytes, {
        headers: { "content-type": request.headers["content-type"] },
      }).formData();
      received.push(form.get("image"));
      api.overrides.push(form.get("use_photo_anyway"));
      if (received.length === 1) await firstScan;
      reply = api.scanReply;
    } else if (request.url === "/api/v1/meals/confirm") {
      api.confirms.push(JSON.parse(bytes.toString()));
      await api.confirmGate;
      reply = api.confirmReply;
    } else {
      assert.match(request.url, /\/api\/v1\/meals\/scan\/[^/]+\/reject$/);
      api.rejects.push({ path: request.url, body: JSON.parse(bytes.toString()) });
      reply = api.rejectReply;
    }
    response.writeHead(reply.status, { "content-type": "application/json" });
    response.end(JSON.stringify(reply.body));
  });
  const frontend = createServer();
  let app;
  let browser;

  try {
    const backendPort = await listen(backend);
    process.env.BACKEND_ORIGIN = `http://127.0.0.1:${backendPort}`;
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

    const useWebKit = process.argv.includes("--webkit");
    browser = await (useWebKit ? webkit : chromium).launch();
    const context = await browser.newContext(devices[useWebKit ? "iPhone 13" : "Pixel 7"]);
    const page = await context.newPage();
    await page.goto(`http://127.0.0.1:${frontendPort}`);
    const camera = page.locator('input[type="file"][capture]');
    assert.equal(await camera.getAttribute("capture"), "environment");
    const scan = page.getByRole("button", { name: "Quét món ăn", exact: true });
    const preview = page.getByAltText("Ảnh món ăn đã chọn");
    const errorAlert = page.getByRole("region", { name: "Quét món ăn" }).getByRole("alert");

    // Generate a 12 MP JPEG from the existing sample photo, much larger than the upload cap.
    const phonePhoto = await createPhoto(page, "image/jpeg", 4000, 3000, true);
    assert.ok(phonePhoto.length > 500_000);
    await page.evaluate(() => {
      document.addEventListener("change", () => {
        const started = performance.now();
        const status = document.getElementById("capture-status");
        const observer = new MutationObserver(() => {
          if (status.textContent.includes("Ảnh đã sẵn sàng")) {
            window.photoPreparationMs = performance.now() - started;
            observer.disconnect();
          }
        });
        observer.observe(status, { childList: true, subtree: true, characterData: true });
      }, { capture: true, once: true });
    });
    await uploadFromPicker(page, "Chọn ảnh", {
      name: "phone.jpg", mimeType: "image/jpeg", buffer: phonePhoto,
    });
    await preview.waitFor();
    await scan.waitFor();
    const elapsed = Math.round(await page.evaluate(() => window.photoPreparationMs));
    assert.ok(Number.isFinite(elapsed));
    assert.equal(received.length, 0, "Selecting a photo must never submit a scan");

    await scan.click();
    await page.getByText("Đang nhận diện món ăn…").waitFor();
    assert.ok(await page.getByRole("button", { name: "Đang quét…" }).isDisabled());
    assert.ok(await page.getByRole("button", { name: "Chụp lại" }).isDisabled());
    assert.ok(await page.getByRole("button", { name: "Chọn ảnh khác" }).isDisabled());
    releaseFirst();
    await page.getByRole("heading", { name: "Phở gà" }).waitFor();
    await page.getByText("400 – 600 kcal").waitFor();
    assert.equal(received.length, 1);
    const jpeg = await inspectJpeg(page, received[0]);
    assert.deepEqual([jpeg.width, jpeg.height], [1024, 768]);
    console.log(`12 MP JPEG: ${phonePhoto.length} → ${received[0].size} bytes, selection to ready ${elapsed} ms (${useWebKit ? "WebKit" : "Chromium"}).`);

    // Camera selection and retry after an API error, using a transparent PNG.
    const png = await createPhoto(page, "image/png", 800, 600);
    api.scanReply = { status: 502, body: { error: { code: "scan_failed", message: "Không thể nhận diện ảnh." } } };
    await uploadFromPicker(page, "Chụp lại", { name: "camera.png", mimeType: "image/png", buffer: png });
    await scan.click();
    await errorAlert.waitFor();
    assert.match(await errorAlert.innerText(), /Không thể nhận diện ảnh/);
    const pngJpeg = await inspectJpeg(page, received[1]);
    assert.deepEqual([pngJpeg.width, pngJpeg.height], [800, 600]);
    assert.deepEqual(pngJpeg.pixel, [255, 255, 255, 255]);

    api.scanReply = { status: 200, body: { scan_id: "unsupported", status: "unsupported", unsupported_dish_name: "Bánh lạ" } };
    await page.getByRole("button", { name: "Thử quét lại" }).click();
    await page.getByRole("heading", { name: "Bánh lạ" }).waitFor();
    await page.getByText("Chưa hỗ trợ tính calo").waitFor();
    assert.equal(await page.getByText(/kcal/).count(), 0);
    assert.deepEqual(await received[1].arrayBuffer(), await received[2].arrayBuffer());

    // WebP and a retake response, followed by selecting the same file for a new scan.
    const webp = { name: "gallery.webp", mimeType: "image/webp", buffer: WEBP };
    api.scanReply = { status: 200, body: { scan_id: "retake", status: "needs_retake", needs_retake: true, retake_reason: "blurry" } };
    await uploadFromPicker(page, "Chọn ảnh khác", webp);
    await scan.click();
    await page.getByRole("heading", { name: "Ảnh bị mờ" }).waitFor();
    const webpJpeg = await inspectJpeg(page, received[3]);
    assert.deepEqual([webpJpeg.width, webpJpeg.height], [32, 48]);

    api.scanReply = { status: 200, body: { scan_id: "uncertain", status: "uncertain", note: "Vui lòng kiểm tra lại." } };
    await uploadFromPicker(page, "Chọn ảnh khác", webp);
    await scan.click();
    await page.getByRole("heading", { name: "Chưa xác định được món ăn" }).waitFor();
    assert.equal(received.length, 5);

    // Reject unsupported and corrupt images locally before the API is called.
    await uploadFromPicker(page, "Chọn ảnh khác", { name: "bad.txt", mimeType: "text/plain", buffer: Buffer.from("not an image") });
    await errorAlert.waitFor();
    assert.match(await errorAlert.innerText(), /Vui lòng chọn ảnh JPEG/);
    assert.equal(await scan.count(), 0);
    await uploadFromPicker(page, "Chọn ảnh", { name: "corrupt.jpg", mimeType: "image/jpeg", buffer: Buffer.from("corrupt") });
    await errorAlert.waitFor();
    assert.match(await errorAlert.innerText(), /Không thể đọc ảnh/);
    assert.equal(received.length, 5);

    // A valid HEIC can be scanned whether the browser decodes it or the server does.
    api.scanReply = { status: 200, body: recognized };
    await uploadFromPicker(page, "Chọn ảnh khác", { name: "valid.heic", mimeType: "image/heic", buffer: HEIC });
    await scan.click();
    await page.getByRole("heading", { name: "Phở gà" }).waitFor();
    if (received[5].type === "image/jpeg") {
      const heicJpeg = await inspectJpeg(page, received[5]);
      assert.deepEqual([heicJpeg.width, heicJpeg.height], [32, 48]);
    } else {
      assert.equal(received[5].type, "image/heic");
      assert.deepEqual(Buffer.from(await received[5].arrayBuffer()), HEIC);
    }

    // A browser-undecodable HEIC is forwarded intact for server validation.
    const heic = Buffer.from("undecodable HEIC test fixture");
    api.scanReply = { status: 400, body: { error: { code: "invalid_image", message: "Ảnh không hợp lệ." } } };
    await uploadFromPicker(page, "Chọn ảnh khác", { name: "original.HEIC", mimeType: "application/octet-stream", buffer: heic });
    await page.getByText("Ảnh HEIC/HEIF sẽ được máy chủ xử lý.").waitFor();
    await page.getByText("Không thể xem trước ảnh trên trình duyệt này.").waitFor();
    await scan.click();
    await errorAlert.waitFor();
    assert.match(await errorAlert.innerText(), /Ảnh không hợp lệ/);
    assert.equal(received[6].name, "original.HEIC");
    assert.equal(received[6].type, "image/heic");
    assert.deepEqual(Buffer.from(await received[6].arrayBuffer()), heic);
    assert.deepEqual(api.overrides, Array(7).fill(null));

    await page.setViewportSize({ width: 320, height: 740 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await verifyMealReview(page, api, received, { name: "meal.png", mimeType: "image/png", buffer: png });
  } finally {
    releaseFirst();
    await browser?.close();
    await close(frontend);
    await app?.close();
    await close(backend);
  }
}

let exitCode = 0;
try {
  await verifyScan();
  console.log("Camera capture and scan test passed (fake API, no model calls).");
} catch (error) {
  console.error(error);
  exitCode = 1;
}

// Next.js development server can retain file watchers after app.close().
process.exit(exitCode);
