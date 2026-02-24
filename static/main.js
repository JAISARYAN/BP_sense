let bpChart = null;

/* =========================
   ADD NEW BP READING
========================= */
async function saveReading() {
  const reading_date = document.getElementById("reading_date")?.value;
  const sys = document.getElementById("systolic")?.value;
  const dia = document.getElementById("diastolic")?.value;
  const pulse = document.getElementById("pulse")?.value;

  if (!reading_date || !sys || !dia) {
    showFeedback("Date, systolic and diastolic are required", true);
    return;
  }

  try {
    const res = await fetch("/api/add", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        reading_date,
        systolic: Number(sys),
        diastolic: Number(dia),
        pulse: pulse ? Number(pulse) : null
      })
    });

    const data = await res.json();

    if (data.status === "success") {
      showFeedback("Reading saved successfully");
      loadDashboard();
    } else {
      showFeedback("Failed to save reading", true);
    }
  } catch {
    showFeedback("Server error while saving", true);
  }
}

/* =========================
   LOAD HISTORY + CHART
========================= */
async function loadDashboard() {
  const res = await fetch("/api/readings");
  const data = await res.json();

  renderHistory(data);
  renderChart(data);
}

/* =========================
   HISTORY LIST
========================= */
function renderHistory(data) {
  const box = document.getElementById("history");
  if (!box) return;

  box.innerHTML = "";

  data.forEach(r => {
    box.innerHTML += `
      <li>
        <strong>${r[0]}</strong><br>
        BP: ${r[1]}/${r[2]} mmHg<br>
        Pulse: ${r[3] ?? "-"}
      </li>
    `;
  });
}

/* =========================
   BP CHART + SHADING
========================= */
function renderChart(data) {
  const canvas = document.getElementById("bpChart");
  if (!canvas || data.length === 0) return;

  const last7 = data.slice(0, 7).reverse();
  const labels = last7.map(r => r[0]);
  const systolic = last7.map(r => r[1]);

  const avg =
    systolic.reduce((a, b) => a + b, 0) / systolic.length;

  updateInsight(avg);

  if (bpChart) bpChart.destroy();

  bpChart = new Chart(canvas, {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: "Systolic BP",
        data: systolic,
        borderWidth: 3,
        tension: 0.4,
        fill: false
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: {
          min: 80,
          max: 180
        }
      }
    },
    plugins: [bpZonePlugin]
  });
}

/* =========================
   BP CATEGORY SHADING
========================= */
const bpZonePlugin = {
  id: "bpZones",
  beforeDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    if (!chartArea) return;

    const y = scales.y;

    function zone(min, max, color) {
      ctx.fillStyle = color;
      ctx.fillRect(
        chartArea.left,
        y.getPixelForValue(max),
        chartArea.right - chartArea.left,
        y.getPixelForValue(min) - y.getPixelForValue(max)
      );
    }

    zone(0, 120, "rgba(34,197,94,0.08)");    // Normal
    zone(120, 139, "rgba(234,179,8,0.08)"); // Elevated
    zone(140, 200, "rgba(239,68,68,0.08)"); // High
  }
};

/* =========================
   HUMAN INSIGHT TEXT
========================= */
function updateInsight(avg) {
  const el = document.getElementById("bpInsight");
  if (!el) return;

  if (avg < 120)
    el.innerText = "BP is stable and within normal range.";
  else if (avg < 140)
    el.innerText = "BP slightly elevated this week. Improve rest and diet.";
  else
    el.innerText = "BP consistently high. Doctor consultation recommended.";
}

/* =========================
   MEDICATION REMINDER (UI)
========================= */
function setReminder() {
  const time = document.getElementById("med_time")?.value;
  if (!time) {
    alert("Select time first");
    return;
  }
  alert("Medication reminder set for " + time);
}

/* =========================
   FEEDBACK MESSAGE
========================= */
function showFeedback(msg, error = false) {
  const f = document.getElementById("feedback");
  if (!f) return;
  f.style.color = error ? "#c62828" : "#2e7d32";
  f.innerText = msg;
}

/* =========================
   INIT
========================= */
loadDashboard();
