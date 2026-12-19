import assert from "node:assert/strict";
import { once } from "node:events";
import { createServer } from "node:http";
import { fileURLToPath } from "node:url";
import { chromium, devices, webkit } from "playwright";

const timezone = "Asia/Ho_Chi_Minh";
const today = new Intl.DateTimeFormat("en-CA", {
  year: "numeric", month: "2-digit", day: "2-digit", timeZone: timezone,
}).format(new Date());

function previousDay(day) {
  const value = new Date(`${day}T12:00:00Z`);
  value.setUTCDate(value.getUTCDate() - 1);
  return value.toISOString().slice(0, 10);
}

function timestamp(day, localTime) {
  return new Date(`${day}T${localTime}:00+07:00`).toISOString();
}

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

const knownMeal = {
  meal_id: "meal-known", logged_at: timestamp(today, "08:15"),
  dish_id: "pho_bo_tai", dish_name: "Phở bò tái", portion: "standard", confirmed_calories: 510,
  confirmed_macronutrients: { protein_g: 32, carbs_g: 65, fat_g: 12, fiber_g: 1 },
  applied_toppings: ["them_banh_pho"], topping_names: ["Bánh phở thêm"],
  calories_overridden: false, user_note: "Bữa sáng", status: "confirmed",
};
const manualMeal = {
  meal_id: "meal-manual", logged_at: timestamp(today, "10:30"), dish_id: null,
  dish_name: "Bánh tự nhập", portion: null, confirmed_calories: 300, confirmed_macronutrients: null,
  applied_toppings: [], topping_names: [], calories_overridden: true, user_note: null, status: "confirmed",
};
const previous = previousDay(today);
const earlier = previousDay(previous);
const catalogueDish = {
  dish_id: "com_tam_suon", dish_name: "Cơm tấm sườn nướng", dish_type: "dry_dish",
  base_calories: 620, base_macronutrients: { protein_g: 28, carbs_g: 84, fat_g: 18, fiber_g: 2.5 },
  portion_coefficients: { small: 0.8, standard: 1, large: 1.3 }, tolerance_percentage: 12, toppings: [],
};
const recognized = {
  scan_id: "journal-scan", status: "recognized", source: "jev",
  dish_id: catalogueDish.dish_id, dish_name: catalogueDish.dish_name, review_options: [catalogueDish],
  nutrition_estimation: {
    calories: { min_kcal: 546, nominal_kcal: 620, max_kcal: 694, tolerance_percentage: 12 },
    macronutrients: catalogueDish.base_macronutrients, weight_gram: 450,
    portion_applied: "standard", portion_multiplier: 1, applied_toppings: [],
  },
};

function summaryFor(date, meals, zone) {
  const macro = (key) => meals.reduce((sum, meal) => sum + (meal.confirmed_macronutrients?.[key] ?? 0), 0);
  return {
    date, timezone: zone, meal_count: meals.length,
    calories: meals.reduce((sum, meal) => sum + meal.confirmed_calories, 0),
    macronutrients: { protein_g: macro("protein_g"), carbs_g: macro("carbs_g"), fat_g: macro("fat_g"), fiber_g: macro("fiber_g") },
    meals_without_macros: meals.filter((meal) => !meal.confirmed_macronutrients).length,
  };
}

async function verifyDailyLog() {
  const saved = new Map([
    [today, [knownMeal, manualMeal]],
    [previous, [{ ...manualMeal, meal_id: "meal-previous", dish_name: "Xôi tự nhập", logged_at: timestamp(previous, "07:00") }]],
  ]);
  const requests = [];
  let failedDate = null;
  let slowDate = null;
  let releaseSlow;
  let slowResponse = null;
  let scanCount = 0;
  let confirmCount = 0;

  const backend = createServer(async (request, response) => {
    const url = new URL(request.url, "http://localhost");
    let status = 200;
    let body;
    if (request.method === "GET" && url.pathname === "/api/v1/meals") {
      const day = url.searchParams.get("date");
      const zone = url.searchParams.get("timezone");
      assert.ok([timezone, "Asia/Saigon"].includes(zone)); // Browser engines can return either IANA alias.
      requests.push(day);
      if (day === slowDate) await slowResponse;
      if (day === failedDate) {
        status = 503;
        body = { error: { code: "journal_unavailable", message: "Không thể tải nhật ký." } };
      } else {
        const meals = saved.get(day) ?? [];
        body = { meals, summary: summaryFor(day, meals, zone) };
      }
    } else if (request.method === "POST" && url.pathname === "/api/v1/meals/scan") {
      for await (const _chunk of request) { /* Read the multipart request. */ }
      scanCount++;
      body = recognized;
    } else {
      assert.equal(request.method, "POST");
      assert.equal(url.pathname, "/api/v1/meals/confirm");
      const chunks = [];
      for await (const chunk of request) chunks.push(chunk);
      const selection = JSON.parse(Buffer.concat(chunks).toString());
      assert.equal(selection.scan_id, recognized.scan_id);
      assert.equal(selection.dish_id, recognized.dish_id);
      confirmCount++;
      status = 201;
      body = {
        meal_id: "meal-new", logged_at: timestamp(today, "12:00"), dish_id: catalogueDish.dish_id,
        dish_name: catalogueDish.dish_name, portion: "standard", confirmed_calories: 620,
        confirmed_macronutrients: catalogueDish.base_macronutrients, applied_toppings: [],
        status: "confirmed",
      };
      saved.get(today).push({ ...body, topping_names: [], calories_overridden: false, user_note: null });
    }
    response.writeHead(status, { "content-type": "application/json" });
    response.end(JSON.stringify(body));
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
    app = next({ dev: true, webpack: true, hostname: "127.0.0.1", port: frontendPort, httpServer: frontend });
    await app.prepare();
    frontend.on("request", app.getRequestHandler());

    const useWebKit = process.argv.includes("--webkit");
    browser = await (useWebKit ? webkit : chromium).launch();
    const context = await browser.newContext({ ...devices[useWebKit ? "iPhone 13" : "Pixel 7"], timezoneId: timezone });
    const page = await context.newPage();
    await page.goto(`http://127.0.0.1:${frontendPort}/nhat-ky`);

    const dateField = page.locator('input[type="date"]');
    const progress = page.getByRole("progressbar", { name: "Tiến độ mục tiêu calo" });
    const calorieCard = page.getByRole("region", { name: "Calo trong ngày" });
    const macroCard = page.getByRole("region", { name: "Tổng macro" });
    await page.getByRole("heading", { name: "Phở bò tái" }).waitFor();
    assert.equal(await dateField.inputValue(), today);
    await page.getByRole("heading", { name: "Bánh tự nhập" }).waitFor();
    await page.getByText("08:15", { exact: true }).waitFor();
    await page.getByText("Thêm Bánh phở thêm", { exact: true }).waitFor();
    await page.getByText("Ghi chú: Bữa sáng", { exact: true }).waitFor();
    await calorieCard.getByText("810 kcal", { exact: true }).waitFor();
    await macroCard.getByText("32 g", { exact: true }).waitFor();
    await macroCard.getByText(/1 bữa ăn chưa có đầy đủ macro/).waitFor();
    await page.getByText("Chưa có dữ liệu macro", { exact: true }).waitFor();
    assert.deepEqual(await progress.evaluate((bar) => ({ value: bar.value, max: bar.max })), { value: 810, max: 2000 });
    assert.equal(await page.getByRole("button", { name: "Ngày sau" }).isDisabled(), true);

    const goal = page.getByRole("spinbutton", { name: "Mục tiêu ngày (kcal)" });
    await goal.fill("1000");
    await page.getByRole("button", { name: "Lưu mục tiêu" }).click();
    assert.equal(await progress.evaluate((bar) => bar.max), 1000);
    await page.reload();
    await calorieCard.getByText("810 kcal", { exact: true }).waitFor();
    assert.equal(await goal.inputValue(), "1000");
    assert.equal(await progress.evaluate((bar) => bar.max), 1000);

    // Earlier dates include unsupported meals and an empty day.
    await page.getByRole("button", { name: "Ngày trước" }).click();
    await page.getByRole("heading", { name: "Xôi tự nhập" }).waitFor();
    assert.equal(await dateField.inputValue(), previous);
    assert.equal(await macroCard.getByText("—", { exact: true }).count(), 3);
    await dateField.fill(earlier);
    await page.getByText("Chưa có bữa ăn trong ngày này").waitFor();
    await calorieCard.getByText("0 kcal", { exact: true }).waitFor();

    // Retry after a server error, and ensure an old response cannot overwrite a new date.
    failedDate = previous;
    await dateField.fill(previous);
    await page.getByText("Không thể tải nhật ký.", { exact: true }).waitFor();
    failedDate = null;
    await page.getByRole("button", { name: "Thử lại" }).click();
    await page.getByRole("heading", { name: "Xôi tự nhập" }).waitFor();
    await page.getByRole("button", { name: "Ngày sau" }).click();
    await page.getByRole("heading", { name: "Phở bò tái" }).waitFor();
    slowDate = previous;
    slowResponse = new Promise((resolve) => { releaseSlow = resolve; });
    await page.getByRole("button", { name: "Ngày trước" }).click();
    await page.getByText("Đang tải nhật ký…").waitFor();
    await page.getByRole("button", { name: "Ngày sau" }).click();
    await page.getByRole("heading", { name: "Phở bò tái" }).waitFor();
    slowDate = null;
    releaseSlow();
    await page.setViewportSize({ width: 320, height: 740 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.equal(await dateField.inputValue(), today);

    // Save a new meal through the normal scan screen and open the journal from the receipt.
    await page.getByRole("navigation", { name: "Điều hướng chính" }).getByRole("link", { name: "Quét món ăn" }).click();
    await page.getByRole("heading", { name: "Bữa ăn của bạn" }).waitFor();
    const chooser = page.waitForEvent("filechooser");
    await page.getByRole("button", { name: "Chọn ảnh", exact: true }).click();
    await (await chooser).setFiles(fileURLToPath(new URL("../public/meal-example.jpg", import.meta.url)));
    await page.getByRole("button", { name: "Quét món ăn", exact: true }).click();
    await page.getByRole("heading", { name: "Cơm tấm sườn nướng" }).waitFor();
    await page.getByRole("button", { name: "Xác nhận & Lưu" }).click();
    await page.getByText("Đã lưu bữa ăn", { exact: true }).waitFor();
    const priorRequests = requests.length;
    await page.getByRole("link", { name: "Xem nhật ký bữa ăn" }).click();
    await page.getByRole("heading", { name: "Nhật ký bữa ăn" }).waitFor();
    await page.getByRole("region", { name: "Bữa ăn hôm nay" })
      .getByRole("heading", { name: "Cơm tấm sườn nướng" }).waitFor();
    assert.ok(requests.length > priorRequests);
    await calorieCard.getByText("3 bữa ăn đã lưu").waitFor();
    assert.deepEqual(await progress.evaluate((bar) => ({ value: bar.value, max: bar.max })), { value: 1000, max: 1000 });
    await calorieCard.getByText("Vượt mục tiêu 430 kcal").waitFor();
    await macroCard.getByText("60 g", { exact: true }).waitFor();
    assert.equal(scanCount, 1);
    assert.equal(confirmCount, 1);
  } finally {
    releaseSlow?.();
    await browser?.close();
    await close(frontend);
    await app?.close();
    await close(backend);
  }
}

let exitCode = 0;
try {
  await verifyDailyLog();
  console.log("Daily journal browser test passed (fake API, no recognition calls).");
} catch (error) {
  console.error(error);
  exitCode = 1;
}

// Next.js development server can retain file watchers after app.close().
process.exit(exitCode);
