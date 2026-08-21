/* === AlumniBridge Premium layer (JS) =================================
   Additive only — does not touch app.js or chatbot.js. Every block below
   guards on the element existing, so it's safe on pages that don't have
   the markup (e.g. logged-out pages have no bell/sidebar). */

document.addEventListener('DOMContentLoaded', function(){

  /* ---------- 1. Toast: icon classes already in CSS; add close button ---------- */
  document.querySelectorAll('.toast-area .toast').forEach(function(t){
    if(t.querySelector('.toast-close')) return;
    var close = document.createElement('button');
    close.className = 'toast-close';
    close.type = 'button';
    close.setAttribute('aria-label', 'Dismiss');
    close.textContent = '\u2715';
    close.addEventListener('click', function(){ t.style.display = 'none'; });
    t.appendChild(close);
  });

  /* ---------- 2. Button loading state on normal (non-AJAX) form submits ---------- */
  document.querySelectorAll('form').forEach(function(f){
    if (f.id === 'chatForm' || f.id === 'abChatForm') return; // these are AJAX-driven, handled elsewhere
    f.addEventListener('submit', function(){
      var btn = f.querySelector('button[type="submit"], input[type="submit"]');
      if (btn) { btn.classList.add('is-loading'); btn.disabled = true; }
    });
  });

  /* ---------- 3. Notification bell dropdown ---------- */
  var bell = document.getElementById('notifBell');
  var panel = document.getElementById('notifPanel');
  if (bell && panel) {
    var url = bell.dataset.url;
    var listEl = panel.querySelector('.notif-panel-body');
    var badge = document.getElementById('notifBadge');
    var csrfToken = panel.dataset.csrf;
    var readUrlTemplate = panel.dataset.readUrlTemplate; // e.g. /notifications/0/read/
    var loaded = false;

    function readUrlFor(id){
      return readUrlTemplate ? readUrlTemplate.replace('/0/', '/' + id + '/') : null;
    }

    function renderItems(items){
      if (!items.length) { listEl.innerHTML = '<div class="notif-item"><p>No notifications yet.</p></div>'; return; }
      listEl.innerHTML = items.map(function(n){
        var cls = n.is_read ? 'notif-item' : 'notif-item unread';
        var href = n.link || (url);
        return '<a class="' + cls + '" href="' + href + '" data-notif-id="' + n.id + '" data-read="' + n.is_read + '">'
          + '<b>' + n.title + '</b><p>' + n.message + '</p><small>' + n.created + '</small></a>';
      }).join('');
    }

    // Mark a single notification read on click, then navigate (doesn't block on failure).
    listEl.addEventListener('click', function(e){
      var item = e.target.closest('.notif-item[data-notif-id]');
      if (!item || item.dataset.read === 'true') return;
      var readUrl = readUrlFor(item.getAttribute('data-notif-id'));
      if (!readUrl || !csrfToken) return; // no template/token available, just navigate normally
      e.preventDefault();
      var target = item.getAttribute('href');
      fetch(readUrl + '?ajax=1', {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken, 'X-Requested-With': 'XMLHttpRequest' }
      }).then(function(r){ return r.ok ? r.json() : null; })
        .then(function(d){
          if (badge && d && typeof d.unread === 'number') {
            if (d.unread > 0) { badge.style.display = 'flex'; badge.textContent = d.unread > 9 ? '9+' : d.unread; }
            else { badge.style.display = 'none'; }
          }
        })
        .catch(function(){ /* ignore — still navigate below */ })
        .then(function(){ window.location.href = target; });
    });

    function load(){
      fetch(url + '?ajax=1', { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
        .then(function(r){ return r.json(); })
        .then(function(d){
          renderItems(d.items || []);
          if (badge) {
            if (d.unread > 0) { badge.style.display = 'flex'; badge.textContent = d.unread > 9 ? '9+' : d.unread; }
            else { badge.style.display = 'none'; }
          }
          loaded = true;
        })
        .catch(function(){ listEl.innerHTML = '<div class="notif-item"><p>Could not load notifications.</p></div>'; });
    }

    bell.addEventListener('click', function(e){
      e.stopPropagation();
      var isOpen = panel.classList.contains('open');
      if (isOpen) { panel.classList.remove('open'); return; }
      panel.classList.add('open');
      if (!loaded) load();
    });

    var markAllBtn = panel.querySelector('.notif-mark-all');
    if (markAllBtn) {
      markAllBtn.addEventListener('click', function(){
        fetch(url + '?ajax=1', {
          method: 'POST',
          headers: { 'X-CSRFToken': csrfToken, 'X-Requested-With': 'XMLHttpRequest' },
          body: new URLSearchParams({ mark_read: '1' })
        }).then(function(){ load(); });
      });
    }

    document.addEventListener('click', function(e){
      if (!panel.contains(e.target) && e.target !== bell) panel.classList.remove('open');
    });
    document.addEventListener('keydown', function(e){ if (e.key === 'Escape') panel.classList.remove('open'); });

    // Lightweight badge-only poll so the unread count updates without a
    // reload even if the user never opens the dropdown. Doesn't touch the
    // list markup, just re-fetches the same endpoint on an interval and
    // stops polling if the tab is hidden to avoid wasted requests.
    var POLL_MS = 2500;
    var maxSeenNotifId = localStorage.getItem('maxSeenNotifId') ? parseInt(localStorage.getItem('maxSeenNotifId'), 10) : 0;
    
    function showLiveNotif(n) {
      var el = document.getElementById('liveNotifPopup');
      if(!el) {
        el = document.createElement('div');
        el.id = 'liveNotifPopup';
        el.className = 'live-notif-popup';
        document.body.appendChild(el);
      }
      var href = n.link || url;
      el.innerHTML = '<a href="' + href + '" class="live-notif-link" data-notif-id="' + n.id + '"><b>' + n.title + '</b><p>' + n.message + '</p></a>';
      el.classList.add('show');
      
      el.querySelector('a').addEventListener('click', function(e) {
        e.preventDefault();
        var target = this.getAttribute('href');
        var readUrl = readUrlFor(this.getAttribute('data-notif-id'));
        if(readUrl && csrfToken) {
          fetch(readUrl + '?ajax=1', {
            method: 'POST',
            headers: { 'X-CSRFToken': csrfToken, 'X-Requested-With': 'XMLHttpRequest' }
          }).then(function(){ window.location.href = target; }).catch(function(){ window.location.href = target; });
        } else {
          window.location.href = target;
        }
      });
      
      setTimeout(function() { el.classList.remove('show'); }, 5000);
    }

    function pollBadge(){
      if (document.hidden) return;
      fetch(url + '?ajax=1', { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
        .then(function(r){ return r.json(); })
        .then(function(d){
          if (!badge) return;
          if (d.unread > 0) { badge.style.display = 'flex'; badge.textContent = d.unread > 9 ? '9+' : d.unread; }
          else { badge.style.display = 'none'; }
          if (panel.classList.contains('open')) renderItems(d.items || []);
          
          // Check for new notifications
          if(d.items && d.items.length > 0) {
              var latest = d.items[0];
              if (latest.id > maxSeenNotifId && !latest.is_read) {
                  showLiveNotif(latest);
                  maxSeenNotifId = latest.id;
                  localStorage.setItem('maxSeenNotifId', maxSeenNotifId);
              }
          }
        })
        .catch(function(){ /* silent — next poll will retry */ });
    }
    // Initialize maxSeenNotifId to avoid triggering alerts for old unread notifications on first load
    fetch(url + '?ajax=1', { headers: { 'X-Requested-With': 'XMLHttpRequest' } }).then(function(r){return r.json()}).then(function(d){
        if(d.items && d.items.length > 0 && maxSeenNotifId === 0) {
            maxSeenNotifId = d.items[0].id;
            localStorage.setItem('maxSeenNotifId', maxSeenNotifId);
        }
    });
    setInterval(pollBadge, POLL_MS);
  }

  /* ---------- 4. Command palette (Ctrl/Cmd + K) ---------- */
  var cmdkOverlay = document.getElementById('cmdkOverlay');
  if (cmdkOverlay) {
    var cmdkInput = document.getElementById('cmdkInput');
    var cmdkList = document.getElementById('cmdkList');
    var trigger = document.getElementById('cmdkTrigger');
    var index = [];

    document.querySelectorAll('.sidebar a, .nav-links a:not(.btn):not(.theme-toggle)').forEach(function(a){
      var label = a.textContent.trim().replace(/\s+\d+$/, '');
      if (label && a.getAttribute('href')) index.push({ label: label, href: a.getAttribute('href') });
    });
    // de-duplicate by href
    var seen = {};
    index = index.filter(function(i){ if (seen[i.href]) return false; seen[i.href] = true; return true; });

    function renderList(items){
      if (!items.length) { cmdkList.innerHTML = '<div class="cmdk-empty">No matching page.</div>'; return; }
      cmdkList.innerHTML = items.map(function(i, n){
        return '<div class="cmdk-item' + (n === 0 ? ' active' : '') + '" data-href="' + i.href + '">' + i.label + '<span>Go \u21B5</span></div>';
      }).join('');
    }

    function open(){
      cmdkOverlay.classList.add('open');
      cmdkInput.value = '';
      renderList(index);
      setTimeout(function(){ cmdkInput.focus(); }, 10);
    }
    function close(){ cmdkOverlay.classList.remove('open'); }

    if (trigger) trigger.addEventListener('click', open);
    document.addEventListener('keydown', function(e){
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); open(); }
      else if (e.key === 'Escape') close();
    });
    cmdkOverlay.addEventListener('click', function(e){ if (e.target === cmdkOverlay) close(); });

    cmdkInput.addEventListener('input', function(){
      var q = cmdkInput.value.toLowerCase();
      renderList(index.filter(function(i){ return i.label.toLowerCase().indexOf(q) !== -1; }));
    });
    cmdkList.addEventListener('click', function(e){
      var item = e.target.closest('.cmdk-item');
      if (item && item.dataset.href) window.location.href = item.dataset.href;
    });
    cmdkInput.addEventListener('keydown', function(e){
      var items = Array.prototype.slice.call(cmdkList.querySelectorAll('.cmdk-item'));
      var activeIdx = items.findIndex(function(i){ return i.classList.contains('active'); });
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        if (!items.length) return;
        if (activeIdx > -1) items[activeIdx].classList.remove('active');
        var next = e.key === 'ArrowDown' ? (activeIdx + 1) % items.length : (activeIdx - 1 + items.length) % items.length;
        items[next].classList.add('active');
        items[next].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter') {
        var active = cmdkList.querySelector('.cmdk-item.active') || items[0];
        if (active && active.dataset.href) window.location.href = active.dataset.href;
      }
    });
  }
});

  /* ---------- 5. Scroll Reveal Animations ---------- */
  if (typeof IntersectionObserver !== 'undefined') {
    var observer = new IntersectionObserver(function(entries) {
      entries.forEach(function(entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1 });
    
    document.querySelectorAll('.card, .panel, .form-card, .list-row, .timeline div').forEach(function(el) {
      el.classList.add('reveal-on-scroll');
      observer.observe(el);
    });
  }

