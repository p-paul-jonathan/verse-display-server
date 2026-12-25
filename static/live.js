// Live updates shared by the control page and both presentation pages.

// Identifies this page to the server, so it can skip the broadcast for a change
// it made itself. crypto.randomUUID() is unavailable over plain HTTP on a LAN.
const clientId = Math.random().toString(36).slice(2);

// Ask the current page's URL for its latest content as JSON instead of HTML.
async function fetchState(options = {}) {
  const response = await fetch(window.location.pathname, {
    ...options,
    cache: 'no-store',
    headers: {'X-Requested-With': 'fetch', 'X-Client-Id': clientId},
    signal: AbortSignal.timeout?.(10000),
  });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

// Call onUpdate whenever the selection may have changed. Pages stay open for
// hours, so reconnect after a server restart or a phone waking from sleep.
function connectLiveUpdates(port, onUpdate) {
  const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
  let socket;
  let retryTimer;
  let retryDelay = 1000;
  let hasConnected = false;

  function connect() {
    clearTimeout(retryTimer);
    socket = new WebSocket(`${protocol}://${window.location.hostname}:${port}`);
    socket.addEventListener('open', () => {
      retryDelay = 1000;
      if (hasConnected) onUpdate();
      hasConnected = true;
    });
    socket.addEventListener('message', (event) => {
      const update = JSON.parse(event.data);
      if (update.type === 'selection_updated' && update.source !== clientId) onUpdate();
    });
    socket.addEventListener('close', () => {
      retryTimer = setTimeout(connect, retryDelay);
      retryDelay = Math.min(retryDelay * 2, 10000);
    });
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) return;
    onUpdate();
    if (socket.readyState === WebSocket.CLOSED) connect();
  });

  connect();
}
