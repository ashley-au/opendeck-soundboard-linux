(() => {
  const $ = id => document.getElementById(id);
  const path = $('path'), label = $('label'), volume = $('volume');
  const save = $('save'), status = $('status'), level = $('level');
  let ws, context, dirty = false;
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
      save.disabled = false; status.textContent = 'Connected';
    };
    ws.onmessage = msg => {
      let data;
      try { data = JSON.parse(msg.data); } catch (_) { return; }
      if (data.event === 'didReceiveSettings' && data.context === context) {
        apply(data.payload?.settings || {});
        if (!dirty) status.textContent = 'Settings loaded';
      }
    };
    ws.onclose = () => { save.disabled = true; status.textContent = 'Disconnected'; };
    ws.onerror = () => { save.disabled = true; status.textContent = 'Connection error'; };
  };
  save.addEventListener('click', () => {
    if (send({event:'setSettings',context,payload:{path:path.value.trim(),label:label.value.trim(),volume:Number(volume.value)}})) {
      dirty = false; status.textContent = 'Settings sent';
    }
  });
})();
