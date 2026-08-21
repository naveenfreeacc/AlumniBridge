(function(){
    const saved = localStorage.getItem('ab-theme') || 'light';
    document.documentElement.setAttribute('data-theme', saved);
})();
function toggleTheme(){
    const html = document.documentElement;
    const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    html.setAttribute('data-theme', next);
    localStorage.setItem('ab-theme', next);
}
setTimeout(() => {
    document.querySelectorAll('.toast').forEach(el => setTimeout(() => el.style.display = 'none', 3000));
}, 100);

function renderBarChart(id, rows, labelKey, valueKey){
    const el = document.getElementById(id); if(!el || !rows) return;
    const max = Math.max(1, ...rows.map(r => Number(r[valueKey] || 0)));
    el.innerHTML = rows.map(r => {
        const label = r[labelKey] || 'Unknown'; const value = Number(r[valueKey] || 0); const pct = Math.round(value/max*100);
        return `<div class="bar-row"><span>${label}</span><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div><b>${value}</b></div>`;
    }).join('') || '<p class="muted">No data yet.</p>';
}
(function(){
    const node = document.getElementById('chartsData');
    if(node){ try{ const d = JSON.parse(node.textContent); renderBarChart('companyChart', d.companies, 'company', 'total'); renderBarChart('batchChart', d.batches, 'batch__name', 'total'); renderBarChart('skillChart', d.skills, 'name', 'total'); renderBarChart('mentorshipChart', d.mentorships, 'status', 'total'); }catch(e){} }
})();
(function(){
    const box = document.querySelector('.chat-box[data-room]'); if(!box || !box.dataset.room) return;
    const area = document.getElementById('messagesArea'); const form = document.getElementById('chatForm');
    let last = 0; area.querySelectorAll('[data-id]').forEach(x => last = Math.max(last, Number(x.dataset.id || 0)));
    function urlize(text) {
        return (text || '').replace(/(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank">$1</a>');
    }
    function renderFile(fileUrl) {
        if (!fileUrl) return '';
        const lowerUrl = fileUrl.toLowerCase();
        if (lowerUrl.includes('.jpg') || lowerUrl.includes('.jpeg') || lowerUrl.includes('.png') || lowerUrl.includes('.gif') || lowerUrl.includes('.webp')) {
            return `<a href="${fileUrl}" target="_blank"><img src="${fileUrl}" class="chat-img" alt="Attachment"></a>`;
        }
        return `<a href="${fileUrl}" style="font-size:12px;opacity:0.8;display:block;margin-top:4px;" target="_blank"><i class="ph ph-paperclip"></i> Download Attachment</a>`;
    }
    function add(m){
        const div = document.createElement('div');
        div.className = 'message '+(m.mine?'mine':'');
        div.dataset.id=m.id;
        div.innerHTML = (m.mine ? '' : `<b style="display:block;font-size:11px;opacity:0.7;margin-bottom:3px;">${m.sender}</b>`) +
            `<p style="margin:0;">${urlize(m.body)}</p>` +
            renderFile(m.file) +
            `<small style="display:block;font-size:10px;opacity:0.5;margin-top:4px;text-align:${m.mine?'right':'left'};">${m.created}</small>`;
        area.appendChild(div);
        last = Math.max(last, m.id);
        area.scrollTop = area.scrollHeight;
    }
    async function poll(){ try{ const r = await fetch(box.dataset.pollUrl+'?after='+last); const d = await r.json(); (d.messages||[]).forEach(add); }catch(e){} }
    if(form){ form.addEventListener('submit', async (e)=>{ e.preventDefault(); try{ const r = await fetch(box.dataset.sendUrl, {method:'POST', body:new FormData(form), headers:{'X-Requested-With':'XMLHttpRequest'}}); if(r.ok){ form.reset(); poll(); } }catch(err){} }); }
    setInterval(poll, 2000);
})();
