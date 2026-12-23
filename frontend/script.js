/* ============================================================================
   script.js — Personal Expense Tracker & Budget Dashboard
   Architecture:
     - DataService abstracts persistence (localStorage by default; ready to
       connect to an Oracle SQL REST API by setting CONFIG.API_BASE_URL).
     - All calculations use INR (₹) and match Python ETL, Oracle SQL, and
       Power BI KPI definitions identically.
   ============================================================================ */

(() => {
  "use strict";

  // --------------------------------------------------------------------------
  // Configuration (switch USE_REMOTE_API to true when Oracle backend is wired)
  // --------------------------------------------------------------------------
  const CONFIG = {
    USE_REMOTE_API: false,
    API_BASE_URL: "http://localhost:8080/api",
    STORAGE_KEYS: {
      transactions: "fintrack_transactions_v1",
      budgets: "fintrack_budgets_v1",
      users: "fintrack_users_v1",
      categories: "fintrack_categories_v1",
    },
    PAGE_SIZE: 15,
    MONTHS_2025: [
      "2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06",
      "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12",
    ],
  };

  // --------------------------------------------------------------------------
  // Application State
  // --------------------------------------------------------------------------
  const state = {
    users: [],
    categories: [],
    transactions: [],
    budgets: [],
    activeView: "dashboard",
    globalUser: "ALL",
    globalMonth: "ALL",
    txnFilters: {
      search: "",
      type: "ALL",
      category: "ALL",
      payment: "ALL",
      sort: "date_desc",
    },
    currentPage: 1,
    budgetViewMonth: "2025-12",
    categoryEssentialFilter: "ALL",
    modalMode: "edit", // 'edit' | 'quick_add'
    charts: {
      incomeExpense: null,
      categoryPie: null,
      spendingTrend: null,
      savingsTrend: null,
    },
  };

  // --------------------------------------------------------------------------
  // Persistence Layer (Oracle SQL API-ready Repository Pattern)
  // --------------------------------------------------------------------------
  const DataService = {
    loadAll() {
      const seed = window.SEED_DATA || {
        users: [],
        categories: [],
        budgets: [],
        transactions: [],
      };
      const storedTxns = localStorage.getItem(CONFIG.STORAGE_KEYS.transactions);
      const storedBgts = localStorage.getItem(CONFIG.STORAGE_KEYS.budgets);
      const storedUsers = localStorage.getItem(CONFIG.STORAGE_KEYS.users);
      const storedCats = localStorage.getItem(CONFIG.STORAGE_KEYS.categories);

      state.users = storedUsers ? JSON.parse(storedUsers) : structuredClone(seed.users);
      state.categories = storedCats ? JSON.parse(storedCats) : structuredClone(seed.categories);
      state.budgets = storedBgts ? JSON.parse(storedBgts) : structuredClone(seed.budgets);
      state.transactions = storedTxns ? JSON.parse(storedTxns) : structuredClone(seed.transactions);

      // Persist initial seed once so user changes survive reloads
      if (!storedTxns) this.saveTransactions();
      if (!storedBgts) this.saveBudgets();
      if (!storedUsers) localStorage.setItem(CONFIG.STORAGE_KEYS.users, JSON.stringify(state.users));
      if (!storedCats) localStorage.setItem(CONFIG.STORAGE_KEYS.categories, JSON.stringify(state.categories));
    },

    saveTransactions() {
      localStorage.setItem(CONFIG.STORAGE_KEYS.transactions, JSON.stringify(state.transactions));
    },

    saveBudgets() {
      localStorage.setItem(CONFIG.STORAGE_KEYS.budgets, JSON.stringify(state.budgets));
    },

    resetToSeed() {
      Object.values(CONFIG.STORAGE_KEYS).forEach((k) => localStorage.removeItem(k));
      this.loadAll();
    },

    // Placeholder async helper for future Oracle SQL REST backend integration
    async apiFetch(endpoint, options = {}) {
      if (!CONFIG.USE_REMOTE_API) return null;
      const res = await fetch(`${CONFIG.API_BASE_URL}${endpoint}`, {
        headers: { "Content-Type": "application/json" },
        ...options,
      });
      if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
      return res.json();
    },
  };

  // --------------------------------------------------------------------------
  // Formatting & Lookup Helpers
  // --------------------------------------------------------------------------
  const inrFormatter = new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  });

  const inrExactFormatter = new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

  const formatINR = (n) => inrFormatter.format(Number(n) || 0);
  const formatINRExact = (n) => inrExactFormatter.format(Number(n) || 0);

  const monthLabel = (ym) => {
    if (!ym || ym.length < 7) return ym;
    const [y, m] = ym.split("-");
    const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    return `${names[Number(m) - 1] || m} ${y}`;
  };

  const shortMonth = (ym) => monthLabel(ym).split(" ")[0];

  const getUserName = (uid) => {
    const u = state.users.find((x) => x.user_id === uid);
    return u ? u.full_name : uid;
  };

  const getCategory = (catNameOrId) =>
    state.categories.find((c) => c.category_id === catNameOrId || c.category_name === catNameOrId);

  const escapeHtml = (str) =>
    String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");

  const nextTxnId = () => {
    let maxNum = 0;
    for (const t of state.transactions) {
      const m = /^TXN(\d+)$/.exec(t.transaction_id || "");
      if (m) maxNum = Math.max(maxNum, Number(m[1]));
    }
    return `TXN${String(maxNum + 1).padStart(4, "0")}`;
  };

  const nextBudgetId = () => {
    let maxNum = 0;
    for (const b of state.budgets) {
      const m = /^BGT(\d+)$/.exec(b.budget_id || "");
      if (m) maxNum = Math.max(maxNum, Number(m[1]));
    }
    return `BGT${String(maxNum + 1).padStart(4, "0")}`;
  };

  function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.25s ease";
      setTimeout(() => toast.remove(), 260);
    }, 3000);
  }

  // --------------------------------------------------------------------------
  // Filtered Data Selectors
  // --------------------------------------------------------------------------
  function getAvailableMonths() {
    const set = new Set(CONFIG.MONTHS_2025);
    state.transactions.forEach((t) => {
      if (t.transaction_date && t.transaction_date.length >= 7) {
        set.add(t.transaction_date.slice(0, 7));
      }
    });
    return Array.from(set).sort();
  }

  function getGlobalFilteredTxns() {
    return state.transactions.filter((t) => {
      if (state.globalUser !== "ALL" && t.user_id !== state.globalUser) return false;
      if (state.globalMonth !== "ALL" && !t.transaction_date.startsWith(state.globalMonth)) return false;
      return true;
    });
  }

  function getGlobalFilteredBudgets() {
    return state.budgets.filter((b) => {
      if (state.globalUser !== "ALL" && b.user_id !== state.globalUser) return false;
      if (state.globalMonth !== "ALL" && b.year_month !== state.globalMonth) return false;
      return true;
    });
  }

  // --------------------------------------------------------------------------
  // Populate Dropdowns
  // --------------------------------------------------------------------------
  function populateSelects() {
    const userOptions = state.users
      .map((u) => `<option value="${u.user_id}">${escapeHtml(u.full_name)} (${u.user_id})</option>`)
      .join("");

    document.getElementById("globalUserFilter").innerHTML =
      `<option value="ALL">All Users</option>${userOptions}`;
    document.getElementById("incUser").innerHTML = userOptions;
    document.getElementById("expUser").innerHTML = userOptions;
    document.getElementById("bgtUserSelect").innerHTML = userOptions;
    document.getElementById("editUser").innerHTML = userOptions;

    const months = getAvailableMonths();
    const monthOptions = months
      .map((m) => `<option value="${m}">${monthLabel(m)}</option>`)
      .join("");

    document.getElementById("globalMonthFilter").innerHTML =
      `<option value="ALL">All Months (${months[0]?.slice(0, 4) || "2025"})</option>${monthOptions}`;
    document.getElementById("bgtMonthSelect").innerHTML = monthOptions;
    document.getElementById("bgtViewMonth").innerHTML = monthOptions;
    document.getElementById("bgtMonthSelect").value = state.budgetViewMonth;
    document.getElementById("bgtViewMonth").value = state.budgetViewMonth;

    // Categories by type
    const incomeCats = state.categories.filter((c) => c.transaction_type === "Income");
    const expenseCats = state.categories.filter((c) => c.transaction_type === "Expense");

    document.getElementById("incCategory").innerHTML = incomeCats
      .map((c) => `<option value="${escapeHtml(c.category_name)}">${escapeHtml(c.category_name)}</option>`)
      .join("");

    document.getElementById("expCategory").innerHTML = expenseCats
      .map((c) => `<option value="${escapeHtml(c.category_name)}">${escapeHtml(c.category_name)}</option>`)
      .join("");

    document.getElementById("bgtCategorySelect").innerHTML = expenseCats
      .map((c) => `<option value="${c.category_id}">${escapeHtml(c.category_name)}</option>`)
      .join("");

    document.getElementById("txnCategoryFilter").innerHTML =
      `<option value="ALL">All Categories</option>` +
      state.categories
        .map((c) => `<option value="${escapeHtml(c.category_name)}">${escapeHtml(c.category_name)}</option>`)
        .join("");

    // Default dates to 2025-12-20 or today if within range
    const defaultDate = "2025-12-20";
    document.getElementById("incDate").value = defaultDate;
    document.getElementById("expDate").value = defaultDate;

    // Restore global filter selection values
    document.getElementById("globalUserFilter").value = state.globalUser;
    document.getElementById("globalMonthFilter").value = state.globalMonth;
  }

  function populateModalCategories(txnType, selectedName = "") {
    const filtered = state.categories.filter((c) => c.transaction_type === txnType);
    const sel = document.getElementById("editCategory");
    sel.innerHTML = filtered
      .map((c) => `<option value="${escapeHtml(c.category_name)}">${escapeHtml(c.category_name)}</option>`)
      .join("");
    if (selectedName && filtered.some((c) => c.category_name === selectedName)) {
      sel.value = selectedName;
    }
  }

  // --------------------------------------------------------------------------
  // Render View 1: Dashboard KPIs, Charts, Insights & Recent Table
  // --------------------------------------------------------------------------
  function renderDashboard() {
    const txns = getGlobalFilteredTxns();
    const bgts = getGlobalFilteredBudgets();

    const incTxns = txns.filter((t) => t.transaction_type === "Income");
    const expTxns = txns.filter((t) => t.transaction_type === "Expense");

    const totalIncome = incTxns.reduce((s, t) => s + Number(t.amount), 0);
    const totalExpenses = expTxns.reduce((s, t) => s + Number(t.amount), 0);
    const totalSavings = totalIncome - totalExpenses;
    const savingsPct = totalIncome > 0 ? (totalSavings / totalIncome) * 100 : 0;

    const totalBudget = bgts.reduce((s, b) => s + Number(b.budget_amount), 0);
    const remainingBudget = totalBudget - totalExpenses;
    const utilPct = totalBudget > 0 ? (totalExpenses / totalBudget) * 100 : 0;

    // KPI Cards
    document.getElementById("kpiTotalIncome").textContent = formatINR(totalIncome);
    document.getElementById("kpiIncomeMeta").textContent =
      `${incTxns.length} income transaction${incTxns.length === 1 ? "" : "s"}`;

    document.getElementById("kpiTotalExpenses").textContent = formatINR(totalExpenses);
    document.getElementById("kpiExpenseMeta").textContent =
      `${expTxns.length} expense transaction${expTxns.length === 1 ? "" : "s"}`;

    const savEl = document.getElementById("kpiTotalSavings");
    savEl.textContent = formatINR(totalSavings);
    savEl.style.color = totalSavings >= 0 ? "#0f172a" : "#dc2626";
    document.getElementById("kpiSavingsMeta").textContent =
      `Savings rate: ${savingsPct.toFixed(1)}% of income`;

    const remEl = document.getElementById("kpiRemainingBudget");
    remEl.textContent = formatINR(remainingBudget);
    remEl.style.color = remainingBudget >= 0 ? "#0f172a" : "#dc2626";
    document.getElementById("kpiBudgetMeta").textContent =
      `Utilization: ${utilPct.toFixed(1)}% of ${formatINR(totalBudget)}`;

    const bar = document.getElementById("kpiBudgetBar");
    bar.style.width = `${Math.min(100, Math.max(0, utilPct)).toFixed(1)}%`;
    bar.style.background = utilPct > 100 ? "#dc2626" : utilPct >= 85 ? "#d97706" : "#4338ca";

    renderCharts(txns, expTxns);
    renderInsights(incTxns, expTxns, totalIncome, totalExpenses, totalSavings, savingsPct, totalBudget);
    renderRecentTransactions(txns);
  }

  function renderCharts(txns, expTxns) {
    if (typeof Chart === "undefined") return;

    // Use user-filtered (all months) for trend charts when a single month isn't forcing 1 bar
    const trendTxns = state.transactions.filter(
      (t) => state.globalUser === "ALL" || t.user_id === state.globalUser
    );
    const trendBudgets = state.budgets.filter(
      (b) => state.globalUser === "ALL" || b.user_id === state.globalUser
    );
    const months = getAvailableMonths();

    const monthlyIncome = months.map((m) =>
      trendTxns
        .filter((t) => t.transaction_type === "Income" && t.transaction_date.startsWith(m))
        .reduce((s, t) => s + Number(t.amount), 0)
    );
    const monthlyExpense = months.map((m) =>
      trendTxns
        .filter((t) => t.transaction_type === "Expense" && t.transaction_date.startsWith(m))
        .reduce((s, t) => s + Number(t.amount), 0)
    );
    const monthlyBudget = months.map((m) =>
      trendBudgets
        .filter((b) => b.year_month === m)
        .reduce((s, b) => s + Number(b.budget_amount), 0)
    );
    const monthlySavings = months.map((_, i) => monthlyIncome[i] - monthlyExpense[i]);
    const labels = months.map(shortMonth);

    // Common font defaults
    Chart.defaults.font.family = "Inter, sans-serif";
    Chart.defaults.color = "#475569";

    const axisTickINR = (v) => {
      if (Math.abs(v) >= 100000) return `₹${(v / 100000).toFixed(1)}L`;
      if (Math.abs(v) >= 1000) return `₹${(v / 1000).toFixed(0)}k`;
      return `₹${v}`;
    };

    const tooltipINR = {
      callbacks: {
        label: (ctx) => `${ctx.dataset.label || ctx.label}: ${formatINRExact(ctx.parsed.y ?? ctx.parsed)}`,
      },
    };

    // Destroy previous instances before re-rendering
    Object.keys(state.charts).forEach((k) => {
      if (state.charts[k]) {
        state.charts[k].destroy();
        state.charts[k] = null;
      }
    });

    // 1. Income vs Expense (Grouped Bar)
    state.charts.incomeExpense = new Chart(document.getElementById("incomeExpenseChart"), {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Income",
            data: monthlyIncome,
            backgroundColor: "rgba(5, 150, 105, 0.85)",
            borderRadius: 5,
          },
          {
            label: "Expenses",
            data: monthlyExpense,
            backgroundColor: "rgba(220, 38, 38, 0.80)",
            borderRadius: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { position: "top", align: "end" },
          tooltip: tooltipINR,
        },
        scales: {
          y: { beginAtZero: true, ticks: { callback: axisTickINR }, grid: { color: "#f1f5f9" } },
          x: { grid: { display: false } },
        },
      },
    });

    // 2. Category-wise Expense Pie / Doughnut (uses active global filter incl. month!)
    const catTotals = {};
    expTxns.forEach((t) => {
      catTotals[t.category_name] = (catTotals[t.category_name] || 0) + Number(t.amount);
    });
    const catSorted = Object.entries(catTotals).sort((a, b) => b[1] - a[1]);
    const palette = [
      "#2563eb", "#0f766e", "#d97706", "#dc2626", "#7c3aed",
      "#0284c7", "#db2777", "#65a30d", "#475569", "#ea580c",
    ];

    state.charts.categoryPie = new Chart(document.getElementById("categoryPieChart"), {
      type: "doughnut",
      data: {
        labels: catSorted.length ? catSorted.map((x) => x[0]) : ["No Expenses"],
        datasets: [
          {
            data: catSorted.length ? catSorted.map((x) => x[1]) : [1],
            backgroundColor: catSorted.length ? palette.slice(0, catSorted.length) : ["#e2e8f0"],
            borderWidth: 2,
            borderColor: "#ffffff",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "58%",
        plugins: {
          legend: {
            position: "right",
            labels: { boxWidth: 11, font: { size: 11.5 }, padding: 10 },
          },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                if (!catSorted.length) return "No expense records";
                const total = catSorted.reduce((s, x) => s + x[1], 0);
                const pct = total ? ((ctx.parsed / total) * 100).toFixed(1) : "0.0";
                return `${ctx.label}: ${formatINR(ctx.parsed)} (${pct}%)`;
              },
            },
          },
        },
      },
    });

    // 3. Monthly Spending Trend vs Budget Ceiling (Line)
    state.charts.spendingTrend = new Chart(document.getElementById("spendingTrendChart"), {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Actual Spending",
            data: monthlyExpense,
            borderColor: "#dc2626",
            backgroundColor: "rgba(220, 38, 38, 0.10)",
            fill: true,
            tension: 0.34,
            borderWidth: 2.4,
            pointRadius: 3.5,
          },
          {
            label: "Monthly Budget",
            data: monthlyBudget,
            borderColor: "#4338ca",
            borderDash: [6, 4],
            fill: false,
            tension: 0.2,
            borderWidth: 2,
            pointRadius: 2.5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { position: "top", align: "end" },
          tooltip: tooltipINR,
        },
        scales: {
          y: { beginAtZero: true, ticks: { callback: axisTickINR }, grid: { color: "#f1f5f9" } },
          x: { grid: { display: false } },
        },
      },
    });

    // 4. Monthly Savings Trend (Line)
    state.charts.savingsTrend = new Chart(document.getElementById("savingsTrendChart"), {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Net Savings",
            data: monthlySavings,
            borderColor: "#2563eb",
            backgroundColor: "rgba(37, 99, 235, 0.11)",
            fill: true,
            tension: 0.34,
            borderWidth: 2.5,
            pointRadius: 3.5,
            pointBackgroundColor: monthlySavings.map((v) => (v >= 0 ? "#2563eb" : "#dc2626")),
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "top", align: "end" },
          tooltip: tooltipINR,
        },
        scales: {
          y: { ticks: { callback: axisTickINR }, grid: { color: "#f1f5f9" } },
          x: { grid: { display: false } },
        },
      },
    });
  }

  function renderInsights(incTxns, expTxns, totalIncome, totalExpenses, totalSavings, savingsPct, totalBudget) {
    const container = document.getElementById("dashboardInsights");
    if (!expTxns.length && !incTxns.length) {
      container.innerHTML = `<div class="empty-state">No transactions found for the selected filters.</div>`;
      return;
    }

    const catTotals = {};
    let discSpend = 0;
    expTxns.forEach((t) => {
      catTotals[t.category_name] = (catTotals[t.category_name] || 0) + Number(t.amount);
      if (t.is_essential === "N") discSpend += Number(t.amount);
    });
    const topCat = Object.entries(catTotals).sort((a, b) => b[1] - a[1])[0];
    const discPct = totalExpenses > 0 ? (discSpend / totalExpenses) * 100 : 0;
    const highestTxn = expTxns.reduce((max, t) => (!max || Number(t.amount) > Number(max.amount) ? t : max), null);

    const insights = [
      topCat
        ? {
            icon: "★",
            title: `Top Spending Category: ${topCat[0]}`,
            desc: `${formatINR(topCat[1])} (${totalExpenses ? ((topCat[1] / totalExpenses) * 100).toFixed(1) : 0}% of filtered expenses).`,
          }
        : null,
      {
        icon: savingsPct >= 20 ? "✓" : "!",
        title: `Savings Health: ${savingsPct.toFixed(1)}%`,
        desc:
          savingsPct >= 20
            ? `Strong performance (${formatINR(totalSavings)} saved) — above the 20% benchmark.`
            : `Below the 20% personal finance guideline. Consider trimming discretionary spends.`,
      },
      {
        icon: "◔",
        title: `Discretionary Spending: ${discPct.toFixed(1)}%`,
        desc: `${formatINR(discSpend)} spent on non-essential wants. Cutting 15% saves ${formatINR(discSpend * 0.15)}.`,
      },
      highestTxn
        ? {
            icon: "▲",
            title: `Largest Expense: ${formatINR(highestTxn.amount)}`,
            desc: `${highestTxn.description} (${highestTxn.category_name}, ${highestTxn.transaction_date}).`,
          }
        : null,
      totalBudget > 0
        ? {
            icon: totalExpenses > totalBudget ? "⚠" : "◎",
            title: `Budget Utilization: ${((totalExpenses / totalBudget) * 100).toFixed(1)}%`,
            desc:
              totalExpenses > totalBudget
                ? `Over budget by ${formatINR(totalExpenses - totalBudget)}. Review Monthly Budget tab.`
                : `${formatINR(totalBudget - totalExpenses)} remaining within allocated budget.`,
          }
        : null,
    ].filter(Boolean);

    container.innerHTML = insights
      .map(
        (item) => `
      <div class="insight-item">
        <div class="insight-icon" aria-hidden="true">${item.icon}</div>
        <div>
          <div class="insight-title">${escapeHtml(item.title)}</div>
          <div class="insight-desc">${escapeHtml(item.desc)}</div>
        </div>
      </div>`
      )
      .join("");
  }

  function renderRecentTransactions(txns) {
    const tbody = document.getElementById("recentTxnBody");
    const recent = [...txns]
      .sort((a, b) => b.transaction_date.localeCompare(a.transaction_date) || b.transaction_id.localeCompare(a.transaction_id))
      .slice(0, 6);

    if (!recent.length) {
      tbody.innerHTML = `<tr><td colspan="4" class="empty-state">No recent entries</td></tr>`;
      return;
    }

    tbody.innerHTML = recent
      .map(
        (t) => `
      <tr>
        <td class="mono">${escapeHtml(t.transaction_date)}</td>
        <td>${escapeHtml(t.description)}</td>
        <td><span class="badge ${t.transaction_type === "Income" ? "badge-income" : "badge-essential"}">${escapeHtml(t.category_name)}</span></td>
        <td class="text-right ${t.transaction_type === "Income" ? "amt-income" : "amt-expense"}">
          ${t.transaction_type === "Income" ? "+" : "-"}${formatINR(t.amount)}
        </td>
      </tr>`
      )
      .join("");
  }

  // --------------------------------------------------------------------------
  // Render View 3: Full Transaction Table with Search, Filter, Sort, Pagination
  // --------------------------------------------------------------------------
  function getFilteredSortedTransactions() {
    const f = state.txnFilters;
    const q = f.search.trim().toLowerCase();

    const rows = getGlobalFilteredTxns().filter((t) => {
      if (f.type !== "ALL" && t.transaction_type !== f.type) return false;
      if (f.category !== "ALL" && t.category_name !== f.category) return false;
      if (f.payment !== "ALL" && t.payment_method !== f.payment) return false;
      if (q) {
        const hay = `${t.transaction_id} ${t.description} ${t.category_name} ${getUserName(t.user_id)} ${t.payment_method}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    rows.sort((a, b) => {
      switch (f.sort) {
        case "date_asc":
          return a.transaction_date.localeCompare(b.transaction_date) || a.transaction_id.localeCompare(b.transaction_id);
        case "amount_desc":
          return Number(b.amount) - Number(a.amount);
        case "amount_asc":
          return Number(a.amount) - Number(b.amount);
        default:
          return b.transaction_date.localeCompare(a.transaction_date) || b.transaction_id.localeCompare(a.transaction_id);
      }
    });
    return rows;
  }

  function renderTransactionsTable() {
    const rows = getFilteredSortedTransactions();
    const total = rows.length;
    const totalPages = Math.max(1, Math.ceil(total / CONFIG.PAGE_SIZE));
    if (state.currentPage > totalPages) state.currentPage = totalPages;

    const start = (state.currentPage - 1) * CONFIG.PAGE_SIZE;
    const pageRows = rows.slice(start, start + CONFIG.PAGE_SIZE);

    document.getElementById("filteredCountLabel").textContent = `${total} record${total === 1 ? "" : "s"}`;
    document.getElementById("paginationInfo").textContent = total
      ? `Showing ${start + 1}–${Math.min(start + CONFIG.PAGE_SIZE, total)} of ${total}`
      : "Showing 0 of 0";
    document.getElementById("pageIndicator").textContent = `Page ${state.currentPage} / ${totalPages}`;
    document.getElementById("prevPageBtn").disabled = state.currentPage <= 1;
    document.getElementById("nextPageBtn").disabled = state.currentPage >= totalPages;

    const tbody = document.getElementById("txnTableBody");
    if (!pageRows.length) {
      tbody.innerHTML = `<tr><td colspan="9" class="empty-state">No matching transactions found. Try clearing filters.</td></tr>`;
      return;
    }

    tbody.innerHTML = pageRows
      .map(
        (t) => `
      <tr>
        <td class="mono">${escapeHtml(t.transaction_id)}</td>
        <td class="mono">${escapeHtml(t.transaction_date)}</td>
        <td>${escapeHtml(getUserName(t.user_id).split(" ")[0])}</td>
        <td>${escapeHtml(t.description)}</td>
        <td>${escapeHtml(t.category_name)}</td>
        <td><span class="badge ${t.transaction_type === "Income" ? "badge-income" : "badge-expense"}">${escapeHtml(t.transaction_type)}</span></td>
        <td>${escapeHtml(t.payment_method)}</td>
        <td class="text-right ${t.transaction_type === "Income" ? "amt-income" : "amt-expense"}">
          ${t.transaction_type === "Income" ? "+" : "-"}${formatINRExact(t.amount)}
        </td>
        <td class="text-center">
          <div class="action-btns">
            <button class="action-btn" data-edit="${escapeHtml(t.transaction_id)}">Edit</button>
            <button class="action-btn del" data-delete="${escapeHtml(t.transaction_id)}">Delete</button>
          </div>
        </td>
      </tr>`
      )
      .join("");
  }

  // --------------------------------------------------------------------------
  // Render View 4: Monthly Budget Panel
  // --------------------------------------------------------------------------
  function renderBudgetView() {
    const ym = state.globalMonth !== "ALL" ? state.globalMonth : state.budgetViewMonth;
    state.budgetViewMonth = ym;
    document.getElementById("bgtViewMonth").value = ym;

    const monthBudgets = state.budgets.filter((b) => {
      if (b.year_month !== ym) return false;
      if (state.globalUser !== "ALL" && b.user_id !== state.globalUser) return false;
      return true;
    });
    const monthExpenses = state.transactions.filter((t) => {
      if (t.transaction_type !== "Expense") return false;
      if (!t.transaction_date.startsWith(ym)) return false;
      if (state.globalUser !== "ALL" && t.user_id !== state.globalUser) return false;
      return true;
    });

    const totalBgt = monthBudgets.reduce((s, b) => s + Number(b.budget_amount), 0);
    const totalAct = monthExpenses.reduce((s, t) => s + Number(t.amount), 0);
    const remaining = totalBgt - totalAct;
    const utilPct = totalBgt > 0 ? (totalAct / totalBgt) * 100 : 0;

    document.getElementById("bgtSelectedMonth").textContent = monthLabel(ym);
    document.getElementById("bgtTotalAllocated").textContent = formatINR(totalBgt);
    document.getElementById("bgtTotalActual").textContent = formatINR(totalAct);
    const remEl = document.getElementById("bgtRemaining");
    remEl.textContent = formatINR(remaining);
    remEl.style.color = remaining >= 0 ? "#059669" : "#dc2626";
    document.getElementById("bgtUtilizationPct").textContent = `${utilPct.toFixed(1)}%`;

    const expenseCats = state.categories.filter((c) => c.transaction_type === "Expense");
    const listEl = document.getElementById("budgetBarsList");

    listEl.innerHTML = expenseCats
      .map((cat) => {
        const allocated = monthBudgets
          .filter((b) => b.category_id === cat.category_id)
          .reduce((s, b) => s + Number(b.budget_amount), 0);
        const spent = monthExpenses
          .filter((t) => t.category_id === cat.category_id || t.category_name === cat.category_name)
          .reduce((s, t) => s + Number(t.amount), 0);
        const pct = allocated > 0 ? (spent / allocated) * 100 : spent > 0 ? 100 : 0;
        const diff = allocated - spent;

        const statusClass = pct > 100 ? "over" : pct >= 85 ? "warn" : "ok";
        const statusLabel = pct > 100 ? "Over Budget" : pct >= 85 ? "Near Limit" : "Within Budget";

        return `
        <div class="budget-row">
          <div class="budget-row-top">
            <div class="budget-cat-name">
              <span>${escapeHtml(cat.category_name)}</span>
              <span class="badge badge-${statusClass}">${statusLabel}</span>
            </div>
            <div class="budget-numbers">${formatINR(spent)} / ${formatINR(allocated)} (${pct.toFixed(1)}%)</div>
          </div>
          <div class="progress-track">
            <div class="progress-fill fill-${statusClass}" style="width:${Math.min(100, pct).toFixed(1)}%"></div>
          </div>
          <div class="budget-row-foot">
            <span>${cat.is_essential === "Y" ? "Essential" : "Discretionary"}</span>
            <span>${diff >= 0 ? `${formatINR(diff)} remaining` : `Exceeded by ${formatINR(Math.abs(diff))}`}</span>
          </div>
        </div>`;
      })
      .join("");
  }

  // --------------------------------------------------------------------------
  // Render View 5: Category-Wise Expense Cards
  // --------------------------------------------------------------------------
  function renderCategoriesView() {
    const expTxns = getGlobalFilteredTxns().filter((t) => t.transaction_type === "Expense");
    const bgts = getGlobalFilteredBudgets();
    const totalExp = expTxns.reduce((s, t) => s + Number(t.amount), 0);

    const expenseCats = state.categories.filter((c) => {
      if (c.transaction_type !== "Expense") return false;
      if (state.categoryEssentialFilter !== "ALL" && c.is_essential !== state.categoryEssentialFilter) {
        return false;
      }
      return true;
    });

    const cards = expenseCats
      .map((cat) => {
        const items = expTxns.filter(
          (t) => t.category_id === cat.category_id || t.category_name === cat.category_name
        );
        const spent = items.reduce((s, t) => s + Number(t.amount), 0);
        const allocated = bgts
          .filter((b) => b.category_id === cat.category_id)
          .reduce((s, b) => s + Number(b.budget_amount), 0);
        const share = totalExp > 0 ? (spent / totalExp) * 100 : 0;
        const util = allocated > 0 ? (spent / allocated) * 100 : 0;
        const avg = items.length ? spent / items.length : 0;
        return { cat, items, spent, allocated, share, util, avg };
      })
      .sort((a, b) => b.spent - a.spent);

    document.getElementById("categoryCardsGrid").innerHTML = cards
      .map(({ cat, items, spent, allocated, share, util, avg }) => {
        const fill = util > 100 ? "over" : util >= 85 ? "warn" : "ok";
        return `
        <article class="cat-card">
          <div class="cat-card-top">
            <div>
              <div class="cat-card-name">${escapeHtml(cat.category_name)}</div>
              <div class="muted">${escapeHtml(cat.description)}</div>
            </div>
            <span class="badge ${cat.is_essential === "Y" ? "badge-essential" : "badge-disc"}">
              ${cat.is_essential === "Y" ? "Essential" : "Discretionary"}
            </span>
          </div>
          <div class="cat-card-amt">${formatINR(spent)}</div>
          <div class="muted">${share.toFixed(1)}% of total expenses • Budget: ${formatINR(allocated)}</div>
          <div class="progress-track">
            <div class="progress-fill fill-${fill}" style="width:${Math.min(100, util).toFixed(1)}%"></div>
          </div>
          <div class="cat-stats-row">
            <span>${items.length} transaction${items.length === 1 ? "" : "s"}</span>
            <span>Avg: ${formatINR(avg)}</span>
            <span>${util.toFixed(1)}% used</span>
          </div>
        </article>`;
      })
      .join("");
  }

  // --------------------------------------------------------------------------
  // Unified Render
  // --------------------------------------------------------------------------
  function renderAll() {
    document.getElementById("txnCountBadge").textContent = state.transactions.length;
    renderDashboard();
    renderTransactionsTable();
    renderBudgetView();
    renderCategoriesView();
  }

  // --------------------------------------------------------------------------
  // Navigation
  // --------------------------------------------------------------------------
  const VIEW_META = {
    dashboard: ["Financial Overview", "Track daily income, expenses, savings, and monthly budgets (INR)"],
    add: ["Add Income & Expense", "Record new daily transactions with instant validation"],
    transactions: ["Transaction History", "Search, filter, sort, edit, or remove any transaction"],
    budget: ["Monthly Budget Planner", "Configure category spending limits and monitor overspending"],
    categories: ["Category Tracking", "Compare essential vs. discretionary spending across categories"],
  };

  function switchView(viewName) {
    state.activeView = viewName;
    document.querySelectorAll(".view-section").forEach((s) => s.classList.remove("active"));
    document.getElementById(`view-${viewName}`).classList.add("active");

    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });

    const [title, sub] = VIEW_META[viewName] || VIEW_META.dashboard;
    document.getElementById("pageTitle").textContent = title;
    document.getElementById("pageSubtitle").textContent = sub;

    // Close mobile sidebar
    document.getElementById("sidebar").classList.remove("open");
    document.getElementById("sidebarBackdrop").classList.remove("open");

    if (viewName === "dashboard") renderDashboard();
  }

  // --------------------------------------------------------------------------
  // CRUD Operations
  // --------------------------------------------------------------------------
  function addTransaction({ user_id, transaction_date, description, category_name, transaction_type, amount, payment_method }) {
    const numAmt = Number(amount);
    if (!transaction_date || !description.trim() || Number.isNaN(numAmt) || numAmt <= 0 || numAmt > 500000) {
      showToast("Please enter a valid description, date, and amount (₹1 – ₹5,00,000).", "error");
      return false;
    }
    const cat = getCategory(category_name);
    const newTxn = {
      transaction_id: nextTxnId(),
      user_id,
      transaction_date,
      description: description.trim(),
      category_id: cat ? cat.category_id : "",
      category_name,
      transaction_type,
      amount: Math.round(numAmt * 100) / 100,
      payment_method,
      is_essential: cat ? cat.is_essential : "N",
    };
    state.transactions.push(newTxn);
    DataService.saveTransactions();
    renderAll();
    showToast(`${transaction_type} of ${formatINR(newTxn.amount)} recorded (${newTxn.transaction_id}).`, "success");
    return true;
  }

  function openEditModal(txnId) {
    const t = state.transactions.find((x) => x.transaction_id === txnId);
    if (!t) return;
    state.modalMode = "edit";
    document.getElementById("modalTitle").textContent = `Edit Transaction (${t.transaction_id})`;
    document.getElementById("saveModalBtn").textContent = "Save Changes";
    document.getElementById("editTxnId").value = t.transaction_id;
    document.getElementById("editUser").value = t.user_id;
    document.getElementById("editType").value = t.transaction_type;
    document.getElementById("editDate").value = t.transaction_date;
    document.getElementById("editAmount").value = t.amount;
    document.getElementById("editDesc").value = t.description;
    document.getElementById("editPayment").value = t.payment_method;
    populateModalCategories(t.transaction_type, t.category_name);
    document.getElementById("editModal").classList.add("open");
    document.getElementById("editModal").setAttribute("aria-hidden", "false");
  }

  function openQuickAddModal() {
    state.modalMode = "quick_add";
    document.getElementById("modalTitle").textContent = "Quick Add Transaction";
    document.getElementById("saveModalBtn").textContent = "Add Transaction";
    document.getElementById("editTxnId").value = "";
    document.getElementById("editUser").value = state.globalUser !== "ALL" ? state.globalUser : (state.users[0]?.user_id || "USR001");
    document.getElementById("editType").value = "Expense";
    document.getElementById("editDate").value = "2025-12-20";
    document.getElementById("editAmount").value = "";
    document.getElementById("editDesc").value = "";
    document.getElementById("editPayment").value = "UPI";
    populateModalCategories("Expense");
    document.getElementById("editModal").classList.add("open");
    document.getElementById("editModal").setAttribute("aria-hidden", "false");
  }

  function closeModal() {
    document.getElementById("editModal").classList.remove("open");
    document.getElementById("editModal").setAttribute("aria-hidden", "true");
  }

  function deleteTransaction(txnId) {
    const t = state.transactions.find((x) => x.transaction_id === txnId);
    if (!t) return;
    const ok = window.confirm(`Delete ${t.transaction_type} "${t.description}" (${formatINR(t.amount)})?`);
    if (!ok) return;
    state.transactions = state.transactions.filter((x) => x.transaction_id !== txnId);
    DataService.saveTransactions();
    renderAll();
    showToast(`Deleted transaction ${txnId}.`, "success");
  }

  // Export CSV matching cleaned_transactions.csv column schema
  function exportCleanedCsv() {
    const headers = [
      "transaction_id", "user_id", "transaction_date", "description",
      "category_id", "category_name", "transaction_type", "amount",
      "payment_method", "is_essential",
    ];
    const esc = (v) => {
      const s = String(v ?? "");
      return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
    };
    const lines = [
      headers.join(","),
      ...state.transactions.map((t) => headers.map((h) => esc(t[h])).join(",")),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "transactions_export.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast(`Exported ${state.transactions.length} transactions to CSV.`, "success");
  }

  // --------------------------------------------------------------------------
  // Event Binding
  // --------------------------------------------------------------------------
  function bindEvents() {
    // Sidebar nav
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.dataset.view));
    });
    document.getElementById("viewAllTxnBtn").addEventListener("click", () => switchView("transactions"));

    // Mobile drawer
    const openSidebar = () => {
      document.getElementById("sidebar").classList.add("open");
      document.getElementById("sidebarBackdrop").classList.add("open");
    };
    const closeSidebar = () => {
      document.getElementById("sidebar").classList.remove("open");
      document.getElementById("sidebarBackdrop").classList.remove("open");
    };
    document.getElementById("openSidebarBtn").addEventListener("click", openSidebar);
    document.getElementById("closeSidebarBtn").addEventListener("click", closeSidebar);
    document.getElementById("sidebarBackdrop").addEventListener("click", closeSidebar);

    // Global filters
    document.getElementById("globalUserFilter").addEventListener("change", (e) => {
      state.globalUser = e.target.value;
      state.currentPage = 1;
      renderAll();
    });
    document.getElementById("globalMonthFilter").addEventListener("change", (e) => {
      state.globalMonth = e.target.value;
      if (state.globalMonth !== "ALL") state.budgetViewMonth = state.globalMonth;
      state.currentPage = 1;
      renderAll();
    });

    // Quick Add / Modal
    document.getElementById("quickAddBtn").addEventListener("click", openQuickAddModal);
    document.getElementById("closeModalBtn").addEventListener("click", closeModal);
    document.getElementById("cancelModalBtn").addEventListener("click", closeModal);
    document.getElementById("editModal").addEventListener("click", (e) => {
      if (e.target.id === "editModal") closeModal();
    });
    document.getElementById("editType").addEventListener("change", (e) => {
      populateModalCategories(e.target.value);
    });
    document.getElementById("editTxnForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const payload = {
        user_id: document.getElementById("editUser").value,
        transaction_type: document.getElementById("editType").value,
        transaction_date: document.getElementById("editDate").value,
        amount: Number(document.getElementById("editAmount").value),
        description: document.getElementById("editDesc").value.trim(),
        category_name: document.getElementById("editCategory").value,
        payment_method: document.getElementById("editPayment").value,
      };
      if (state.modalMode === "quick_add") {
        if (addTransaction(payload)) {
          populateSelects();
          closeModal();
        }
      } else {
        const id = document.getElementById("editTxnId").value;
        const idx = state.transactions.findIndex((t) => t.transaction_id === id);
        if (idx >= 0) {
          const cat = getCategory(payload.category_name);
          state.transactions[idx] = {
            ...state.transactions[idx],
            ...payload,
            category_id: cat ? cat.category_id : "",
            is_essential: cat ? cat.is_essential : "N",
          };
          DataService.saveTransactions();
          renderAll();
          closeModal();
          showToast(`Updated transaction ${id}.`, "success");
        }
      }
    });

    // Add Income Form
    document.getElementById("addIncomeForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const ok = addTransaction({
        user_id: document.getElementById("incUser").value,
        transaction_date: document.getElementById("incDate").value,
        description: document.getElementById("incDesc").value,
        category_name: document.getElementById("incCategory").value,
        transaction_type: "Income",
        amount: document.getElementById("incAmount").value,
        payment_method: document.getElementById("incPayment").value,
      });
      if (ok) {
        document.getElementById("incDesc").value = "";
        document.getElementById("incAmount").value = "";
      }
    });

    // Add Expense Form
    document.getElementById("addExpenseForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const ok = addTransaction({
        user_id: document.getElementById("expUser").value,
        transaction_date: document.getElementById("expDate").value,
        description: document.getElementById("expDesc").value,
        category_name: document.getElementById("expCategory").value,
        transaction_type: "Expense",
        amount: document.getElementById("expAmount").value,
        payment_method: document.getElementById("expPayment").value,
      });
      if (ok) {
        document.getElementById("expDesc").value = "";
        document.getElementById("expAmount").value = "";
      }
    });

    // Table filters
    document.getElementById("txnSearchInput").addEventListener("input", (e) => {
      state.txnFilters.search = e.target.value;
      state.currentPage = 1;
      renderTransactionsTable();
    });
    document.getElementById("txnTypeFilter").addEventListener("change", (e) => {
      state.txnFilters.type = e.target.value;
      state.currentPage = 1;
      renderTransactionsTable();
    });
    document.getElementById("txnCategoryFilter").addEventListener("change", (e) => {
      state.txnFilters.category = e.target.value;
      state.currentPage = 1;
      renderTransactionsTable();
    });
    document.getElementById("txnPaymentFilter").addEventListener("change", (e) => {
      state.txnFilters.payment = e.target.value;
      state.currentPage = 1;
      renderTransactionsTable();
    });
    document.getElementById("txnSortSelect").addEventListener("change", (e) => {
      state.txnFilters.sort = e.target.value;
      renderTransactionsTable();
    });
    document.getElementById("clearFiltersBtn").addEventListener("click", () => {
      state.txnFilters = { search: "", type: "ALL", category: "ALL", payment: "ALL", sort: "date_desc" };
      document.getElementById("txnSearchInput").value = "";
      document.getElementById("txnTypeFilter").value = "ALL";
      document.getElementById("txnCategoryFilter").value = "ALL";
      document.getElementById("txnPaymentFilter").value = "ALL";
      document.getElementById("txnSortSelect").value = "date_desc";
      state.currentPage = 1;
      renderTransactionsTable();
    });

    // Table Edit / Delete delegation
    document.getElementById("txnTableBody").addEventListener("click", (e) => {
      const editBtn = e.target.closest("[data-edit]");
      const delBtn = e.target.closest("[data-delete]");
      if (editBtn) openEditModal(editBtn.dataset.edit);
      if (delBtn) deleteTransaction(delBtn.dataset.delete);
    });

    // Pagination
    document.getElementById("prevPageBtn").addEventListener("click", () => {
      if (state.currentPage > 1) {
        state.currentPage--;
        renderTransactionsTable();
      }
    });
    document.getElementById("nextPageBtn").addEventListener("click", () => {
      state.currentPage++;
      renderTransactionsTable();
    });

    // Budget Form
    document.getElementById("bgtViewMonth").addEventListener("change", (e) => {
      state.budgetViewMonth = e.target.value;
      if (state.globalMonth !== "ALL") {
        state.globalMonth = e.target.value;
        document.getElementById("globalMonthFilter").value = state.globalMonth;
      }
      renderBudgetView();
    });

    document.getElementById("budgetForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const userId = document.getElementById("bgtUserSelect").value;
      const month = document.getElementById("bgtMonthSelect").value;
      const catId = document.getElementById("bgtCategorySelect").value;
      const amt = Number(document.getElementById("bgtAmountInput").value);
      const applyAll = document.getElementById("bgtApplyAllMonths").checked;

      if (Number.isNaN(amt) || amt <= 0) {
        showToast("Enter a valid positive budget amount.", "error");
        return;
      }

      const targetMonths = applyAll ? CONFIG.MONTHS_2025 : [month];
      targetMonths.forEach((ym) => {
        const [yr, mo] = ym.split("-").map(Number);
        const existing = state.budgets.find(
          (b) => b.user_id === userId && b.category_id === catId && b.year_month === ym
        );
        if (existing) {
          existing.budget_amount = amt;
          existing.notes = "Updated via web dashboard";
        } else {
          state.budgets.push({
            budget_id: nextBudgetId(),
            user_id: userId,
            category_id: catId,
            budget_year: yr,
            budget_month: mo,
            year_month: ym,
            budget_amount: amt,
            notes: "Created via web dashboard",
          });
        }
      });

      DataService.saveBudgets();
      state.budgetViewMonth = month;
      renderAll();
      const cat = getCategory(catId);
      showToast(
        `Budget for ${cat?.category_name || catId} set to ${formatINR(amt)}${applyAll ? " (all 12 months)" : ` (${monthLabel(month)})`}.`,
        "success"
      );
      document.getElementById("bgtAmountInput").value = "";
      document.getElementById("bgtApplyAllMonths").checked = false;
    });

    // Category classification toggle
    document.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.categoryEssentialFilter = btn.dataset.ess;
        renderCategoriesView();
      });
    });

    // Export / Reset
    document.getElementById("exportCsvBtn").addEventListener("click", exportCleanedCsv);
    document.getElementById("resetDataBtn").addEventListener("click", () => {
      if (!window.confirm("Reset all transactions and budgets back to the verified 2025 demo dataset?")) return;
      DataService.resetToSeed();
      state.globalUser = "ALL";
      state.globalMonth = "ALL";
      state.currentPage = 1;
      populateSelects();
      renderAll();
      showToast("Demo dataset restored successfully.", "success");
    });
  }

  // --------------------------------------------------------------------------
  // Bootstrap
  // --------------------------------------------------------------------------
  document.addEventListener("DOMContentLoaded", () => {
    DataService.loadAll();
    populateSelects();
    bindEvents();
    renderAll();
  });
})();
