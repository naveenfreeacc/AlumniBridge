
const AB = {
  alumni:[
    {name:'Arun Kumar', batch:'2021', company:'Zoho', role:'Software Engineer', skills:'Java, Spring Boot, SQL', location:'Chennai', mentor:true, referral:true},
    {name:'Divya S', batch:'2020', company:'Infosys', role:'System Engineer', skills:'Python, Testing, Cloud', location:'Bangalore', mentor:true, referral:false},
    {name:'Rahul M', batch:'2019', company:'TCS', role:'Full Stack Developer', skills:'React, Node, MongoDB', location:'Coimbatore', mentor:true, referral:true},
    {name:'Priya N', batch:'2022', company:'Cognizant', role:'QA Automation', skills:'Selenium, Java, API Testing', location:'Kochi', mentor:false, referral:true},
    {name:'Karthik R', batch:'2018', company:'Amazon', role:'Data Associate', skills:'Python, ML, Excel', location:'Chennai', mentor:true, referral:false},
    {name:'Meena P', batch:'2023', company:'Wipro', role:'Cloud Trainee', skills:'AWS, Linux, DevOps', location:'Bangalore', mentor:true, referral:true}
  ],
  jobs:[
    {title:'Frontend Developer Intern', company:'Zoho Partner', type:'Internship', location:'Chennai', ctc:'₹15k/month', skills:'React, JS, CSS', status:'Open'},
    {title:'QA Automation Trainee', company:'Verteil', type:'Full-time', location:'Kochi', ctc:'₹3.6 LPA', skills:'Java, Selenium, SQL', status:'Open'},
    {title:'Full Stack Developer', company:'Startup Hub', type:'Full-time', location:'Bangalore', ctc:'₹5 LPA', skills:'Node, React, MongoDB', status:'Open'},
    {title:'Python Developer Intern', company:'AI Labs', type:'Internship', location:'Remote', ctc:'₹8k/month', skills:'Python, Flask, API', status:'Closing Soon'}
  ],
  events:[
    {title:'Alumni Tech Talk', date:'28 Jun 2026', venue:'Seminar Hall', speaker:'Rahul M - Full Stack Developer'},
    {title:'Resume Review Camp', date:'03 Jul 2026', venue:'Online', speaker:'Staff + Alumni Panel'},
    {title:'Mock Interview Day', date:'10 Jul 2026', venue:'Placement Cell', speaker:'Verified Alumni Mentors'},
    {title:'Department Project Expo', date:'18 Jul 2026', venue:'Lab Block', speaker:'Faculty Coordinators'}
  ],
  resources:[
    {name:'Aptitude Placement Guide', subject:'Placement', type:'PDF', by:'Placement Staff'},
    {name:'DBMS Important Questions', subject:'DBMS', type:'PDF', by:'Prof. Kavitha'},
    {name:'React Mini Project Notes', subject:'Web Development', type:'PPT', by:'Alumni Mentor'},
    {name:'Python Coding Round 50 Problems', subject:'Programming', type:'PDF', by:'DeptConnect Team'}
  ]
};
function qs(s){return document.querySelector(s)}
function qsa(s){return Array.from(document.querySelectorAll(s))}
function initials(name){return name.split(' ').map(x=>x[0]).join('').slice(0,2).toUpperCase()}
function toast(msg){let t=qs('#toast'); if(!t){t=document.createElement('div');t.id='toast';t.className='toast';document.body.appendChild(t)} t.textContent=msg;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2200)}
function setupNav(){const btn=qs('#mobileMenu');const links=qs('#navLinks'); if(btn&&links){btn.addEventListener('click',()=>links.classList.toggle('open'))}}
function setActive(){const path=location.pathname.split('/').pop()||'index.html'; qsa('a[data-page]').forEach(a=>{if(a.getAttribute('href').endsWith(path))a.classList.add('active')})}
function animateCounters(){qsa('[data-count]').forEach(el=>{const end=Number(el.dataset.count); let cur=0; const step=Math.max(1,Math.floor(end/45)); const timer=setInterval(()=>{cur+=step;if(cur>=end){cur=end;clearInterval(timer)}el.textContent=cur.toLocaleString()},24)})}
function renderAlumni(){const box=qs('#alumniGrid'); if(!box)return; const search=qs('#alumniSearch'); const filter=()=>{const term=(search?.value||'').toLowerCase(); const rows=AB.alumni.filter(a=>Object.values(a).join(' ').toLowerCase().includes(term)); box.innerHTML=rows.map(a=>`<div class="card"><div class="person"><div class="avatar">${initials(a.name)}</div><div><h3>${a.name} <span class="badge badge-blue">✓ Verified</span></h3><p>${a.role} at <b style="color:#fff">${a.company}</b></p></div></div><p><b style="color:#fff">Batch:</b> ${a.batch} &nbsp; <b style="color:#fff">Location:</b> ${a.location}</p><p>${a.skills}</p><div style="display:flex;gap:8px;flex-wrap:wrap">${a.mentor?'<span class="badge">Mentorship</span>':''}${a.referral?'<span class="badge badge-warn">Referral</span>':''}</div><br><button class="btn btn-primary btn-small" onclick="toast('Mentorship request sent to ${a.name}')">Request Mentor</button> <button class="btn btn-soft btn-small" onclick="toast('Connection request sent')">Connect</button></div>`).join('') || '<div class="search-empty">No alumni found</div>'}; filter(); search?.addEventListener('input',filter)}
function renderJobs(){const box=qs('#jobGrid'); if(!box)return; box.innerHTML=AB.jobs.map(j=>`<div class="card"><span class="badge">${j.status}</span><h3>${j.title}</h3><p><b style="color:#fff">${j.company}</b> • ${j.type}</p><p>${j.location} • ${j.ctc}</p><p>${j.skills}</p><button class="btn btn-primary btn-small" onclick="toast('Job saved and application tracked')">Apply / Save</button> <button class="btn btn-soft btn-small" onclick="toast('Referral request created')">Request Referral</button></div>`).join('')}
function renderEvents(){const box=qs('#eventGrid'); if(!box)return; box.innerHTML=AB.events.map(e=>`<div class="card"><div class="icon">📅</div><h3>${e.title}</h3><p>${e.date}</p><p>${e.venue}</p><p>${e.speaker}</p><button class="btn btn-primary btn-small" onclick="toast('Registered for ${e.title}')">Register</button></div>`).join('')}
function renderResources(){const box=qs('#resourceTable'); if(!box)return; box.innerHTML=AB.resources.map(r=>`<tr><td><strong>${r.name}</strong></td><td>${r.subject}</td><td>${r.type}</td><td>${r.by}</td><td><button class="btn btn-soft btn-small" onclick="toast('Demo download started')">Download</button></td></tr>`).join('')}
function smartMatch(){const input=qs('#careerGoal');const out=qs('#matchResult'); if(!input||!out)return; const term=input.value.toLowerCase(); const matches=AB.alumni.filter(a=>a.skills.toLowerCase().includes(term)||a.role.toLowerCase().includes(term)||a.company.toLowerCase().includes(term)||term.includes('placement')||term.includes('java')).slice(0,3); out.innerHTML=(matches.length?matches:AB.alumni.slice(0,3)).map(a=>`<div class="card"><div class="person"><div class="avatar">${initials(a.name)}</div><div><h3>${a.name}</h3><p>${a.role} • ${a.company}</p></div></div><p>${a.skills}</p><button class="btn btn-primary btn-small" onclick="toast('Smart mentor request sent')">Choose Mentor</button></div>`).join('')}
function setupForms(){qsa('[data-demo-submit]').forEach(btn=>btn.addEventListener('click',e=>{e.preventDefault();toast(btn.dataset.demoSubmit||'Saved successfully')})); const sm=qs('#smartMatchBtn'); sm?.addEventListener('click',smartMatch)}
document.addEventListener('DOMContentLoaded',()=>{setupNav();setActive();animateCounters();renderAlumni();renderJobs();renderEvents();renderResources();setupForms()});
