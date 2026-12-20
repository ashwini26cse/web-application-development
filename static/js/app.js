(() => {
  "use strict";

  const STORAGE_KEY = "attendance_margin_subjects_v1";
  const THEME_KEY = "attendance_margin_theme_v1";
  const GAUGE_CIRCUMFERENCE = 2 * Math.PI * 68;
  const DEFAULT_TARGET = (window.APP_CONFIG && window.APP_CONFIG.defaultTarget) || 75;
  const MAX_CLASSES = (window.APP_CONFIG && window.APP_CONFIG.maxClasses) || 10000;

  const $ = (id) => document.getElementById(id);

  const els = {
    themeToggle: $("themeToggle"),
    themeIcon: $("themeIcon"),
    themeLabel: $("themeLabel"),
    form: $("calcForm"),
    subject: $("subjectInput"),
    attended: $("attendedInput"),
    total: $("totalInput"),
    target: $("targetInput"),
    targetReadout: $("targetReadout"),
    globalError: $("calcGlobalError"),
    calcBtn: $("calcBtn"),
    addToTrackerBtn: $("addToTrackerBtn"),
    resetBtn: $("resetBtn"),
    gaugeProgress: $("gaugeProgress"),
    pctValue: $("pctValue"),
    targetSub: $("targetSub"),
    statusBadge: $("statusBadge"),
    resultHeadline: $("resultHeadline"),
    resultAdvice: $("resultAdvice"),
    statAttended: $("statAttended"),
    statMissed: $("statMissed"),
    statCanMiss: $("statCanMiss"),
    statMustAttend: $("statMustAttend"),
    whatIfRange: $("whatIfRange"),
    whatIfCount: $("whatIfCount"),
    simAttendPct: $("simAttendPct"),
    simAttendRatio: $("simAttendRatio"),
    simMissPct: $("simMissPct"),
    simMissRatio: $("simMissRatio"),
    loadSampleBtn: $("loadSampleBtn"),
    exportCsvBtn: $("exportCsvBtn"),
    clearAllBtn: $("clearAllBtn"),
    overallPct: $("overallPct"),
    overallFraction: $("overallFraction"),
    overallSafe: $("overallSafe"),
    overallRisk: $("overallRisk"),
    trackerTableWrap: $("trackerTableWrap"),
    trackerBody: $("trackerBody"),
    emptyState: $("emptyState"),
    toast: $("toast"),
  };

  let lastResult = null;
  let subjects = loadSubjects();
  let toastTimer = null;

  function showToast(message) {
    els.toast.textContent = message;
    els.toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.toast.hidden = true;
    }, 2600);
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    els.themeIcon.textContent = theme === "dark" ? "☀️" : "🌙";
    els.themeLabel.textContent = theme === "dark" ? "Light" : "Dark";
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch (_e) {
      // Ignore storage errors
    }
  }

  function initTheme() {
    let saved = "light";
    try {
      saved = localStorage.getItem(THEME_KEY) || "light";
    } catch (_e) {
      saved = "light";
    }
    applyTheme(saved === "dark" ? "dark" : "light");
  }

  function loadSubjects() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (_e) {
      return [];
    }
  }

  function saveSubjects() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(subjects));
    } catch (_e) {
      showToast("Could not save to browser storage.");
    }
  }

  function clearErrors() {
    ["subject", "attended", "total", "target"].forEach((key) => {
      const errEl = $(`err-${key}`);
      const inputEl = els[key];
      if (errEl) errEl.textContent = "";
      if (inputEl) inputEl.classList.remove("invalid");
    });
    els.globalError.hidden = true;
    els.globalError.textContent = "";
  }

  function showFieldErrors(errors, globalMessage) {
    clearErrors();
    if (errors && typeof errors === "object") {
      Object.entries(errors).forEach(([key, msg]) => {
        const errEl = $(`err-${key}`);
        const inputEl = els[key];
        if (errEl) errEl.textContent = msg;
        if (inputEl) inputEl.classList.add("invalid");
      });
    }
    if (globalMessage && (!errors || !Object.keys(errors).some((k) => $(`err-${k}`)))) {
      els.globalError.textContent = globalMessage;
      els.globalError.hidden = false;
    }
  }

  function syncTargetChips(value) {
    const num = Number(value);
    els.targetReadout.textContent = Number.isFinite(num) ? `${num}%` : "—";
    document.querySelectorAll(".chip[data-target]").forEach((chip) => {
      chip.classList.toggle("active", Number(chip.dataset.target) === num);
    });
  }

  function statusColor(status) {
    switch (status) {
      case "safe":
        return "var(--safe)";
      case "ontrack":
        return "var(--ontrack)";
      case "warning":
        return "var(--warning)";
      case "critical":
        return "var(--danger)";
      default:
        return "var(--neutral)";
    }
  }

  function updateSimulator() {
    const n = Number(els.whatIfRange.value) || 1;
    els.whatIfCount.textContent = String(n);
    document.querySelectorAll(".sim-n").forEach((el) => {
      el.textContent = String(n);
    });

    if (!lastResult) return;
    const { attended, total, target } = lastResult;

    const attendA = attended + n;
    const attendT = total + n;
    const attendPct = attendT > 0 ? (attendA / attendT) * 100 : 0;

    const missA = attended;
    const missT = total + n;
    const missPct = missT > 0 ? (missA / missT) * 100 : 0;

    els.simAttendPct.textContent = `${attendPct.toFixed(2)}%`;
    els.simAttendPct.className = attendPct + 1e-9 >= target ? "text-safe" : "text-danger";
    els.simAttendRatio.textContent = `${attendA} / ${attendT} classes`;

    els.simMissPct.textContent = `${missPct.toFixed(2)}%`;
    els.simMissPct.className = missPct + 1e-9 >= target ? "text-safe" : "text-danger";
    els.simMissRatio.textContent = `${missA} / ${missT} classes`;
  }

  function renderResult(data) {
    lastResult = data;
    const pct = Math.max(0, Math.min(100, Number(data.percentage) || 0));
    const offset = GAUGE_CIRCUMFERENCE * (1 - pct / 100);
    els.gaugeProgress.style.strokeDasharray = String(GAUGE_CIRCUMFERENCE);
    els.gaugeProgress.style.strokeDashoffset = String(offset);
    els.gaugeProgress.style.stroke = statusColor(data.status);

    els.pctValue.textContent = `${pct.toFixed(2)}%`;
    els.targetSub.textContent = `Target: ${data.target}%`;

    els.statusBadge.textContent = data.status_label;
    els.statusBadge.className = `status-badge status-${data.status}`;

    els.resultHeadline.textContent = data.headline;
    els.resultAdvice.textContent = data.advice;

    els.statAttended.textContent = String(data.attended);
    els.statMissed.textContent = String(data.missed);
    els.statCanMiss.textContent = String(data.can_miss);
    els.statMustAttend.textContent = data.impossible ? "∞" : String(data.must_attend);

    updateSimulator();
  }

  function validateClientPayload(payload) {
    const errors = {};
    if (payload.subject.length > 80) {
      errors.subject = "Subject name cannot exceed 80 characters.";
    }
    const a = payload.attended;
    const t = payload.total;
    const tgt = payload.target;

    if (a === "" || !Number.isInteger(Number(a)) || Number(a) < 0 || Number(a) > MAX_CLASSES) {
      errors.attended = `Enter a whole number between 0 and ${MAX_CLASSES}.`;
    }
    if (t === "" || !Number.isInteger(Number(t)) || Number(t) < 0 || Number(t) > MAX_CLASSES) {
      errors.total = `Enter a whole number between 0 and ${MAX_CLASSES}.`;
    }
    if (!errors.attended && !errors.total && Number(a) > Number(t)) {
      errors.attended = "Attended classes cannot exceed total classes conducted.";
    }
    if (tgt === "" || !Number.isFinite(Number(tgt)) || Number(tgt) < 1 || Number(tgt) > 100) {
      errors.target = "Target percentage must be between 1 and 100.";
    }
    return errors;
  }

  function getFormPayload() {
    return {
      subject: els.subject.value.trim(),
      attended: els.attended.value.trim(),
      total: els.total.value.trim(),
      target: els.target.value.trim(),
    };
  }

  async function runCalculation({ silent = false } = {}) {
    const raw = getFormPayload();
    const clientErrors = validateClientPayload(raw);
    if (Object.keys(clientErrors).length > 0) {
      showFieldErrors(clientErrors);
      return null;
    }

    clearErrors();
    try {
      const res = await fetch("/api/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          subject: raw.subject,
          attended: Number(raw.attended),
          total: Number(raw.total),
          target: Number(raw.target),
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        showFieldErrors(data.field_errors, data.error);
        return null;
      }
      renderResult(data);
      return data;
    } catch (_err) {
      if (!silent) {
        showFieldErrors(null, "Unable to reach the server. Please check that Flask is running.");
      }
      return null;
    }
  }

  function createMarginText(item) {
    if (item.total === 0) return "No classes yet";
    if (item.impossible) return "Unreachable";
    if (item.meets_target) {
      return item.can_miss === 0 ? "On edge (skip 0)" : `Can skip ${item.can_miss}`;
    }
    return `Attend next ${item.must_attend}`;
  }

  async function renderTracker() {
    if (!subjects.length) {
      els.trackerBody.innerHTML = "";
      els.trackerTableWrap.hidden = true;
      els.emptyState.hidden = false;
      els.overallPct.textContent = "0.00%";
      els.overallFraction.textContent = "0 / 0";
      els.overallSafe.textContent = "0";
      els.overallRisk.textContent = "0";
      return;
    }

    els.trackerTableWrap.hidden = false;
    els.emptyState.hidden = true;

    try {
      const res = await fetch("/api/summary", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subjects }),
      });
      const data = await res.json();
      if (!res.ok) {
        showToast(data.error || "Could not compute semester summary.");
        return;
      }

      els.overallPct.textContent = `${data.overall.percentage.toFixed(2)}%`;
      els.overallFraction.textContent = `${data.overall.attended} / ${data.overall.total}`;
      els.overallSafe.textContent = String(data.overall.safe_count);
      els.overallRisk.textContent = String(data.overall.risk_count);

      els.trackerBody.innerHTML = "";
      data.subjects.forEach((item, index) => {
        const tr = document.createElement("tr");

        const tdName = document.createElement("td");
        tdName.className = "subject-name-cell";
        tdName.textContent = item.subject;

        const tdFrac = document.createElement("td");
        tdFrac.textContent = `${item.attended} / ${item.total}`;

        const tdPct = document.createElement("td");
        const pctSpan = document.createElement("strong");
        pctSpan.textContent = `${item.percentage.toFixed(2)}%`;
        const bar = document.createElement("div");
        bar.className = "mini-bar";
        const fill = document.createElement("div");
        fill.className = "mini-bar-fill";
        fill.style.width = `${Math.max(0, Math.min(100, item.percentage))}%`;
        fill.style.background = statusColor(item.status);
        bar.appendChild(fill);
        tdPct.appendChild(pctSpan);
        tdPct.appendChild(bar);

        const tdTarget = document.createElement("td");
        tdTarget.textContent = `${item.target}%`;

        const tdStatus = document.createElement("td");
        const badge = document.createElement("span");
        badge.className = `status-badge status-${item.status}`;
        badge.textContent = createMarginText(item);
        tdStatus.appendChild(badge);

        const tdLog = document.createElement("td");
        const logWrap = document.createElement("div");
        logWrap.className = "quick-log";
        const btnP = document.createElement("button");
        btnP.type = "button";
        btnP.className = "btn-log btn-log-p";
        btnP.textContent = "+1 P";
        btnP.title = "Log 1 attended class";
        btnP.addEventListener("click", () => {
          subjects[index].attended += 1;
          subjects[index].total += 1;
          saveSubjects();
          renderTracker();
        });
        const btnA = document.createElement("button");
        btnA.type = "button";
        btnA.className = "btn-log btn-log-a";
        btnA.textContent = "+1 A";
        btnA.title = "Log 1 missed class";
        btnA.addEventListener("click", () => {
          subjects[index].total += 1;
          saveSubjects();
          renderTracker();
        });
        logWrap.appendChild(btnP);
        logWrap.appendChild(btnA);
        tdLog.appendChild(logWrap);

        const tdDel = document.createElement("td");
        const btnDel = document.createElement("button");
        btnDel.type = "button";
        btnDel.className = "btn-del";
        btnDel.textContent = "×";
        btnDel.setAttribute("aria-label", `Remove ${item.subject}`);
        btnDel.addEventListener("click", () => {
          subjects.splice(index, 1);
          saveSubjects();
          renderTracker();
          showToast("Subject removed.");
        });
        tdDel.appendChild(btnDel);

        tr.append(tdName, tdFrac, tdPct, tdTarget, tdStatus, tdLog, tdDel);
        els.trackerBody.appendChild(tr);
      });
    } catch (_err) {
      showToast("Unable to update semester tracker.");
    }
  }

  function escapeCsvCell(value) {
    const str = String(value ?? "");
    return /[",\n]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
  }

  async function exportCsv() {
    if (!subjects.length) {
      showToast("Add at least one subject before exporting.");
      return;
    }
    try {
      const res = await fetch("/api/summary", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subjects }),
      });
      const data = await res.json();
      if (!res.ok) {
        showToast("Could not export CSV.");
        return;
      }
      const header = ["Subject", "Attended", "Total", "Missed", "Percentage", "Target", "Status", "Can Miss", "Must Attend"];
      const rows = data.subjects.map((s) => [
        s.subject,
        s.attended,
        s.total,
        s.missed,
        `${s.percentage.toFixed(2)}%`,
        `${s.target}%`,
        s.status_label,
        s.can_miss,
        s.impossible ? "Unreachable" : s.must_attend,
      ]);
      const csv = [header, ...rows].map((row) => row.map(escapeCsvCell).join(",")).join("\n");
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "attendance-report.csv";
      a.click();
      URL.revokeObjectURL(url);
      showToast("Exported attendance-report.csv");
    } catch (_err) {
      showToast("Export failed. Please try again.");
    }
  }

  // Event bindings
  els.themeToggle.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    applyTheme(next);
  });

  els.form.addEventListener("submit", (e) => {
    e.preventDefault();
    runCalculation();
  });

  [els.attended, els.total, els.target].forEach((input) => {
    input.addEventListener("input", () => {
      if (input === els.target) syncTargetChips(input.value);
      runCalculation({ silent: true });
    });
  });

  document.querySelectorAll(".chip[data-target]").forEach((chip) => {
    chip.addEventListener("click", () => {
      els.target.value = chip.dataset.target;
      syncTargetChips(chip.dataset.target);
      runCalculation({ silent: true });
    });
  });

  els.whatIfRange.addEventListener("input", updateSimulator);

  els.addToTrackerBtn.addEventListener("click", async () => {
    const result = await runCalculation();
    if (!result) return;
    const name = result.subject || `Subject ${subjects.length + 1}`;
    subjects.push({
      subject: name,
      attended: result.attended,
      total: result.total,
      target: result.target,
    });
    saveSubjects();
    renderTracker();
    showToast(`Saved "${name}" to tracker.`);
  });

  els.resetBtn.addEventListener("click", () => {
    els.subject.value = "";
    els.attended.value = "28";
    els.total.value = "34";
    els.target.value = String(DEFAULT_TARGET);
    syncTargetChips(DEFAULT_TARGET);
    els.whatIfRange.value = "3";
    clearErrors();
    runCalculation({ silent: true });
  });

  els.loadSampleBtn.addEventListener("click", async () => {
    try {
      const res = await fetch("/api/presets");
      const data = await res.json();
      if (res.ok && Array.isArray(data.subjects)) {
        subjects = data.subjects.map((s) => ({ ...s }));
        saveSubjects();
        renderTracker();
        showToast("Loaded sample semester subjects.");
      }
    } catch (_err) {
      showToast("Unable to load sample subjects.");
    }
  });

  els.exportCsvBtn.addEventListener("click", exportCsv);

  els.clearAllBtn.addEventListener("click", () => {
    if (!subjects.length) return;
    subjects = [];
    saveSubjects();
    renderTracker();
    showToast("Cleared all tracked subjects.");
  });

  // Initialize
  initTheme();
  syncTargetChips(els.target.value);
  runCalculation({ silent: true });
  renderTracker();
})();
