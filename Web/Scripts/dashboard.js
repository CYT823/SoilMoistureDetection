const API_BASE_URL = "https://soilservice.zeabur.app";
const DEFAULT_RANGE_HOURS = 1;
const DAILY_STATS_DAYS = 5;
const DRY_SENSOR_VALUE = 2100;
const WET_SENSOR_VALUE = 1600;
const LANGUAGE_STORAGE_KEY = "soil-dashboard-language";
const AUTH_STORAGE_KEY = "soil-dashboard-admin-auth";
const ADMIN_TOKEN_STORAGE_KEY = "soil-dashboard-admin-token";

const translations = {
  en: {
    appTitle: "Soil Moisture Dashboard",
    appSubtitle: "Live ESP32 moisture readings, pump state, and fan state",
    overviewTab: "Overview",
    dailyTab: "Daily Stats",
    wateringTab: "Watering Events",
    loginTab: "Admin Login",
    controlTab: "Remote Control",
    latestMoisture: "Latest soil moisture",
    pumpState: "Pump state",
    fanState: "Fan state",
    latestUpdate: "Latest update",
    wateringCallsSelectedRange: "Watering calls, selected range",
    averageMoisture: "Average soil moisture, selected range",
    lowestMoisture: "Lowest soil moisture, selected range",
    moistureTrend: "Soil Moisture Trend",
    range1Hour: "1 hour",
    range1Day: "1 day",
    range5Hours: "5 hours",
    updateButton: "Update",
    dailyMoistureSummary: "Daily Soil Moisture Summary",
    dailyMoistureNote: "Average, lowest, and highest by day",
    dailyWatering: "Daily Watering",
    dailyWateringNote: "Watering calls and total pump runtime",
    recentWateringEvents: "Recent Watering Events",
    wateringEventsNote: "Start time, end time, and runtime for the past 5 days",
    adminLogin: "Admin Login",
    loginNote: "Login is required before using remote control.",
    username: "Username",
    password: "Password",
    login: "Login",
    logout: "Logout",
    loginSuccess: "Logged in",
    loginFailed: "Incorrect username or password",
    loginRequired: "Please login to use remote control",
    loggedOut: "Logged out",
    remoteControl: "Remote Control",
    remoteControlNote: "Choose auto to let ESP32 use local sensor and schedule logic",
    pumpControl: "Pump control",
    fanControl: "Fan control",
    auto: "Auto",
    forceOn: "On",
    forceOff: "Off",
    currentCommand: "Current command",
    start: "Start",
    end: "End",
    duration: "Duration",
    loadingData: "Loading data...",
    savingControl: "Saving control...",
    controlSaved: "Control updated",
    couldNotLoad: "Could not load API data",
    couldNotSave: "Could not update remote control",
    updated: "Updated",
    raw: "Raw",
    on: "On",
    off: "Off",
    running: "Running",
    noWateringEvents: "No watering events found.",
    readings: "readings",
    moistureLegend: "Moisture",
    pumpOnLegend: "Pump On",
    fanOnLegend: "Fan On",
    averageLegend: "Average",
    lowestLegend: "Lowest",
    highestLegend: "Highest",
    callsLegend: "Calls",
    runtimeMinutesLegend: "Runtime Minutes",
    moistureAxis: "Moisture %",
    deviceAxis: "Device",
    callsAxis: "Calls",
    minutesAxis: "Minutes",
  },
  zh: {
    appTitle: "土壤濕度儀表板",
    appSubtitle: "即時 ESP32 土壤濕度、水泵與風扇狀態",
    overviewTab: "總覽",
    dailyTab: "每日統計",
    wateringTab: "澆水紀錄",
    loginTab: "管理員登入",
    controlTab: "遠端控制",
    latestMoisture: "最新土壤濕度",
    pumpState: "水泵狀態",
    fanState: "風扇狀態",
    latestUpdate: "最新更新",
    wateringCalls5Days: "過去 5 天澆水次數",
    averageMoisture: "所選範圍平均濕度",
    lowestMoisture: "所選範圍最低濕度",
    moistureTrend: "土壤濕度趨勢",
    range1Hour: "1 小時",
    range1Day: "1 天",
    range5Days: "5 天",
    dailyMoistureSummary: "每日土壤濕度摘要",
    dailyMoistureNote: "每日平均、最低與最高濕度",
    dailyWatering: "每日澆水",
    dailyWateringNote: "澆水次數與水泵運轉時間",
    recentWateringEvents: "近期澆水紀錄",
    wateringEventsNote: "過去 5 天的開始時間、結束時間與持續時間",
    adminLogin: "管理員登入",
    loginNote: "登入後才能使用遠端控制。",
    username: "帳號",
    password: "密碼",
    login: "登入",
    logout: "登出",
    loginSuccess: "已登入",
    loginFailed: "帳號或密碼錯誤",
    loginRequired: "請先登入才能使用遠端控制",
    loggedOut: "已登出",
    remoteControl: "遠端控制",
    remoteControlNote: "選擇自動時，ESP32 會使用本機感測與排程邏輯",
    pumpControl: "水泵控制",
    fanControl: "風扇控制",
    auto: "自動",
    forceOn: "開啟",
    forceOff: "關閉",
    currentCommand: "目前命令",
    start: "開始",
    end: "結束",
    duration: "持續時間",
    loadingData: "載入資料中...",
    savingControl: "儲存控制中...",
    controlSaved: "控制已更新",
    couldNotLoad: "無法載入 API 資料",
    couldNotSave: "無法更新遠端控制",
    updated: "已更新",
    raw: "原始值",
    on: "開啟",
    off: "關閉",
    running: "執行中",
    noWateringEvents: "尚無澆水紀錄。",
    readings: "筆資料",
    moistureLegend: "濕度",
    pumpOnLegend: "水泵開啟",
    fanOnLegend: "風扇開啟",
    averageLegend: "平均",
    lowestLegend: "最低",
    highestLegend: "最高",
    callsLegend: "次數",
    runtimeMinutesLegend: "運轉分鐘",
    moistureAxis: "濕度 %",
    deviceAxis: "設備",
    callsAxis: "次數",
    minutesAxis: "分鐘",
  },
};

const charts = {
  moisture: echarts.init(document.getElementById("moistureChart")),
  dailyMoisture: echarts.init(document.getElementById("dailyMoistureChart")),
  dailyWatering: echarts.init(document.getElementById("dailyWateringChart")),
};

Object.assign(translations.zh, {
  wateringCallsSelectedRange: "選取範圍澆水次數",
  range5Hours: "5 小時",
  updateButton: "更新",
});

let latestRecord = null;
let rangeRecords = [];
let rangeStats = null;
let fiveDayStats = null;
let dailyStats = [];
let wateringEvents = [];
let controlState = null;
let selectedRangeHours = DEFAULT_RANGE_HOURS;
let currentLanguage = localStorage.getItem(LANGUAGE_STORAGE_KEY) || "en";
let historicalDataLoaded = false;
if (!translations[currentLanguage]) currentLanguage = "en";

function t(key) {
  return translations[currentLanguage][key] || translations.en[key] || key;
}

function isLoggedIn() {
  return Boolean(localStorage.getItem(ADMIN_TOKEN_STORAGE_KEY));
}

function getAdminHeaders() {
  return {
    "Content-Type": "application/json",
    "X-Admin-Token": localStorage.getItem(ADMIN_TOKEN_STORAGE_KEY) || "",
  };
}

function getLocale() {
  return currentLanguage === "zh" ? "zh-TW" : undefined;
}

function normalizeApiDate(value) {
  if (!value) return null;
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T/.test(value)) return value;
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(value)) {
    return value.replace(" ", "T");
  }
  return value;
}

function formatDateTime(value) {
  const normalized = normalizeApiDate(value);
  if (!normalized) return "--";
  return new Date(normalized).toLocaleString(getLocale());
}

function formatTime(value) {
  const normalized = normalizeApiDate(value);
  if (!normalized) return "--";
  return new Date(normalized).toLocaleTimeString(getLocale(), {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatDate(value) {
  const normalized = normalizeApiDate(value);
  if (!normalized) return "--";
  return new Date(normalized).toLocaleDateString(getLocale(), {
    month: "short",
    day: "numeric",
  });
}

function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) return t("running");
  if (seconds < 60) return currentLanguage === "zh" ? `${seconds} 秒` : `${seconds}s`;

  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  if (currentLanguage === "zh") {
    return remainingSeconds === 0
      ? `${minutes} 分鐘`
      : `${minutes} 分鐘 ${remainingSeconds} 秒`;
  }

  return remainingSeconds === 0
    ? `${minutes}m`
    : `${minutes}m ${remainingSeconds}s`;
}

function normalizeBoolean(value) {
  if (value === true || value === 1 || value === "1") return true;
  if (value === false || value === 0 || value === "0") return false;
  return null;
}

function rawToMoisturePercent(rawValue) {
  if (rawValue === null || rawValue === undefined) return null;

  const rawRange = DRY_SENSOR_VALUE - WET_SENSOR_VALUE;
  const percentage = ((DRY_SENSOR_VALUE - rawValue) / rawRange) * 100;
  return Math.max(0, Math.min(100, Math.round(percentage)));
}

function formatMoisture(rawValue) {
  const percentage = rawToMoisturePercent(rawValue);
  return percentage === null ? "--" : `${percentage}%`;
}

function formatState(value) {
  const normalized = normalizeBoolean(value);
  return normalized === true ? "ON" : normalized === false ? "OFF" : "--";
}

function formatDeviceChartValue(value) {
  return Number(value) === 1 ? "ON" : "OFF";
}

function formatMode(mode) {
  if (mode === "on") return t("forceOn");
  if (mode === "off") return t("forceOff");
  return t("auto");
}

function getRangeLabel(hours) {
  if (hours === 1) return currentLanguage === "zh" ? "過去 1 小時" : "Last 1 hour";
  if (hours === 5) return currentLanguage === "zh" ? "過去 5 小時" : "Last 5 hours";
  if (hours === 24) return currentLanguage === "zh" ? "過去 1 天" : "Last 1 day";
  return currentLanguage === "zh" ? "過去 5 天" : "Last 5 days";
}

function setStatus(message) {
  document.getElementById("status").textContent = message;
}

function showTab(tabName) {
  document.querySelectorAll(".tab-button").forEach((tabButton) => {
    tabButton.classList.toggle("active", tabButton.dataset.tab === tabName);
  });

  document.querySelectorAll(".tab-page").forEach((page) => {
    page.classList.toggle("active", page.id === `${tabName}Tab`);
  });

  Object.values(charts).forEach((chart) => chart.resize());
}

function applyTranslations() {
  document.documentElement.lang = currentLanguage === "zh" ? "zh-Hant" : "en";
  document.title = t("appTitle");

  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });

  document.querySelectorAll(".language-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.language === currentLanguage);
  });
}

function applyAuthState() {
  const authenticated = isLoggedIn();

  document.querySelectorAll(".auth-only").forEach((element) => {
    element.classList.toggle("hidden", !authenticated);
  });

  document.getElementById("logoutButton").classList.toggle("hidden", !authenticated);

  if (!authenticated && document.getElementById("controlTab").classList.contains("active")) {
    showTab("login");
  }
}

function updateLatestCards() {
  document.getElementById("latestMoisture").textContent = formatMoisture(
    latestRecord?.moisture,
  );
  document.getElementById("latestMoistureRaw").textContent = latestRecord
    ? `${t("raw")} ${latestRecord.moisture}`
    : "";
  document.getElementById("pumpState").textContent = formatState(latestRecord?.is_watering);
  document.getElementById("fanState").textContent = formatState(latestRecord?.is_fan_on);
  document.getElementById("latestTime").textContent = latestRecord
    ? formatDateTime(latestRecord.created_at)
    : "--";
  document.getElementById("wateringCalls").textContent =
    rangeStats?.watering_call_count ?? "--";
}

function updateRangeStatistics() {
  document.getElementById("averageMoisture").textContent = formatMoisture(
    rangeStats?.average_moisture,
  );
  document.getElementById("lowestMoisture").textContent = formatMoisture(
    rangeStats?.maximum_moisture,
  );
  document.getElementById("rangeSummary").textContent =
    `${getRangeLabel(selectedRangeHours)} - ${rangeStats?.reading_count ?? 0} ${t("readings")}`;
}

function updateControlView() {
  document.querySelectorAll(".control-button").forEach((button) => {
    const currentMode = controlState?.[button.dataset.device] || "auto";
    button.classList.toggle("active", button.dataset.mode === currentMode);
  });

  document.getElementById("pumpCommand").textContent = formatMode(controlState?.pump);
  document.getElementById("fanCommand").textContent = formatMode(controlState?.fan);
}

function renderMoistureChart(records) {
  const moistureValues = records.map((record) => [
    normalizeApiDate(record.created_at),
    rawToMoisturePercent(record.moisture),
  ]);
  const pumpValues = records.map((record) => [
    normalizeApiDate(record.created_at),
    normalizeBoolean(record.is_watering) ? 1 : 0,
  ]);
  const fanValues = records.map((record) => [
    normalizeApiDate(record.created_at),
    normalizeBoolean(record.is_fan_on) ? 1 : 0,
  ]);

  charts.moisture.setOption({
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross" },
      formatter: (params) => {
        const rows = Array.isArray(params) ? params : [params];
        const title = rows[0]?.axisValue ? formatDateTime(rows[0].axisValue) : "";
        const lines = rows.map((item) => {
          const value = Array.isArray(item.data) ? item.data[1] : item.value;
          const displayValue =
            item.seriesName === t("moistureLegend")
              ? `${value}%`
              : formatDeviceChartValue(value);
          return `${item.marker}${item.seriesName}: ${displayValue}`;
        });
        return [title, ...lines].join("<br />");
      },
    },
    legend: {
      top: 0,
      data: [t("moistureLegend"), t("pumpOnLegend"), t("fanOnLegend")],
    },
    grid: {
      left: 44,
      right: 28,
      top: 48,
      bottom: 88,
    },
    xAxis: {
      type: "time",
      axisLabel: {
        formatter: (value) =>
          selectedRangeHours === 1
            ? formatTime(value)
            : new Date(value).toLocaleString(getLocale(), {
                month: "short",
                day: "numeric",
                hour: "2-digit",
                minute: "2-digit",
              }),
      },
    },
    yAxis: [
      {
        type: "value",
        name: t("moistureAxis"),
        min: 0,
        max: 100,
        axisLabel: { formatter: "{value}%" },
      },
      {
        type: "value",
        name: t("deviceAxis"),
        min: 0,
        max: 1,
        interval: 1,
        axisLabel: {
          formatter: formatDeviceChartValue,
        },
      },
    ],
    dataZoom: [
      { type: "inside", throttle: 50 },
      { type: "slider", height: 26, bottom: 24 },
    ],
    series: [
      {
        name: t("moistureLegend"),
        data: moistureValues,
        type: "line",
        smooth: true,
        showSymbol: selectedRangeHours <= 1,
        symbolSize: 6,
        lineStyle: { width: 3 },
      },
      {
        name: t("pumpOnLegend"),
        data: pumpValues,
        type: "line",
        yAxisIndex: 1,
        step: "end",
        showSymbol: selectedRangeHours <= 1,
        symbolSize: 5,
      },
      {
        name: t("fanOnLegend"),
        data: fanValues,
        type: "line",
        yAxisIndex: 1,
        step: "end",
        showSymbol: selectedRangeHours <= 1,
        symbolSize: 5,
      },
    ],
  });
}

function renderDailyMoistureChart(records) {
  const dates = records.map((record) => formatDate(record.record_date));
  const averageValues = records.map((record) =>
    rawToMoisturePercent(record.average_moisture),
  );
  const lowestValues = records.map((record) =>
    rawToMoisturePercent(record.maximum_moisture),
  );
  const highestValues = records.map((record) =>
    rawToMoisturePercent(record.minimum_moisture),
  );

  charts.dailyMoisture.setOption({
    tooltip: { trigger: "axis" },
    legend: {
      top: 0,
      data: [t("averageLegend"), t("lowestLegend"), t("highestLegend")],
    },
    grid: { left: 44, right: 28, top: 48, bottom: 44 },
    xAxis: { type: "category", data: dates },
    yAxis: {
      type: "value",
      name: t("moistureAxis"),
      min: 0,
      max: 100,
      axisLabel: { formatter: "{value}%" },
    },
    series: [
      { name: t("averageLegend"), data: averageValues, type: "bar", barMaxWidth: 34 },
      { name: t("lowestLegend"), data: lowestValues, type: "line", symbolSize: 6 },
      { name: t("highestLegend"), data: highestValues, type: "line", symbolSize: 6 },
    ],
  });
}

function renderDailyWateringChart(records) {
  const dates = records.map((record) => formatDate(record.record_date));
  const runtimeMinutes = records.map((record) =>
    Math.round((record.watering_total_seconds / 60) * 10) / 10,
  );

  charts.dailyWatering.setOption({
    tooltip: { trigger: "axis" },
    legend: {
      top: 0,
      data: [t("callsLegend"), t("runtimeMinutesLegend")],
    },
    grid: { left: 44, right: 44, top: 48, bottom: 44 },
    xAxis: { type: "category", data: dates },
    yAxis: [
      { type: "value", name: t("callsAxis"), minInterval: 1 },
      { type: "value", name: t("minutesAxis") },
    ],
    series: [
      {
        name: t("callsLegend"),
        data: records.map((record) => record.watering_call_count),
        type: "bar",
        barMaxWidth: 34,
      },
      {
        name: t("runtimeMinutesLegend"),
        data: runtimeMinutes,
        type: "line",
        yAxisIndex: 1,
        symbolSize: 6,
      },
    ],
  });
}

function renderWateringEventsTable(records) {
  const body = document.getElementById("wateringEventRows");

  if (records.length === 0) {
    body.innerHTML = `<tr><td colspan="3">${t("noWateringEvents")}</td></tr>`;
    return;
  }

  body.innerHTML = records
    .slice()
    .reverse()
    .map(
      (record) => `
        <tr>
          <td>${formatDateTime(record.started_at)}</td>
          <td>${record.ended_at ? formatDateTime(record.ended_at) : t("running")}</td>
          <td>${formatDuration(record.duration_seconds)}</td>
        </tr>
      `,
    )
    .join("");
}

function refreshDashboardView() {
  refreshOverviewView();
  renderDailyMoistureChart(dailyStats);
  renderDailyWateringChart(dailyStats);
  renderWateringEventsTable(wateringEvents);
}

function refreshOverviewView() {
  updateLatestCards();
  updateRangeStatistics();
  updateControlView();
  renderMoistureChart(rangeRecords);
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`API request failed: ${url}`);
  return response.json();
}

async function loadControlState() {
  if (!isLoggedIn()) {
    controlState = null;
    updateControlView();
    return;
  }

  controlState = await fetchJson(`${API_BASE_URL}/control`);
  updateControlView();
}

async function loadOverviewData() {
  try {
    setStatus(t("loadingData"));

    const [latest, records, stats] = await Promise.all([
      fetchJson(`${API_BASE_URL}/data/latest`),
      fetchJson(`${API_BASE_URL}/data/range?hours=${selectedRangeHours}&max_points=1000`),
      fetchJson(`${API_BASE_URL}/stats/summary?hours=${selectedRangeHours}`),
    ]);

    latestRecord = latest;
    rangeRecords = records;
    rangeStats = stats;

    if (isLoggedIn()) {
      controlState = await fetchJson(`${API_BASE_URL}/control`);
    }

    refreshOverviewView();
    setStatus(`${t("updated")} ${formatTime(new Date())}`);
  } catch (error) {
    setStatus(t("couldNotLoad"));
    console.error(error);
  }
}

async function loadHistoricalData() {
  if (historicalDataLoaded) {
    refreshDashboardView();
    return;
  }

  try {
    setStatus(t("loadingData"));

    const [daily, events] = await Promise.all([
      fetchJson(`${API_BASE_URL}/stats/daily?days=${DAILY_STATS_DAYS}`),
      fetchJson(`${API_BASE_URL}/watering/events?days=${DAILY_STATS_DAYS}`),
    ]);

    dailyStats = daily;
    wateringEvents = events;
    historicalDataLoaded = true;

    refreshDashboardView();
    setStatus(`${t("updated")} ${formatTime(new Date())}`);
  } catch (error) {
    setStatus(t("couldNotLoad"));
    console.error(error);
  }
}

async function updateRemoteControl(device, mode) {
  if (!isLoggedIn()) {
    setStatus(t("loginRequired"));
    showTab("login");
    return;
  }

  try {
    setStatus(t("savingControl"));
    controlState = await fetchJson(`${API_BASE_URL}/control`, {
      method: "PATCH",
      headers: getAdminHeaders(),
      body: JSON.stringify({ [device]: mode }),
    });
    updateControlView();
    setStatus(`${t("controlSaved")} ${formatTime(new Date())}`);
  } catch (error) {
    setStatus(t("couldNotSave"));
    console.error(error);
  }
}

function bindLanguageButtons() {
  document.querySelectorAll(".language-button").forEach((button) => {
    button.addEventListener("click", () => {
      currentLanguage = button.dataset.language;
      localStorage.setItem(LANGUAGE_STORAGE_KEY, currentLanguage);
      applyTranslations();
      refreshDashboardView();
      setStatus(`${t("updated")} ${formatTime(new Date())}`);
    });
  });
}

function bindRangeButtons() {
  document.querySelectorAll(".range-button").forEach((button) => {
    button.addEventListener("click", () => {
      selectedRangeHours = Number(button.dataset.rangeHours);

      document.querySelectorAll(".range-button").forEach((rangeButton) => {
        rangeButton.classList.toggle("active", rangeButton === button);
      });

      loadOverviewData();
    });
  });
}

function bindUpdateButton() {
  document.getElementById("updateButton").addEventListener("click", () => {
    loadOverviewData();
  });
}

function bindControlButtons() {
  document.querySelectorAll(".control-button").forEach((button) => {
    button.addEventListener("click", () => {
      updateRemoteControl(button.dataset.device, button.dataset.mode);
    });
  });
}

function bindLoginForm() {
  const form = document.getElementById("loginForm");
  const message = document.getElementById("loginMessage");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const username = document.getElementById("loginUsername").value.trim();
    const password = document.getElementById("loginPassword").value;

    try {
      const auth = await fetchJson(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });

      localStorage.setItem(ADMIN_TOKEN_STORAGE_KEY, auth.token);
      localStorage.setItem(AUTH_STORAGE_KEY, "true");
      form.reset();
      message.textContent = t("loginSuccess");
      applyAuthState();
      await loadControlState();
      showTab("control");
      setStatus(t("loginSuccess"));
    } catch (error) {
      message.textContent = t("loginFailed");
      setStatus(t("loginFailed"));
      console.error(error);
    }
  });

  document.getElementById("logoutButton").addEventListener("click", () => {
    localStorage.removeItem(AUTH_STORAGE_KEY);
    localStorage.removeItem(ADMIN_TOKEN_STORAGE_KEY);
    controlState = null;
    applyAuthState();
    updateControlView();
    showTab("overview");
    setStatus(t("loggedOut"));
  });
}

function bindTabs() {
  document.querySelectorAll(".tab-button").forEach((button) => {
    button.addEventListener("click", () => {
      const tabName = button.dataset.tab;

      if (tabName === "control" && !isLoggedIn()) {
        showTab("login");
        setStatus(t("loginRequired"));
        return;
      }

      showTab(tabName);

      if (tabName === "daily" || tabName === "watering") {
        loadHistoricalData();
      }
    });
  });
}

window.addEventListener("resize", () => {
  Object.values(charts).forEach((chart) => chart.resize());
});

applyTranslations();
applyAuthState();
bindLanguageButtons();
bindRangeButtons();
bindUpdateButton();
bindControlButtons();
bindLoginForm();
bindTabs();
loadOverviewData();
