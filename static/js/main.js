// main.js for BP Sense (Dashboard)
// Assumes backend routes: /api/add_reading, /api/readings, /api/delete/<id>, /api/summary

// DOM elements
const saveBtn = document.getElementById('saveBtn');
const clearBtn = document.getElementById('clearBtn');
const openAdd = document.getElementById('open-add');
const recentList = document.getElementById('recentList');
const latestBP = document.getElementById('latestBP');
const latestStatus = document.getElementById('latestStatus');
const weeklyAvg = document.getElementById('weeklyAvg');
const weeklyTip = document.getElementById('weeklyTip');
const insightsArea = document.getElementById('insightsArea');
const entryCount = document.getElementById('entryCount');
const viewAllBtn = document.getElementById('viewAllBtn');
const historyTableBody = document.querySelector('#historyTable tbody');
const exportCsvBtn = document.getElementById('exportCsv');
const btnRefresh = document.getElementById('btn-refresh');

// Chart
const ctx = document.getElementById('bpTrendChart').getContext('2d');
let bpChart = new Chart(ctx, {
  type: 'line',
  data: { labels: [], datasets: [
    { label: 'Systolic', data: [], tension:0.25, borderWidth:2, borderColor:'#0d6efd', backgroundColor:'rgba(13,110,253,0.06)', pointRadius:3 },
    { label: 'Diastolic', data: [], tension:0.25, borderWidth:2, borderColor:'#20c997', backgroundColor:'rgba(32,201,151,0.06)', pointRadius:3 }
  ]},
  options: { scales: { y: { beginAtZero:false } }, plugins:{legend:{display:true}}}
});

// helpers
function computeStatus(s,d){
  if(s < 120 && d < 80) return {text:'Normal', color:'success'};
  if((s >= 120 && s < 140) || (d >= 80 && d < 90)) return {text:'Elevated', color:'warning'};
  return {text:'Hypertension', color:'danger'};
}

// load and render
async function loadAndRender(){
  try{
    const res = await fetch('/api/readings');
    const readings = await res.json();

    // update entry count
    entryCount.innerText = readings.length;

    // update chart
    const labels = readings.map(r=> new Date(r.datetime).toLocaleString());
    const sData = readings.map(r=> r.systolic);
    const dData = readings.map(r=> r.diastolic);
    bpChart.data.labels = labels;
    bpChart.data.datasets[0].data = sData;
    bpChart.data.datasets[1].data = dData;
    bpChart.update();

    // latest reading
    if(readings.length){
      const last = readings[readings.length-1];
      latestBP.innerText = `${last.systolic} / ${last.diastolic}`;
      const st = computeStatus(last.systolic, last.diastolic);
      latestStatus.innerHTML = `<span class="badge bg-${st.color}">${st.text}</span>`;
    } else {
      latestBP.innerText = '-- / --';
      latestStatus.innerText = 'No readings';
    }

    // recent list (show up to 5 recent)
    recentList.innerHTML = '';
    const recent = readings.slice(-5).reverse();
    recent.forEach(r=>{
      const st = computeStatus(r.systolic, r.diastolic);
      const item = document.createElement('div');
      item.className = 'list-group-item d-flex justify-content-between align-items-center';
      item.innerHTML = `<div>
          <div class="fw-semibold">${r.systolic} / ${r.diastolic}</div>
          <small class="text-muted">${new Date(r.datetime).toLocaleString()}</small>
        </div>
        <div class="text-end">
          <div><span class="badge bg-${st.color}">${st.text}</span></div>
          <small class="text-muted">${r.sleep ? r.sleep+'h':''}</small>
        </div>`;
      recentList.appendChild(item);
    });

    // history table
    historyTableBody.innerHTML = '';
    readings.slice().reverse().forEach(r=>{
      const st = computeStatus(r.systolic, r.diastolic);
      const tr = document.createElement('tr');
      tr.innerHTML = `<td>${new Date(r.datetime).toLocaleString()}</td>
                      <td>${r.systolic}</td>
                      <td>${r.diastolic}</td>
                      <td>${r.pulse ?? ''}</td>
                      <td>${r.sleep ?? ''}</td>
                      <td>${r.steps ?? ''}</td>
                      <td>${r.stress ?? ''}</td>
                      <td><span class="badge bg-${st.color}">${st.text}</span></td>
                      <td><button class="btn btn-sm btn-outline-danger" onclick="deleteEntry(${r.id})">Delete</button></td>`;
      historyTableBody.appendChild(tr);
    });

    // summary
    await loadSummary();

  } catch(err){
    console.error('Load error', err);
  }
}

async function loadSummary(){
  try{
    const res = await fetch('/api/summary');
    const j = await res.json();
    if(j.message === 'No data'){
      weeklyAvg.innerText = '-- / --';
      weeklyTip.innerText = 'No data yet';
      insightsArea.innerText = 'Log readings for helpful lifestyle insights.';
      return;
    }
    weeklyAvg.innerText = `${Math.round(j.avg_systolic)} / ${Math.round(j.avg_diastolic)}`;
    weeklyTip.innerText = j.tip;
    // simple insights
    const hints = [];
    if(j.avg_sleep !== null && j.avg_sleep < 6) hints.push('Low average sleep — aim for 7+ hours.');
    if(j.avg_steps !== null && j.avg_steps < 4000) hints.push('Low activity — try daily walks (5,000+ steps).');
    if(j.avg_stress !== null && j.avg_stress >= 4) hints.push('High stress reported — try breathing exercises.');
    insightsArea.innerHTML = hints.length ? `<ul>${hints.map(h=>`<li>${h}</li>`).join('')}</ul>` : 'No clear lifestyle correlations identified.';
  } catch(e){
    console.error('Summary error', e);
  }
}

// add reading
saveBtn.addEventListener('click', async ()=>{
  const payload = {
    datetime: document.getElementById('datetime').value || new Date().toISOString(),
    systolic: document.getElementById('systolic').value,
    diastolic: document.getElementById('diastolic').value,
    pulse: document.getElementById('pulse').value || null,
    sleep: document.getElementById('sleep').value || null,
    steps: document.getElementById('steps').value || null,
    stress: document.getElementById('stress').value || null
  };
  if(!payload.systolic || !payload.diastolic){ alert('Please enter systolic and diastolic'); return; }
  try{
    const res = await fetch('/api/add_reading', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload) });
    if(res.ok){ await loadAndRender(); clearForm(); }
    else { const j = await res.json(); alert(j.error || 'Failed to save'); }
  } catch(e){ console.error(e); alert('Network error'); }
});

// delete
async function deleteEntry(id){
  if(!confirm('Delete this reading?')) return;
  await fetch(`/api/delete/${id}`, { method:'DELETE' });
  await loadAndRender();
}

// clear
clearBtn.addEventListener('click', clearForm);
function clearForm(){ document.getElementById('bpForm').reset(); }

// open add
openAdd.addEventListener('click', ()=>{
  document.getElementById('datetime').focus();
  window.scrollTo({top:0, behavior:'smooth'});
});

// view all
viewAllBtn.addEventListener('click', ()=>{
  const modal = new bootstrap.Modal(document.getElementById('historyModal'));
  modal.show();
});

// export csv
exportCsvBtn.addEventListener('click', async ()=>{
  const res = await fetch('/api/readings');
  const rows = await res.json();
  if(rows.length === 0){ alert('No data'); return; }
  const header = ['datetime','systolic','diastolic','pulse','sleep','steps','stress'];
  const csv = [header.join(','), ...rows.map(r=> header.map(h=> r[h] ?? '').join(','))].join('\n');
  const blob = new Blob([csv], {type:'text/csv'}); const url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download = 'bp_readings.csv'; a.click(); URL.revokeObjectURL(url);
});

// refresh
btnRefresh.addEventListener('click', ()=> loadAndRender());

// keyboard shortcuts (R = restart/refresh, Esc = clear form)
document.addEventListener('keydown', (e)=>{
  if(e.key === 'r' || e.key === 'R'){ loadAndRender(); }
  if(e.key === 'Escape'){ clearForm(); }
});

// initial load
loadAndRender();
