/* HabitFlow front-end: vanilla JS, no build step, no external dependencies. */
(() => {
  "use strict";

  const EMOJIS = ["📚", "💧", "🏃", "🧘", "🥗", "😴", "💪", "✍️", "🎨", "🧹", "💊", "☀️"];
  const COLORS = ["#6366f1", "#0ea5e9", "#10b981", "#f59e0b", "#f43f5e", "#ec4899", "#8b5cf6", "#64748b"];
  const WEEKDAYS = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"];
  const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

  const state = {
    today: null,
    habits: [],
    overview: null,
    showArchived: false,
    selectedEmoji: EMOJIS[0],
    selectedColor: COLORS[0],
  };

  const $ = (id) => document.getElementById(id);

  /* ------------------------------------------------------------------ utils */
  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ESCAPES[character]);
  }

  function parseIsoDate(iso) {
    const [year, month, day] = iso.split("-").map(Number);
    return new Date(Date.UTC(year, month - 1, day));
  }

  function weekdayShort(iso) {
    return WEEKDAYS[parseIsoDate(iso).getUTCDay()];
  }

  function longDate(iso) {
    return new Intl.DateTimeFormat("en-US", {
      weekday: "long",
      month: "long",
      day: "numeric",
      timeZone: "UTC",
    }).format(parseIsoDate(iso));
  }

  function shortDate(iso) {
    return new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
      timeZone: "UTC",
    }).format(parseIsoDate(iso));
  }

  function percent(rate) {
    return Math.round((Number(rate) || 0) * 100);
  }

  async function request(path, options = {}) {
    const init = { ...options };
    if (options.body !== undefined) {
      init.headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    }
    let response;
    try {
      response = await fetch(path, init);
    } catch (_networkError) {
      throw new Error("Cannot reach the HabitFlow server. Is it still running?");
    }
    if (response.status === 204) return null;
    let payload = null;
    try {
      payload = await response.json();
    } catch (_parseError) {
      payload = null;
    }
    if (!response.ok) {
      let detail = "Something went wrong. Please try again.";
      if (payload && payload.detail) {
        if (typeof payload.detail === "string") {
          detail = payload.detail;
        } else if (Array.isArray(payload.detail)) {
          detail = payload.detail.map((item) => item.msg || "Invalid value").join(" ");
        }
      }
      throw new Error(detail);
    }
    return payload;
  }

  function showToast(message, tone = "info") {
    const region = $("toast-region");
    const toast = document.createElement("div");
    toast.className = `toast${tone === "error" ? " toast--error" : ""}`;
    toast.setAttribute("role", "status");
    toast.textContent = message;
    region.appendChild(toast);
    window.setTimeout(() => {
      toast.classList.add("toast--out");
      window.setTimeout(() => toast.remove(), 260);
    }, 2800);
  }

  /* ---------------------------------------------------------------- dialogs */
  function updatePreviewName() {
    const raw = $("habit-name").value.trim();
    $("preview-name").textContent = raw || "Your new habit";
  }

  function selectEmoji(emoji) {
    state.selectedEmoji = emoji;
    document.querySelectorAll(".emoji-option").forEach((button) => {
      const active = button.dataset.value === emoji;
      button.classList.toggle("is-selected", active);
      button.setAttribute("aria-pressed", String(active));
    });
    $("preview-emoji").textContent = emoji;
  }

  function selectColor(color) {
    state.selectedColor = color;
    document.querySelectorAll(".color-option").forEach((button) => {
      const active = button.dataset.value === color;
      button.classList.toggle("is-selected", active);
      button.setAttribute("aria-pressed", String(active));
    });
    $("habit-preview").style.setProperty("--preview-color", color);
  }

  function buildPickers() {
    const emojiBox = $("emoji-options");
    EMOJIS.forEach((emoji) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "emoji-option";
      button.dataset.value = emoji;
      button.textContent = emoji;
      button.setAttribute("aria-label", `Choose ${emoji}`);
      button.addEventListener("click", () => selectEmoji(emoji));
      emojiBox.appendChild(button);
    });

    const colorBox = $("color-options");
    COLORS.forEach((color) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "color-option";
      button.dataset.value = color;
      button.style.backgroundColor = color;
      button.setAttribute("aria-label", `Choose accent colour ${color}`);
      button.addEventListener("click", () => selectColor(color));
      colorBox.appendChild(button);
    });

    selectEmoji(EMOJIS[0]);
    selectColor(COLORS[0]);
  }

  function openDialog() {
    const dialog = $("habit-dialog");
    $("habit-form").reset();
    $("habit-form-error").hidden = true;
    selectEmoji(EMOJIS[0]);
    selectColor(COLORS[0]);
    updatePreviewName();
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
    window.setTimeout(() => $("habit-name").focus(), 30);
  }

  function closeDialog() {
    const dialog = $("habit-dialog");
    if (typeof dialog.close === "function") {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
    }
  }

  async function createHabit(event) {
    event.preventDefault();
    const input = $("habit-name");
    const errorBox = $("habit-form-error");
    const name = input.value.trim();
    if (!name) {
      errorBox.textContent = "Give your habit a short name first.";
      errorBox.hidden = false;
      input.focus();
      return;
    }
    const submit = $("dialog-submit");
    submit.disabled = true;
    errorBox.hidden = true;
    try {
      await request("/api/habits", {
        method: "POST",
        body: JSON.stringify({ name, emoji: state.selectedEmoji, color: state.selectedColor }),
      });
      closeDialog();
      showToast(`“${name}” added — let’s build that streak!`);
      await refresh();
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.hidden = false;
    } finally {
      submit.disabled = false;
    }
  }

  /* -------------------------------------------------------------- rendering */
  function renderHeader() {
    $("today-label").textContent = `${longDate(state.today)} · Today`;
  }

  function renderStats() {
    const overview = state.overview;
    $("stat-active").textContent = String(overview.active_habits);
    if (overview.total_habits === 0) {
      $("stat-active-hint").textContent = "Create your first habit";
    } else if (overview.archived_habits > 0) {
      $("stat-active-hint").textContent = `${overview.archived_habits} archived`;
    } else {
      $("stat-active-hint").textContent = "Every habit in focus";
    }

    $("stat-today").textContent = `${overview.checked_in_today}/${overview.active_habits}`;
    if (overview.active_habits === 0) {
      $("stat-today-hint").textContent = "Nothing to check in yet";
    } else if (overview.checked_in_today >= overview.active_habits) {
      $("stat-today-hint").textContent = "Perfect day — enjoy it!";
    } else if (overview.checked_in_today === 0) {
      $("stat-today-hint").textContent = "Tap a circle to check in";
    } else {
      $("stat-today-hint").textContent = "Keep the momentum going";
    }

    $("stat-streak").textContent = String(overview.best_current_streak);

    const averageRate = overview.daily.length
      ? overview.daily.reduce((sum, day) => sum + Number(day.rate), 0) / overview.daily.length
      : 0;
    $("stat-total").textContent = String(overview.checkins_in_range);
    $("stat-total-hint").textContent =
      overview.active_habits === 0 ? "No check-ins yet" : `${percent(averageRate)}% average completion`;

    $("chart-summary").textContent = `${overview.checkins_in_range} check-in${overview.checkins_in_range === 1 ? "" : "s"}`;
    if (overview.daily.length) {
      $("chart-start").textContent = shortDate(overview.daily[0].date);
    }
  }

  function renderChart() {
    const chart = $("activity-chart");
    const overview = state.overview;
    chart.innerHTML = "";
    const maxCount = Math.max(1, ...overview.daily.map((day) => day.count));
    overview.daily.forEach((day, index) => {
      const isToday = index === overview.daily.length - 1;
      const bar = document.createElement("div");
      bar.className = `chart__bar${isToday ? " chart__bar--today" : ""}${day.count === 0 ? " chart__bar--empty" : ""}`;
      const fill = document.createElement("span");
      fill.style.height = day.count === 0 ? "4%" : `${Math.max(10, Math.round((day.count / maxCount) * 100))}%`;
      bar.appendChild(fill);
      const description = `${longDate(day.date)}: ${day.count} of ${overview.active_habits} habit${
        overview.active_habits === 1 ? "" : "s"
      } completed`;
      bar.title = description;
      bar.setAttribute("aria-label", description);
      chart.appendChild(bar);
    });
    chart.setAttribute("aria-label", `Daily check-ins over the last ${overview.days} days.`);
  }

  function renderHabitCard(habit) {
    const stats = habit.stats;
    const ratePct = percent(stats.completion_rate_30d);

    const days = habit.recent
      .map((day) => {
        const isFuture = day.date > state.today;
        const beforeStart = day.date < habit.created_on;
        const disabled = habit.archived || isFuture || beforeStart;
        const classes = ["day"];
        if (day.checked) classes.push("day--checked");
        if (day.date === state.today) classes.push("day--today");
        const title = `${longDate(day.date)} — ${day.checked ? "completed" : "not completed"}`;
        const mark = day.checked ? "✓" : String(Number(day.date.slice(8)));
        return `
          <button type="button" class="${classes.join(" ")}" data-action="toggle" data-date="${day.date}"
                  ${disabled ? "disabled" : ""} aria-pressed="${day.checked}" aria-label="${title}" title="${title}">
            <span class="day__label">${weekdayShort(day.date)}</span>
            <span class="day__mark">${mark}</span>
          </button>`;
      })
      .join("");

    let streakCopy;
    if (habit.archived) {
      streakCopy = "Archived — history kept, check-ins paused.";
    } else if (stats.checked_today) {
      streakCopy = `🔥 ${stats.current_streak}-day streak — checked in today`;
    } else if (stats.current_streak > 0) {
      streakCopy = `🔥 ${stats.current_streak}-day streak — check in today to keep it alive`;
    } else {
      streakCopy = "No active streak yet — today is a great start.";
    }
    const hot = !habit.archived && stats.checked_today;
    const totalLabel = `${stats.total_checkins} check-in${stats.total_checkins === 1 ? "" : "s"}`;

    return `
      <article class="habit-card${habit.archived ? " habit-card--archived" : ""}" data-id="${habit.id}"
               style="--habit-color:${escapeHtml(habit.color)}">
        <div class="habit-card__head">
          <div class="habit-card__icon" aria-hidden="true">${escapeHtml(habit.emoji)}</div>
          <div class="habit-card__titles">
            <h3 class="habit-card__name">${escapeHtml(habit.name)}</h3>
            <p class="habit-card__meta">Best ${stats.longest_streak} · ${totalLabel}</p>
          </div>
          <div class="habit-card__tools">
            <button type="button" class="chip-button" data-action="toggle-archive"
                    title="${habit.archived ? "Restore habit" : "Archive habit"}">${habit.archived ? "Restore" : "Archive"}</button>
            <button type="button" class="icon-button icon-button--danger" data-action="delete"
                    aria-label="Delete ${escapeHtml(habit.name)}" title="Delete habit">🗑</button>
          </div>
        </div>
        <div class="habit-card__streak${hot ? " is-hot" : ""}">${streakCopy}</div>
        <div class="week" role="group" aria-label="Last seven days for ${escapeHtml(habit.name)}">${days}</div>
        <div class="habit-card__foot">
          <span>30-day rate</span>
          <div class="rate">
            <div class="rate__track"><span class="rate__fill" style="width:${ratePct}%"></span></div>
            <strong>${ratePct}%</strong>
          </div>
        </div>
      </article>`;
  }

  function renderHabits() {
    const grid = $("habit-grid");
    const empty = $("empty-state");
    const habits = state.habits;
    $("habits-title").textContent = state.showArchived ? "All habits" : "Your habits";

    if (!habits.length) {
      grid.innerHTML = "";
      empty.hidden = false;
      const overview = state.overview;
      if (overview && overview.total_habits === 0) {
        $("empty-title").textContent = "Nothing here yet";
        $("empty-text").textContent = "Create your first habit and start a streak today.";
      } else if (overview && overview.archived_habits > 0) {
        $("empty-title").textContent = "All habits are archived";
        $("empty-text").textContent = "Tick “Show archived” to restore one, or start a brand new habit.";
      } else {
        $("empty-title").textContent = "No habits to show";
        $("empty-text").textContent = "Create a new habit to get started.";
      }
      return;
    }
    empty.hidden = true;
    grid.innerHTML = habits.map(renderHabitCard).join("");
  }

  function render() {
    if (!state.overview) return;
    renderHeader();
    renderStats();
    renderChart();
    renderHabits();
  }

  /* ----------------------------------------------------------------- actions */
  async function refresh() {
    try {
      const [overview, habits] = await Promise.all([
        request("/api/stats/overview?days=30"),
        request(`/api/habits?include_archived=${state.showArchived ? "true" : "false"}`),
      ]);
      state.overview = overview;
      state.habits = habits;
      state.today = overview.today;
      render();
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  async function toggleCheckin(habit, date, button) {
    const dayStatus = habit.recent.find((day) => day.date === date);
    const isChecked = Boolean(dayStatus && dayStatus.checked);
    button.disabled = true;
    try {
      if (isChecked) {
        await request(`/api/habits/${habit.id}/checkins/${date}`, { method: "DELETE" });
        showToast(`Check-in removed for ${shortDate(date)}.`);
      } else {
        const result = await request(`/api/habits/${habit.id}/checkins/${date}`, { method: "PUT" });
        showToast(result && result.created === false ? "Already checked in for that day." : "Nice — check-in saved! ✨");
      }
      await refresh();
    } catch (error) {
      showToast(error.message, "error");
      button.disabled = false;
    }
  }

  async function toggleArchive(habit, button) {
    button.disabled = true;
    const nextArchived = !habit.archived;
    try {
      await request(`/api/habits/${habit.id}`, {
        method: "PATCH",
        body: JSON.stringify({ archived: nextArchived }),
      });
      showToast(
        nextArchived ? `“${habit.name}” archived. Your history is safe.` : `“${habit.name}” is back in action.`
      );
      await refresh();
    } catch (error) {
      showToast(error.message, "error");
      button.disabled = false;
    }
  }

  async function deleteHabit(habit, button) {
    const confirmed = window.confirm(`Delete “${habit.name}” and all of its check-ins? This cannot be undone.`);
    if (!confirmed) return;
    button.disabled = true;
    try {
      await request(`/api/habits/${habit.id}`, { method: "DELETE" });
      showToast(`“${habit.name}” was deleted.`);
      await refresh();
    } catch (error) {
      showToast(error.message, "error");
      button.disabled = false;
    }
  }

  async function handleCardClick(event) {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const card = button.closest(".habit-card");
    if (!card) return;
    const habit = state.habits.find((item) => item.id === Number(card.dataset.id));
    if (!habit) return;
    const action = button.dataset.action;
    if (action === "toggle") {
      await toggleCheckin(habit, button.dataset.date, button);
    } else if (action === "toggle-archive") {
      await toggleArchive(habit, button);
    } else if (action === "delete") {
      await deleteHabit(habit, button);
    }
  }

  function bindEvents() {
    $("new-habit-button").addEventListener("click", openDialog);
    $("empty-cta").addEventListener("click", openDialog);
    $("dialog-close").addEventListener("click", closeDialog);
    $("dialog-cancel").addEventListener("click", closeDialog);
    $("habit-dialog").addEventListener("click", (event) => {
      if (event.target === event.currentTarget) closeDialog();
    });
    $("habit-name").addEventListener("input", () => {
      updatePreviewName();
      $("habit-form-error").hidden = true;
    });
    $("habit-form").addEventListener("submit", createHabit);
    $("show-archived").addEventListener("change", async (event) => {
      state.showArchived = event.target.checked;
      await refresh();
    });
    $("habit-grid").addEventListener("click", handleCardClick);
  }

  function init() {
    buildPickers();
    bindEvents();
    refresh();
  }

  init();
})();
