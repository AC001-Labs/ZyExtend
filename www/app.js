(function () {
  "use strict";

  const state = {
    activeLog: "repeater_log",
    logsData: {},
    timer: null,
  };

  function fmtBytes(n) {
    const num = Number(n) || 0;
    if (num < 1024) return num + " B";
    const units = ["KiB", "MiB", "GiB", "TiB"];
    let i = -1;
    let val = num;
    do {
      val /= 1024;
      i++;
    } while (val >= 1024 && i < units.length - 1);
    return val.toFixed(2) + " " + units[i];
  }

  function fmtUptime(sec) {
    const s = Number(sec) || 0;
    const d = Math.floor(s / 86400);
    const h = Math.floor((s % 86400) / 3600);
    const m = Math.floor((s % 3600) / 60);
    return (d ? d + "d " : "") + h + "h " + m + "m";
  }

  function renderKV(el, pairs) {
    el.textContent = "";
    for (const [k, v] of pairs) {
      const dt = document.createElement("dt");
      dt.textContent = k;
      const dd = document.createElement("dd");
      dd.textContent = v;
      el.appendChild(dt);
      el.appendChild(dd);
    }
  }

  function renderLog() {
    const view = document.getElementById("log-view");
    const lines = state.logsData[state.activeLog] || [];
    view.textContent = lines.length ? lines.join("\n") : "(empty)";
  }

  async function refreshAll() {
    try {
      const [statusRes, clientsRes, logsRes] = await Promise.all([
        fetch("cgi-bin/status.cgi", { cache: "no-store" }),
        fetch("cgi-bin/clients.cgi", { cache: "no-store" }),
        fetch("cgi-bin/logs.cgi", { cache: "no-store" }),
      ]);
      const status = await statusRes.json();
      const clients = await clientsRes.json();
      state.logsData = await logsRes.json();

      const badge = document.getElementById("status-badge");
      if (status.uplink.active === 1 && status.uplink.auth === 1) {
        badge.className = "badge badge-ok";
        badge.textContent = "Uplink Connected";
      } else {
        badge.className = "badge badge-err";
        badge.textContent = "Uplink Offline";
      }

      document.getElementById("overlap-alert").classList.toggle(
        "hidden",
        !status.lan.subnet_overlap
      );

      const usedKb = status.mem_total_kb - status.mem_avail_kb;
      renderKV(document.getElementById("sys-kv"), [
        ["Model", status.model],
        ["Firmware", status.firmware],
        ["Kernel", status.kernel],
        ["Uptime", fmtUptime(status.uptime_sec)],
        ["Load Avg", status.loadavg],
        ["CPU VPEs", String(status.cpu_vpes)],
        ["RAM Used / Total", Math.round(usedKb / 1024) + " / " + Math.round(status.mem_total_kb / 1024) + " MiB"],
        ["UI Unlock Flag", status.ui_unlocked ? "Enabled (1)" : "Disabled (0)"],
      ]);

      renderKV(document.getElementById("uplink-kv"), [
        ["SSID", status.uplink.ssid || "-"],
        ["BSSID", status.uplink.bssid || "-"],
        ["Channel", String(status.uplink.channel)],
        ["RSSI / SNR", status.uplink.rssi + " / " + status.uplink.snr + " dB"],
        ["TX / RX Rate", status.uplink.tx_rate_mbps + " / " + status.uplink.rx_rate_mbps + " Mbps"],
        ["Link Time", status.uplink.link_time || "-"],
        ["Uplink IP", status.uplink.ip || "-"],
        ["Gateway", status.uplink.gateway || "-"],
      ]);

      const r24 = status.radios[0] || {};
      const r5 = status.radios[1] || {};
      renderKV(document.getElementById("radios-kv"), [
        ["LAN IP", status.lan.ip + " / " + status.lan.mask],
        ["2.4 GHz SSID", (r24.ssid || "-") + " (Ch " + (r24.channel || 0) + ")"],
        ["2.4 GHz Clients", String(r24.clients || 0)],
        ["5 GHz SSID", (r5.ssid || "-") + " (Ch " + (r5.channel || 0) + ")"],
        ["5 GHz Clients", String(r5.clients || 0)],
      ]);

      const tBody = document.getElementById("traffic-body");
      tBody.textContent = "";
      for (const row of status.traffic) {
        const tr = document.createElement("tr");
        for (const val of [
          row.iface,
          fmtBytes(row.rx_bytes),
          String(row.rx_packets),
          String(row.rx_errs),
          fmtBytes(row.tx_bytes),
          String(row.tx_packets),
          String(row.tx_errs),
        ]) {
          const td = document.createElement("td");
          td.textContent = val;
          tr.appendChild(td);
        }
        tBody.appendChild(tr);
      }

      const cBody = document.getElementById("clients-body");
      cBody.textContent = "";
      const byMac = new Map();
      for (const l of clients.dhcp_leases || []) {
        byMac.set(l.mac, {
          hostname: l.hostname || "-",
          ip: l.ip,
          mac: l.mac,
          ttl: l.ttl + "s",
          src: "DHCP",
        });
      }
      for (const a of clients.arp || []) {
        if (!byMac.has(a.mac)) {
          byMac.set(a.mac, {
            hostname: "-",
            ip: a.ip,
            mac: a.mac,
            ttl: "-",
            src: "ARP",
          });
        }
      }
      for (const c of byMac.values()) {
        const tr = document.createElement("tr");
        for (const val of [c.hostname, c.ip, c.mac, c.ttl, c.src]) {
          const td = document.createElement("td");
          td.textContent = val;
          tr.appendChild(td);
        }
        cBody.appendChild(tr);
      }

      renderLog();
      document.getElementById("last-updated").textContent =
        "Updated: " + new Date().toLocaleTimeString();
    } catch (err) {
      const badge = document.getElementById("status-badge");
      badge.className = "badge badge-err";
      badge.textContent = "Connection Error";
    }
  }

  // Theme toggle
  const themeBtn = document.getElementById("theme-btn");
  function applyTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    themeBtn.textContent = t === "dark" ? "Light Theme" : "Dark Theme";
    localStorage.setItem("zyextend_theme", t);
  }
  applyTheme(localStorage.getItem("zyextend_theme") || localStorage.getItem("ac001_theme") || "dark");
  themeBtn.addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme");
    applyTheme(cur === "dark" ? "light" : "dark");
  });

  // Log tabs
  for (const btn of document.querySelectorAll(".tab")) {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.activeLog = btn.dataset.log;
      renderLog();
    });
  }

  // Refresh & auto-refresh
  document.getElementById("refresh-btn").addEventListener("click", refreshAll);
  const autoCb = document.getElementById("auto-refresh");
  function syncTimer() {
    if (state.timer) clearInterval(state.timer);
    if (autoCb.checked) state.timer = setInterval(refreshAll, 5000);
  }
  autoCb.addEventListener("change", syncTimer);

  refreshAll();
  syncTimer();
})();
