"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import type { components } from "@/types/api.generated";

type DailyMealLogResponse = components["schemas"]["DailyMealLogResponse"];
type DailySummary = components["schemas"]["DailySummaryResponse"];
type MealHistoryEntry = components["schemas"]["MealHistoryEntry"];
type ApiErrorResponse = components["schemas"]["ApiErrorResponse"];

const DEFAULT_GOAL = 2000;
const GOAL_KEY = "nutrisync.dailyCalorieGoal";
const DEFAULT_TIMEZONE = "Asia/Ho_Chi_Minh";
const PORTION_LABELS = { small: "Nhỏ", standard: "Vừa", large: "Lớn" };
const formatNumber = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });

type Calendar = { today: string; selectedDate: string; timezone: string };

function dateKey(date: Date): string {
  const year = String(date.getFullYear()).padStart(4, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function shiftDay(day: string, amount: number): string {
  // Move across calendar dates instead of assuming a day is always 24 hours.
  const local = new Date(`${day}T12:00:00`);
  local.setDate(local.getDate() + amount);
  return dateKey(local);
}

function validGoal(value: number): boolean {
  return Number.isSafeInteger(value) && value > 0;
}

function CalorieSummary({ summary, goal, onGoalChange }: {
  summary: DailySummary;
  goal: number;
  onGoalChange: (goal: number) => void;
}) {
  const [goalInput, setGoalInput] = useState(String(goal));

  function saveGoal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = Number(goalInput);
    if (!validGoal(next)) return;
    onGoalChange(next);
  }

  const remaining = goal - summary.calories;
  const percent = Math.round(summary.calories / goal * 100);
  return (
    <section className="surface dashboard-card" aria-labelledby="daily-calories-heading">
      <h2 id="daily-calories-heading" className="section-title">Calo trong ngày</h2>
      <p className="daily-calorie-value">
        {formatNumber.format(summary.calories)} <span>kcal</span>
      </p>
      <p className="text-muted text-sm">{summary.meal_count} bữa ăn đã lưu</p>
      <div className="calorie-progress-label">
        <span>{percent}% mục tiêu</span>
        <span>{formatNumber.format(goal)} kcal</span>
      </div>
      <progress className="calorie-progress" aria-label="Tiến độ mục tiêu calo"
        max={goal} value={Math.min(summary.calories, goal)} />
      <p className="text-muted text-sm mt-2">
        {remaining < 0
          ? `Vượt mục tiêu ${formatNumber.format(-remaining)} kcal`
          : `Còn ${formatNumber.format(remaining)} kcal đến mục tiêu`}
      </p>

      <form className="goal-form" onSubmit={saveGoal}>
        <label htmlFor="daily-goal" className="font-semibold text-sm">Mục tiêu ngày (kcal)</label>
        <div className="goal-input-row">
          <input id="daily-goal" className="review-input" type="number" inputMode="numeric"
            min={1} step={1} required value={goalInput} onChange={(event) => setGoalInput(event.target.value)} />
          <button className="secondary-action" type="submit" disabled={!validGoal(Number(goalInput)) || Number(goalInput) === goal}>
            Lưu mục tiêu
          </button>
        </div>
      </form>
    </section>
  );
}

function MacroSummary({ summary }: { summary: DailySummary }) {
  const { protein_g, carbs_g, fat_g } = summary.macronutrients;
  const macros = [
    { label: "Đạm", grams: protein_g, color: "macro-protein" },
    { label: "Tinh bột", grams: carbs_g, color: "macro-carbs" },
    { label: "Chất béo", grams: fat_g, color: "macro-fat" },
  ];
  const total = protein_g + carbs_g + fat_g;
  const allUnknown = summary.meal_count > 0 && summary.meals_without_macros === summary.meal_count && total === 0;

  return (
    <section className="surface dashboard-card" aria-labelledby="daily-macros-heading">
      <h2 id="daily-macros-heading" className="section-title">Tổng macro</h2>
      <p className="text-muted text-sm mt-1">Tỷ lệ theo gram</p>
      <div className="macro-chart" aria-hidden="true">
        {total > 0 && macros.map((macro) => (
          <span key={macro.label} className={macro.color} style={{ width: `${macro.grams / total * 100}%` }} />
        ))}
      </div>
      <dl className="macro-legend">
        {macros.map((macro) => (
          <div key={macro.label}>
            <dt><span className={`macro-dot ${macro.color}`} aria-hidden="true" />{macro.label}</dt>
            <dd>{allUnknown ? "—" : `${formatNumber.format(macro.grams)} g`}</dd>
          </div>
        ))}
      </dl>
      {summary.meals_without_macros > 0 && (
        <p className="review-notice">
          {summary.meals_without_macros} bữa ăn chưa có đầy đủ macro. Tổng chỉ gồm dữ liệu đã biết.
        </p>
      )}
    </section>
  );
}

function MealEntry({ meal, timezone }: { meal: MealHistoryEntry; timezone: string }) {
  const localTime = new Intl.DateTimeFormat("vi-VN", {
    hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: timezone,
  }).format(new Date(meal.logged_at));
  const macros = meal.confirmed_macronutrients;

  return (
    <li className="surface meal-entry">
      <div className="meal-entry-heading">
        <div className="min-w-0">
          <time className="text-muted text-sm" dateTime={meal.logged_at}>{localTime}</time>
          <h3 className="meal-name">{meal.dish_name}</h3>
          {meal.portion && <p className="text-muted text-sm">Khẩu phần {PORTION_LABELS[meal.portion].toLowerCase()}</p>}
        </div>
        <div className="meal-calories">
          <p>{formatNumber.format(meal.confirmed_calories)} <span>kcal</span></p>
          {meal.calories_overridden && <span className="text-muted text-xs">Calo tự nhập</span>}
        </div>
      </div>
      {meal.topping_names.length > 0 && <p className="meal-extra text-muted text-sm">Thêm {meal.topping_names.join(", ")}</p>}
      {macros ? (
        <dl className="meal-macros">
          <div><dt>Đạm</dt><dd>{formatNumber.format(macros.protein_g)} g</dd></div>
          <div><dt>Tinh bột</dt><dd>{formatNumber.format(macros.carbs_g)} g</dd></div>
          <div><dt>Chất béo</dt><dd>{formatNumber.format(macros.fat_g)} g</dd></div>
        </dl>
      ) : (
        <p className="text-muted text-sm mt-2">Chưa có dữ liệu macro</p>
      )}
      {meal.user_note && <p className="meal-extra text-muted text-sm mt-2">Ghi chú: {meal.user_note}</p>}
    </li>
  );
}

export default function DailyLogDashboard() {
  const [calendar, setCalendar] = useState<Calendar | null>(null);
  const [refreshCount, setRefreshCount] = useState(0);
  const [journal, setJournal] = useState<DailyMealLogResponse | null>(null);
  const [goal, setGoal] = useState(DEFAULT_GOAL);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const selectedDate = calendar?.selectedDate;
  const timezone = calendar?.timezone;

  useEffect(() => {
    function updateCalendar() {
      const today = dateKey(new Date());
      const zone = Intl.DateTimeFormat().resolvedOptions().timeZone || DEFAULT_TIMEZONE;
      setCalendar((current) => ({
        today,
        timezone: zone,
        selectedDate: !current || current.selectedDate === current.today ? today : current.selectedDate,
      }));
    }

    function refreshOnReturn() {
      if (document.visibilityState !== "visible") return;
      updateCalendar();
      setRefreshCount((count) => count + 1);
    }

    updateCalendar();
    try {
      const stored = Number(localStorage.getItem(GOAL_KEY));
      if (validGoal(stored)) setGoal(stored);
    } catch {
      // Storage may be blocked in a private browser; the goal still works in memory.
    }
    window.addEventListener("focus", refreshOnReturn);
    document.addEventListener("visibilitychange", refreshOnReturn);
    return () => {
      window.removeEventListener("focus", refreshOnReturn);
      document.removeEventListener("visibilitychange", refreshOnReturn);
    };
  }, []);

  useEffect(() => {
    if (!selectedDate || !timezone) return;
    const controller = new AbortController();
    const query = new URLSearchParams({ date: selectedDate, timezone });
    setLoading(true);
    setError(null);

    async function load() {
      try {
        const response = await fetch(`/api/v1/meals?${query}`, { cache: "no-store", signal: controller.signal });
        const payload = await response.json().catch(() => null);
        if (controller.signal.aborted) return;
        if (!response.ok) {
          const apiError = payload as ApiErrorResponse | null;
          throw new Error(typeof apiError?.error?.message === "string" ? apiError.error.message : "Không thể tải nhật ký.");
        }
        const daily = payload as DailyMealLogResponse | null;
        if (!daily || !Array.isArray(daily.meals) || daily.summary?.date !== selectedDate || daily.summary?.timezone !== timezone) {
          throw new Error("Dữ liệu nhật ký không hợp lệ.");
        }
        setJournal(daily);
      } catch (failure) {
        if (!controller.signal.aborted) {
          setError(failure instanceof Error && !(failure instanceof TypeError)
            ? failure.message : "Không thể tải nhật ký. Vui lòng kiểm tra kết nối và thử lại.");
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void load();
    return () => controller.abort();
  }, [selectedDate, timezone, refreshCount]);

  function chooseDate(day: string) {
    if (!calendar || !day || day > calendar.today || day === calendar.selectedDate) return;
    setLoading(true);
    setError(null);
    setCalendar({ ...calendar, selectedDate: day });
  }

  function changeGoal(next: number) {
    setGoal(next);
    try {
      localStorage.setItem(GOAL_KEY, String(next));
    } catch {
      // Keep the goal in memory if browser storage is blocked.
    }
  }

  const daily = journal && journal.summary.date === selectedDate && journal.summary.timezone === timezone ? journal : null;
  const isToday = selectedDate === calendar?.today;

  return (
    <div className="space-y-5 sm:space-y-6">
      <section className="surface dashboard-card daily-date" aria-label="Chọn ngày xem nhật ký">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="journal-date" className="font-semibold">{isToday ? "Hôm nay" : "Ngày xem nhật ký"}</label>
          <button type="button" className="review-text-action" disabled={loading || !calendar}
            onClick={() => setRefreshCount((count) => count + 1)}>Làm mới</button>
        </div>
        <div className="date-controls">
          <button type="button" className="date-arrow" aria-label="Ngày trước" disabled={!calendar}
            onClick={() => calendar && chooseDate(shiftDay(calendar.selectedDate, -1))}>‹</button>
          <input id="journal-date" type="date" className="review-input date-input" aria-label="Ngày xem nhật ký"
            value={selectedDate ?? ""} max={calendar?.today} disabled={!calendar}
            onChange={(event) => chooseDate(event.target.value)} />
          <button type="button" className="date-arrow" aria-label="Ngày sau" disabled={!calendar || isToday}
            onClick={() => calendar && chooseDate(shiftDay(calendar.selectedDate, 1))}>›</button>
        </div>
      </section>

      {loading && (
        <p className="capture-status text-muted" role="status">
          <span className="scan-spinner" aria-hidden="true" />Đang tải nhật ký…
        </p>
      )}
      {error && (
        <div className="surface dashboard-card">
          <p className="scan-error mt-0" role="alert">{error}</p>
          <button type="button" className="secondary-action mt-3 w-full sm:w-auto"
            onClick={() => setRefreshCount((count) => count + 1)}>Thử lại</button>
        </div>
      )}

      {daily && (
        <>
          <div className="daily-summary-grid">
            <CalorieSummary summary={daily.summary} goal={goal} onGoalChange={changeGoal} />
            <MacroSummary summary={daily.summary} />
          </div>

          <section aria-labelledby="daily-meals-heading" className="space-y-3">
            <h2 id="daily-meals-heading" className="section-title">{isToday ? "Bữa ăn hôm nay" : "Bữa ăn trong ngày"}</h2>
            {daily.meals.length > 0 ? (
              <ol className="grid gap-3">
                {[...daily.meals].reverse().map((meal) => <MealEntry key={meal.meal_id} meal={meal} timezone={daily.summary.timezone} />)}
              </ol>
            ) : (
              <div className="surface dashboard-card grid justify-items-center gap-3 text-center">
                <span className="journal-mark" aria-hidden="true"><span className="nav-icon nav-icon-journal" /></span>
                <h3 className="font-semibold">Chưa có bữa ăn trong ngày này</h3>
                <Link href="/" className="primary-action w-full sm:w-auto">Quét món ăn</Link>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
