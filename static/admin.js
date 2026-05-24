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

function fetchCompanies() {
  fetch("/admin/companies")
    .then((r) => r.json())
    .then((companies) => {
      const tbody = document.getElementById("company-table");
      const countEl = document.getElementById("company-count");
      countEl.textContent = companies.length + " company";

      if (companies.length === 0) {
        tbody.innerHTML =
          '<tr><td colspan="7" class="text-center py-10 text-slate-600 text-sm">Belum ada company.</td></tr>';
        return;
      }

      tbody.innerHTML = companies
        .map(
          (c, i) => `
                <tr class="border-t border-slate-700 hover:bg-slate-700/40 transition-colors">
                    <td class="px-4 py-3 text-slate-500 text-xs">${i + 1}</td>
                    <td class="px-4 py-3 text-slate-200 text-sm font-medium">
                        ${escHtml(c.name)}
                        ${c.is_admin ? '<span class="ml-1.5 text-xs bg-sky-900 text-sky-300 px-1.5 py-0.5 rounded-full">admin</span>' : ""}
                    </td>
                    <td class="px-4 py-3 text-slate-400 text-sm">${escHtml(c.email)}</td>
                    <td class="px-4 py-3 text-slate-400 text-sm font-mono text-xs">${escHtml(c.phone || "—")}</td>
                    <td class="px-4 py-3 font-mono text-xs text-slate-500 max-w-[200px] break-all">${escHtml(c.scan_token)}</td>
                    <td class="px-4 py-3 text-slate-500 text-xs whitespace-nowrap">${new Date(c.created_at).toLocaleDateString("id-ID")}</td>
                    <td class="px-4 py-3">
                        ${
                          c.is_admin
                            ? ""
                            : `
                        <button onclick="deleteCompany(${c.id}, '${escAttr(c.name)}')"
                            class="px-2.5 py-1 rounded-lg bg-red-900/50 text-red-400 text-xs hover:bg-red-800 hover:text-red-200 transition-colors cursor-pointer">
                            Hapus
                        </button>`
                        }
                    </td>
                </tr>
            `,
        )
        .join("");
    });
}

document.getElementById("create-form").addEventListener("submit", function (e) {
  e.preventDefault();
  const name = document.getElementById("inp-name").value.trim();
  const email = document.getElementById("inp-email").value.trim();
  const phone = document.getElementById("inp-phone").value.trim();
  const errEl = document.getElementById("create-error");
  errEl.classList.add("hidden");

  fetch("/admin/companies", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: `name=${encodeURIComponent(name)}&email=${encodeURIComponent(email)}&phone=${encodeURIComponent(phone)}`,
  })
    .then((r) => r.json())
    .then((data) => {
      if (data.error) {
        errEl.textContent = data.error;
        errEl.classList.remove("hidden");
      } else {
        document.getElementById("inp-name").value = "";
        document.getElementById("inp-email").value = "";
        document.getElementById("inp-phone").value = "";
        fetchCompanies();
      }
    });
});

function deleteCompany(id, name) {
  if (
    !confirm(
      'Hapus company "' +
        name +
        '"?\n\nSemua data scan company ini akan ikut terhapus secara permanen.',
    )
  )
    return;
  fetch("/admin/companies/delete", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: `id=${id}`,
  })
    .then((r) => r.json())
    .then((data) => {
      if (data.error) {
        alert(data.error);
      } else {
        fetchCompanies();
      }
    });
}

fetchCompanies();
