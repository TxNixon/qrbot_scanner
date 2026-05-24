let lastCount = 0;
let currentUser = "";

const FORMAT_BADGE = {
  qr: "bg-emerald-900 text-emerald-300",
  ean13: "bg-orange-950 text-orange-200",
  ean8: "bg-orange-950 text-orange-200",
  code128: "bg-violet-950 text-violet-300",
  code39: "bg-violet-950 text-violet-300",
};

function formatBadgeClass(fmt) {
  return FORMAT_BADGE[fmt] || "bg-blue-700 text-blue-200";
}

function onUserChange() {
  currentUser = document.getElementById("user-filter").value;
  lastCount = -1;
  fetchScans();
}

function fetchScans() {
  const url = currentUser
    ? "/scans?user=" + encodeURIComponent(currentUser)
    : "/scans";
  fetch(url)
    .then((r) => r.json())
    .then((data) => {
      const tbody = document.getElementById("scan-table");
      document.getElementById("total-count").textContent = data.total;
      document.getElementById("user-count").textContent = data.users.length;

      const sel = document.getElementById("user-filter");
      const prev = sel.value;
      sel.innerHTML = '<option value="">Semua User</option>';
      data.users.forEach((u) => {
        const opt = document.createElement("option");
        opt.value = u;
        opt.textContent = u;
        if (u === prev) opt.selected = true;
        sel.appendChild(opt);
      });

      const scans = data.scans;
      if (data.total > 0 && scans.length > 0) {
        const last = scans[scans.length - 1];
        const t = new Date(last.timestamp);
        document.getElementById("last-scan").textContent =
          t.getHours().toString().padStart(2, "0") +
          ":" +
          t.getMinutes().toString().padStart(2, "0") +
          ":" +
          t.getSeconds().toString().padStart(2, "0");
      }

      if (scans.length !== lastCount) {
        if (scans.length > lastCount && lastCount >= 0) {
          const badge = document.getElementById("new-count");
          badge.textContent = "+" + (scans.length - lastCount) + " baru";
          badge.classList.remove("hidden");
          setTimeout(() => badge.classList.add("hidden"), 3000);
        }
        lastCount = scans.length;
        if (scans.length === 0) {
          tbody.innerHTML = `<tr><td colspan="6" class="text-center py-16 text-slate-600">
                    <div class="text-5xl mb-3">📷</div>
                    <p class="text-sm">Belum ada scan.</p>
                </td></tr>`;
          updateSelCount();
          return;
        }
        const rows = [...scans]
          .reverse()
          .map((s, i) => {
            const fmt = (s.format || "unknown").toLowerCase();
            const num = scans.length - i;
            const t = new Date(s.timestamp);
            const timeStr =
              t.toLocaleDateString("id-ID") +
              " " +
              t.toLocaleTimeString("id-ID");
            const safeCode = escHtml(s.code);
            const attrCode = escAttr(s.code);
            const badgeClass = formatBadgeClass(fmt);
            return `<tr class="border-t border-slate-700 hover:bg-slate-700/40 transition-colors">
                    <td class="px-4 py-3">
                        <input type="checkbox" class="row-check w-4 h-4 accent-sky-400 cursor-pointer"
                            data-code="${attrCode}" data-id="${s.id}" onchange="updateSelCount()">
                    </td>
                    <td class="px-4 py-3 text-slate-600 text-xs">${num}</td>
                    <td class="px-4 py-3">
                        <span class="inline-block px-2 py-0.5 rounded-full text-xs font-semibold bg-blue-950 text-blue-300">${escHtml(s.user)}</span>
                    </td>
                    <td class="px-4 py-3 font-mono text-sky-50 text-xs max-w-[260px] break-all">
                        <button class="copy-btn inline-flex items-center gap-1 border border-slate-700 rounded
                            text-slate-500 cursor-pointer px-1.5 py-0.5 text-xs transition-all mr-1
                            hover:bg-slate-700 hover:text-slate-200 hover:border-slate-500"
                            data-code="${attrCode}" onclick="copyCode(this)" title="Copy">
                            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                                <rect x="9" y="9" width="13" height="13" rx="2"/>
                                <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
                            </svg>
                        </button>
                        ${safeCode}
                    </td>
                    <td class="px-4 py-3">
                        <span class="inline-block px-2 py-0.5 rounded-full text-xs font-semibold uppercase ${badgeClass}">${fmt}</span>
                    </td>
                    <td class="px-4 py-3 text-slate-500 text-xs whitespace-nowrap">${timeStr}</td>
                </tr>`;
          })
          .join("");
        tbody.innerHTML = rows;
        document.getElementById("check-all").checked = false;
        updateSelCount();
      }
    });
}

const COPY_ICON = `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`;
const CHECK_ICON = `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>`;

function copyCode(btn) {
  navigator.clipboard.writeText(btn.dataset.code).then(() => {
    btn.classList.add(
      "bg-emerald-900",
      "text-emerald-300",
      "border-emerald-900",
    );
    btn.classList.remove("text-slate-500", "border-slate-700");
    btn.innerHTML = CHECK_ICON;
    setTimeout(() => {
      btn.classList.remove(
        "bg-emerald-900",
        "text-emerald-300",
        "border-emerald-900",
      );
      btn.classList.add("text-slate-500", "border-slate-700");
      btn.innerHTML = COPY_ICON;
    }, 1500);
  });
}

function manualRefresh() {
  const icon = document.getElementById("refresh-icon");
  icon.classList.add("animate-spin");
  lastCount = -1;
  fetchScans();
  setTimeout(() => icon.classList.remove("animate-spin"), 600);
}

function escHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function escAttr(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function toggleAll(cb) {
  document
    .querySelectorAll(".row-check")
    .forEach((c) => (c.checked = cb.checked));
  updateSelCount();
}

function updateSelCount() {
  const checked = document.querySelectorAll(".row-check:checked");
  const allBoxes = document.querySelectorAll(".row-check");
  const btn = document.getElementById("copy-sel-btn");
  const allCb = document.getElementById("check-all");

  document.getElementById("sel-count").textContent = checked.length;
  btn.classList.toggle("hidden", checked.length === 0);

  if (allCb)
    allCb.checked = allBoxes.length > 0 && checked.length === allBoxes.length;
}

function copySelected() {
  const checked = document.querySelectorAll(".row-check:checked");
  if (!checked.length) return;
  const codes = Array.from(checked)
    .map((c) => c.dataset.code)
    .join("\n");
  navigator.clipboard.writeText(codes).then(() => {
    const btn = document.getElementById("copy-sel-btn");
    const prev = btn.innerHTML;
    btn.classList.replace("bg-violet-700", "bg-emerald-900");
    btn.classList.replace("text-violet-100", "text-emerald-300");
    btn.innerHTML = "Tersalin!";
    setTimeout(() => {
      btn.classList.replace("bg-emerald-900", "bg-violet-700");
      btn.classList.replace("text-emerald-300", "text-violet-100");
      btn.innerHTML = prev;
    }, 1500);
  });
}

function clearScans() {
  const checked = document.querySelectorAll(".row-check:checked");
  if (checked.length > 0) {
    if (!confirm("Hapus " + checked.length + " baris yang dipilih?")) return;
    const ids = Array.from(checked)
      .map((c) => c.dataset.id)
      .join(",");
    fetch("/delete", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: "ids=" + ids,
    }).then(() => {
      lastCount = -1;
      fetchScans();
    });
  } else {
    const label = currentUser
      ? 'data scan user "' + currentUser + '"'
      : "semua data scan";
    if (!confirm("Hapus " + label + "?")) return;
    const url = currentUser
      ? "/clear?user=" + encodeURIComponent(currentUser)
      : "/clear";
    fetch(url, { method: "POST" }).then(() => {
      lastCount = -1;
      fetchScans();
    });
  }
}

function exportCSV() {
  const url = currentUser
    ? "/export?user=" + encodeURIComponent(currentUser)
    : "/export";
  window.location = url;
}

fetchScans();
setInterval(fetchScans, 1500);
