// Frontend behaviors: FullCalendar + Chat using FastAPI
async function apiFetch(path, options={}){
  const base = window.API_BASE || "http://127.0.0.1:8000";
  const token = window.ACCESS_TOKEN || "";
  const headers = options.headers || {};
  if(!headers["Content-Type"] && !(options.body instanceof FormData)){
    headers["Content-Type"] = "application/json";
  }
  if(token) headers["Authorization"] = "Bearer " + token;
  const res = await fetch(base + path, {...options, headers});
  if(!res.ok){
    const text = await res.text();
    throw new Error(text || "Request failed");
  }
  const ct = res.headers.get("content-type") || "";
  if(ct.includes("application/json")) return res.json();
  return res.text();
}

document.addEventListener('DOMContentLoaded', async function() {
  const calendarEl = document.getElementById('calendar');
  const calendar = new FullCalendar.Calendar(calendarEl, {
    initialView: 'dayGridMonth',
    height: 'auto',
    editable: true,
    headerToolbar: {left: 'prev,next today', center: 'title', right: 'dayGridMonth,timeGridWeek,timeGridDay'},
    locale: 'ko',
    eventDrop: async (info) => {
      await apiFetch(`/events/${info.event.id}`, {
        method:'PUT',
        body: JSON.stringify({start_ts: info.event.start.toISOString(), end_ts: (info.event.end||info.event.start).toISOString()})
      });
    },
    eventResize: async (info) => {
      await apiFetch(`/events/${info.event.id}`, {
        method:'PUT',
        body: JSON.stringify({end_ts: info.event.end.toISOString()})
      });
    },
    dateClick: async (info) => {
      const title = prompt("일정 제목을 입력하세요");
      if(!title) return;
      const start = new Date(info.dateStr + "T09:00:00");
      const end = new Date(info.dateStr + "T10:00:00");
      const created = await apiFetch('/events', {method:'POST', body: JSON.stringify({title, start_ts: start.toISOString(), end_ts: end.toISOString()})});
      calendar.addEvent({id: created.id, title: created.title, start: created.start_ts, end: created.end_ts});
    }
  });
  calendar.render();

  async function reloadEvents(){
    const start = calendar.view.activeStart.toISOString();
    const end = calendar.view.activeEnd.toISOString();
    const data = await apiFetch(`/events?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`);
    calendar.removeAllEvents();
    calendar.addEventSource(data.map(e=>({id: e.id, title: e.title, start: e.start_ts, end: e.end_ts})));
  }
  await reloadEvents();
  calendar.on('datesSet', reloadEvents);

  document.getElementById('btnQuick').addEventListener('click', async ()=>{
    const text = document.getElementById('quickText').value.trim();
    if(!text) return;
    // simple quick add: create event now+1h for demo
    const now = new Date();
    const end = new Date(now.getTime() + 60*60*1000);
    const c = await apiFetch('/events', {method:'POST', body: JSON.stringify({title: text, start_ts: now.toISOString(), end_ts: end.toISOString(), priority: "normal"})});
    await reloadEvents();
    document.getElementById('quickText').value='';
  });

  document.getElementById('btnAsk').addEventListener('click', async ()=>{
    const q = document.getElementById('askText').value.trim();
    if(!q) return;
    const log = document.getElementById('chat-log');
    log.innerHTML += `<div><b>나:</b> ${q}</div>`;
    const res = await apiFetch('/chat', {method:'POST', body: JSON.stringify({query: q})});
    log.innerHTML += `<div><b>CalMate:</b> ${res.answer}</div>`;
    document.getElementById('askText').value='';
    document.getElementById('assistant').scrollTop = document.getElementById('assistant').scrollHeight;
  });
});