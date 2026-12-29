(() => {
  const $ = id => document.getElementById(id);
  const path = $('path'), label = $('label'), volume = $('volume');
  const save = $('save'), browse = $('browse'), status = $('status'), level = $('level');
  let ws, context, dirty = false, pendingBrowse = null, browseTimer = null;
  function finishBrowse() {
    clearTimeout(browseTimer);
    browseTimer = null;
    pendingBrowse = null;
    browse.disabled = ws?.readyState !== WebSocket.OPEN;
  }
  function apply(s = {}) {
    if (dirty) return;
    path.value = typeof s.path === 'string' ? s.path : '';
    label.value = typeof s.label === 'string' ? s.label : '';
    volume.value = Number.isFinite(Number(s.volume)) && s.volume != null ? Number(s.volume) : 100;
    level.textContent = volume.value + '%';
  }
  [path,label,volume].forEach(el => el.addEventListener('input', () => {
    dirty = true; level.textContent = volume.value + '%';
    status.textContent = 'Unsaved changes';
  }));
  function send(msg) {
    if (ws?.readyState !== WebSocket.OPEN) return false;
    ws.send(JSON.stringify(msg)); return true;
  }
  window.connectElgatoStreamDeckSocket = (port, uuid, registerEvent, info, actionInfo) => {
    let action;
    try { action = JSON.parse(actionInfo); } catch (_) { action = {}; }
    context = action.context || uuid;
    apply(action.payload?.settings || {});
    ws = new WebSocket('ws://127.0.0.1:' + port);
    ws.onopen = () => {
      send({event:registerEvent,uuid});
      send({event:'getSettings',context});
      save.disabled = false; browse.disabled = false; status.textContent = 'Connected';
    };
    ws.onmessage = msg => {
      let data;
      try { data = JSON.parse(msg.data); } catch (_) { return; }
      if (data.event === 'sendToPropertyInspector' && data.context === context &&
          data.payload?.type === 'browseResult' && pendingBrowse !== null &&
          data.payload.requestId === pendingBrowse) {
        const result = data.payload;
        finishBrowse();
        if (typeof result.path === 'string' && result.path) {
          path.value = result.path;
          dirty = true;
          status.textContent = 'File selected — save settings to apply';
        } else if (result.error) {
          status.textContent = result.error;
        } else {
          status.textContent = dirty ? 'Unsaved changes' : 'Selection cancelled';
        }
      }
      if (data.event === 'didReceiveSettings' && data.context === context) {
        apply(data.payload?.settings || {});
        if (!dirty) status.textContent = 'Settings loaded';
      }
    };
    ws.onclose = () => { finishBrowse(); save.disabled = true; browse.disabled = true; status.textContent = 'Disconnected'; };
    ws.onerror = () => { finishBrowse(); save.disabled = true; browse.disabled = true; status.textContent = 'Connection error'; };
  };
  browse.addEventListener('click', () => {
    if (pendingBrowse !== null) return;
    const requestId = Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
    if (send({event:'sendToPlugin',context,payload:{type:'browseAudio',requestId,path:path.value.trim()}})) {
      pendingBrowse = requestId;
      browse.disabled = true;
      status.textContent = 'Choose your audio file…';
      browseTimer = setTimeout(() => {
        finishBrowse();
        status.textContent = 'Chooser did not respond — close it if open or enter the path manually';
      }, 180000);
    }
  });
  save.addEventListener('click', () => {
    if (send({event:'setSettings',context,payload:{path:path.value.trim(),label:label.value.trim(),volume:Number(volume.value)}})) {
      dirty = false; status.textContent = 'Settings sent';
    }
  });
})();
