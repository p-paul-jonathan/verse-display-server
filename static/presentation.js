// Movable, resizable, self-fitting verse panel shared by /display and /expanded.
function setupPresentation({panel, layoutStorageKey, websocketPort}) {
  const resizeHandles = panel.querySelectorAll('[data-resize-handle]');
  const liveContent = panel.querySelector('[data-live-content]');
  const isHidden = () => panel.classList.contains('hidden');

  function setPanelAdjustmentHighlight(isActive) {
    panel.classList.toggle('is-adjusting', isActive);
  }

  function clampPanelPosition(left, top) {
    return {
      left: Math.min(Math.max(0, left), Math.max(0, window.innerWidth - panel.offsetWidth)),
      top: Math.min(Math.max(0, top), Math.max(0, window.innerHeight - panel.offsetHeight)),
    };
  }

  function savePanelLayout() {
    // A hidden panel measures 0x0; never store that as the layout.
    if (isHidden()) return;
    localStorage.setItem(layoutStorageKey, JSON.stringify({
      left: panel.offsetLeft,
      top: panel.offsetTop,
      width: panel.offsetWidth,
      height: panel.offsetHeight,
    }));
  }

  let textFitFrame;

  function fitTextToPanel() {
    if (isHidden()) return;

    const textElements = [...panel.querySelectorAll('[data-fit-text]')];
    textElements.forEach((element) => {
      if (!element.dataset.baseFontSize) {
        element.dataset.baseFontSize = parseFloat(getComputedStyle(element).fontSize);
      }
    });

    const applyScale = (scale) => {
      textElements.forEach((element) => {
        element.style.fontSize = `${Number(element.dataset.baseFontSize) * scale}px`;
      });
    };
    const textFits = () => {
      const panelBounds = panel.getBoundingClientRect();
      return textElements.every((element) => {
        const bounds = element.getBoundingClientRect();
        return (
          bounds.left >= panelBounds.left &&
          bounds.right <= panelBounds.right &&
          bounds.top >= panelBounds.top &&
          bounds.bottom <= panelBounds.bottom
        );
      });
    };

    applyScale(1);
    if (textFits()) return;

    let minimum = 0.1;
    let maximum = 1;
    for (let attempt = 0; attempt < 12; attempt += 1) {
      const scale = (minimum + maximum) / 2;
      applyScale(scale);
      if (textFits()) minimum = scale;
      else maximum = scale;
    }
    applyScale(minimum);
  }

  function scheduleTextFit() {
    cancelAnimationFrame(textFitFrame);
    textFitFrame = requestAnimationFrame(fitTextToPanel);
  }

  function restorePanelLayout() {
    try {
      const savedLayout = JSON.parse(localStorage.getItem(layoutStorageKey));
      if (savedLayout) {
        panel.style.width = `${savedLayout.width}px`;
        panel.style.height = `${savedLayout.height}px`;
        const position = clampPanelPosition(savedLayout.left, savedLayout.top);
        panel.style.left = `${position.left}px`;
        panel.style.top = `${position.top}px`;
      }
    } catch (error) {
      console.warn('Could not restore panel layout:', error);
    }
  }

  let dragOffset = null;
  let resizeState = null;

  panel.addEventListener('pointerdown', (event) => {
    if (!event.altKey || event.target.closest('[data-resize-handle]')) return;
    event.preventDefault();
    const bounds = panel.getBoundingClientRect();
    dragOffset = {x: event.clientX - bounds.left, y: event.clientY - bounds.top};
    panel.classList.add('is-dragging');
    panel.setPointerCapture(event.pointerId);
  });

  panel.addEventListener('pointermove', (event) => {
    if (!dragOffset) return;
    const position = clampPanelPosition(
      event.clientX - dragOffset.x,
      event.clientY - dragOffset.y,
    );
    panel.style.left = `${position.left}px`;
    panel.style.top = `${position.top}px`;
  });

  function finishDragging() {
    if (!dragOffset) return;
    dragOffset = null;
    panel.classList.remove('is-dragging');
    savePanelLayout();
  }

  panel.addEventListener('pointerup', finishDragging);
  panel.addEventListener('pointercancel', finishDragging);

  resizeHandles.forEach((handle) => {
    handle.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      event.stopPropagation();
      const bounds = panel.getBoundingClientRect();
      resizeState = {
        direction: handle.dataset.resizeHandle,
        startX: event.clientX,
        startY: event.clientY,
        left: bounds.left,
        top: bounds.top,
        width: bounds.width,
        height: bounds.height,
      };
      handle.setPointerCapture(event.pointerId);
    });

    handle.addEventListener('pointermove', (event) => {
      if (!resizeState) return;

      const deltaX = event.clientX - resizeState.startX;
      const deltaY = event.clientY - resizeState.startY;
      const right = resizeState.left + resizeState.width;
      const bottom = resizeState.top + resizeState.height;
      const minimumWidth = 320;
      const minimumHeight = 256;
      let {left, top, width, height} = resizeState;

      if (resizeState.direction.includes('e')) {
        width = Math.min(Math.max(minimumWidth, resizeState.width + deltaX), window.innerWidth - left);
      }
      if (resizeState.direction.includes('w')) {
        width = Math.min(Math.max(minimumWidth, resizeState.width - deltaX), right);
        left = right - width;
      }
      if (resizeState.direction.includes('s')) {
        height = Math.min(Math.max(minimumHeight, resizeState.height + deltaY), window.innerHeight - top);
      }
      if (resizeState.direction.includes('n')) {
        height = Math.min(Math.max(minimumHeight, resizeState.height - deltaY), bottom);
        top = bottom - height;
      }

      panel.style.left = `${left}px`;
      panel.style.top = `${top}px`;
      panel.style.width = `${width}px`;
      panel.style.height = `${height}px`;
    });

    function finishResizing() {
      if (!resizeState) return;
      resizeState = null;
      savePanelLayout();
    }

    handle.addEventListener('pointerup', finishResizing);
    handle.addEventListener('pointercancel', finishResizing);
  });

  new ResizeObserver(() => {
    savePanelLayout();
    scheduleTextFit();
  }).observe(panel);
  window.addEventListener('resize', () => {
    if (isHidden()) return;
    const position = clampPanelPosition(
      panel.offsetLeft,
      panel.offsetTop,
    );
    panel.style.left = `${position.left}px`;
    panel.style.top = `${position.top}px`;
    savePanelLayout();
    scheduleTextFit();
  });
  scheduleTextFit();
  restorePanelLayout();

  // Swap in the new verse without reloading, keeping the panel where it is.
  async function refresh() {
    try {
      const {html} = await fetchState();
      if (html === liveHtml) return;
      liveHtml = html;
      const wasHidden = isHidden();
      liveContent.innerHTML = html;
      panel.classList.toggle('hidden', !html.trim());
      if (wasHidden && !isHidden()) restorePanelLayout();
      fitTextToPanel();
    } catch (error) {
      console.error('Could not refresh the verse:', error);
    }
  }

  // One request at a time; the last one always sees the latest selection.
  let liveHtml = null;
  let queue = Promise.resolve();
  connectLiveUpdates(websocketPort, () => { queue = queue.then(refresh); });

  window.addEventListener('keydown', (event) => {
    if (event.key === 'Alt') setPanelAdjustmentHighlight(true);
  });
  window.addEventListener('keyup', (event) => {
    if (event.key === 'Alt') setPanelAdjustmentHighlight(false);
  });
  window.addEventListener('blur', () => setPanelAdjustmentHighlight(false));
}
