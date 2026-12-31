function currentRole() {
  return document.getElementById("role-select").value;
}

async function refresh() {
  const [sRes, cRes] = await Promise.all([fetch("/api/summary"), fetch("/api/cases")]);
  const s = await sRes.json();
  const c = await cRes.json();
  const sim = s.queue_simulation_100;

  const kpis = [
    ["Total Applications", s.total_cases],
    ["SLA Breach Alerts", s.sla_alerts_active],
    ["Needs Correction", s.status_counts.needs_correction || 0],
    ["FIFO Urgent Wait", `${sim.fifo.urgent_complete_mean_wait_hours}h`],
    ["Priority Urgent Wait", `${sim.priority.urgent_complete_mean_wait_hours}h`],
    ["Real IDs Stored", "0 (Mock Only)"]
  ];
  document.getElementById("kpis").innerHTML = kpis.map(([l, v]) =>
    `<div class="kpi"><div class="label">${l}</div><div class="val">${v}</div></div>`
  ).join("");

  Plotly.newPlot("queue-chart", [
    {
      x: ["Overall Mean Wait (h)", "Urgent Complete Wait (h)", "Urgent SLA Breach (%)"],
      y: [sim.fifo.overall_mean_wait_hours, sim.fifo.urgent_complete_mean_wait_hours, +(sim.fifo.urgent_sla_breach_rate * 100).toFixed(1)],
      type: "bar", name: "FIFO Queue", marker: { color: "#94a3b8" }
    },
    {
      x: ["Overall Mean Wait (h)", "Urgent Complete Wait (h)", "Urgent SLA Breach (%)"],
      y: [sim.priority.overall_mean_wait_hours, sim.priority.urgent_complete_mean_wait_hours, +(sim.priority.urgent_sla_breach_rate * 100).toFixed(1)],
      type: "bar", name: "Priority Queue", marker: { color: "#1d4ed8" }
    }
  ], { barmode: "group", margin: { t: 10, r: 16, b: 36, l: 44 }, legend: { orientation: "h", y: 1.15 } }, { displayModeBar: false });

  document.querySelector("#case-table tbody").innerHTML = c.cases.slice(0, 10).map(r => {
    const btn = r.status === "ready_for_review"
      ? `<button class="sec" onclick="doDecision('${r.case_id}','approved')">Approve</button>`
      : r.status === "needs_correction"
        ? `<button class="sec" onclick="doResubmit('${r.case_id}')">Resubmit Stub</button>`
        : `<span>${r.status}</span>`;
    return `<tr><td><b>${r.case_id}</b></td><td>${r.applicant_alias}</td><td>${r.program_code}</td><td>${(r.completeness_score * 100).toFixed(0)}%</td><td>${r.deadline_hours}h</td><td>${r.status}</td><td>${btn}</td></tr>`;
  }).join("");

  document.querySelector("#sla-table tbody").innerHTML = s.sla_alerts_top.map(r =>
    `<tr><td><b>${r.case_id}</b></td><td>${r.program_code}</td><td style="color:#b91c1c;font-weight:700;">${r.age_hours}h</td><td>${r.status}</td><td>${r.discrepancy_note || r.missing_fields || "None"}</td></tr>`
  ).join("");
}

async function doDecision(cid, dec) {
  const res = await fetch(`/api/cases/${cid}/decision`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Role": currentRole() },
    body: JSON.stringify({ decision: dec })
  });
  const d = await res.json();
  document.getElementById("form-msg").innerText = res.ok ? `Decision recorded: ${d.case_id} -> ${d.status}` : `HTTP ${res.status}: ${d.detail}`;
  await refresh();
}

async function doResubmit(cid) {
  const res = await fetch(`/api/cases/${cid}/resubmit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({})
  });
  const d = await res.json();
  document.getElementById("form-msg").innerText = `Resubmitted ${d.case_id} -> completeness ${(d.completeness_score * 100).toFixed(0)}% (${d.status})`;
  await refresh();
}

document.getElementById("submit-btn").addEventListener("click", async () => {
  const payload = {
    applicant_alias: document.getElementById("f-alias").value,
    program_code: document.getElementById("f-prog").value,
    need_tier: document.getElementById("f-need").value,
    deadline_hours: parseFloat(document.getElementById("f-dl").value),
    income_cert_meta: document.getElementById("f-inc").value,
    transcript_meta: document.getElementById("f-tr").value
  };
  const res = await fetch("/api/cases", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  const body = await res.json();
  document.getElementById("form-msg").innerText = res.ok
    ? `Filed ${body.case_id} (${body.status}, completeness ${(body.completeness_score * 100).toFixed(0)}%)`
    : `Duplicate Guard (HTTP ${res.status}): ${body.detail}`;
  await refresh();
});

refresh();
