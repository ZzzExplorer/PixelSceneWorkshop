/*
 * PixelSceneWorkshop preview
 * ------------------------------------------------------------------
 * Loads exports/<scene>/scene.json + background.png + foreground.png + objects/*.png
 * and reproduces the scene without any game engine.
 *
 * What it demonstrates:
 *  - integer-only zoom (no smoothing, pixel art stays hard)
 *  - render order straight from scene.json ("renderIndex")
 *  - hover highlight (outline / bright) that only touches the hovered object
 *  - per-pixel alpha hit testing, so a table's transparent corners do not trigger it
 *  - topmost-object-first picking when sprites overlap
 *  - click -> name / objectId / eventId, pickup items can be removed
 *  - toggleable interaction areas + footprints
 */
(() => {
  'use strict';

  const DEFAULT_SCENE = new URLSearchParams(location.search).get('scene') || 'example_house';
  const state = {
    scene: null,
    baseDir: '',
    images: {},            // assetId -> HTMLImageElement
    masks: {},             // assetId -> {w,h,data}  alpha mask cache
    zoom: 1,
    hovered: null,
    selected: null,
    removed: new Set(),
    showAreas: false,
    showFootprint: false,
  };

  const canvas = document.getElementById('scene');
  const ctx = canvas.getContext('2d', { alpha: true });
  const stage = document.getElementById('stage');
  const infoEl = document.getElementById('info');
  const sceneInfoEl = document.getElementById('sceneInfo');
  const logEl = document.getElementById('log');
  const zoomLabel = document.getElementById('zoomLabel');
  const sceneSelect = document.getElementById('sceneSelect');

  // ----------------------------------------------------------------- utils
  function log(msg, hot = false) {
    const li = document.createElement('li');
    li.textContent = msg;
    if (hot) li.classList.add('hot');
    logEl.prepend(li);
    while (logEl.children.length > 40) logEl.lastChild.remove();
  }

  function loadImage(src) {
    return new Promise((resolve, reject) => {
      const im = new Image();
      im.onload = () => resolve(im);
      im.onerror = () => reject(new Error('image failed: ' + src));
      im.src = src;
    });
  }

  function alphaMask(assetId) {
    const im = state.images[assetId];
    if (!im) return null;
    if (state.masks[assetId]) return state.masks[assetId];
    const c = document.createElement('canvas');
    c.width = im.width; c.height = im.height;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.imageSmoothingEnabled = false;
    g.drawImage(im, 0, 0);
    const data = g.getImageData(0, 0, c.width, c.height).data;
    const mask = { width: c.width, height: c.height, data };
    state.masks[assetId] = mask;
    return mask;
  }

  function isOpaqueAt(obj, x, y) {
    // x, y already in sprite-local pixels
    if (x < 0 || y < 0 || x >= obj.width || y >= obj.height) return false;
    const type = obj.hitTestType || 'alpha';
    if (type === 'rectangle') return true;
    if (type === 'polygon') return true;   // fallback, polygon checked separately
    const mask = alphaMask(obj.assetId);
    if (!mask) return true;
    const px = Math.floor(x), py = Math.floor(y);
    const idx = (py * mask.width + px) * 4 + 3;
    return mask.data[idx] > 8;
  }

  function pointInPolygon(px, py, pts) {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const xi = pts[i][0], yi = pts[i][1], xj = pts[j][0], yj = pts[j][1];
      if (((yi > py) !== (yj > py)) && (px < (xj - xi) * (py - yi) / ((yj - yi) || 1e-9) + xi)) inside = !inside;
    }
    return inside;
  }

  function sortedObjects() {
    if (!state.scene) return [];
    return state.scene.objects
      .filter(o => !state.removed.has(o.objectId))
      .slice()
      .sort((a, b) => a.renderIndex - b.renderIndex);
  }

  function hitTest(worldX, worldY) {
    const list = sortedObjects();
    for (let i = list.length - 1; i >= 0; i--) {          // topmost first
      const o = list[i];
      if (!o.visible || !o.interactable) continue;
      if (o.hitArea && o.hitArea.type === 'rectangle') {
        const r = o.hitArea.rect;
        if (worldX >= r.x && worldX < r.x + r.width && worldY >= r.y && worldY < r.y + r.height) return o;
        continue;
      }
      if (o.hitArea && o.hitArea.type === 'polygon') {
        if (pointInPolygon(worldX, worldY, o.hitArea.points)) return o;
        continue;
      }
      if (!o.image) continue;
      const localX = worldX - o.x;
      const localY = worldY - o.y;
      if (isOpaqueAt(o, localX, localY)) return o;
    }
    return null;
  }

  // ---------------------------------------------------------------- render
  function render() {
    if (!state.scene) return;
    const z = state.zoom;
    const W = state.scene.imageSize.width, H = state.scene.imageSize.height;
    canvas.width = W * z;
    canvas.height = H * z;
    canvas.style.width = (W * z) + 'px';
    canvas.style.height = (H * z) + 'px';
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.setTransform(z, 0, 0, z, 0, 0);

    const bg = state.images['__background__'];
    if (bg) ctx.drawImage(bg, 0, 0);

    for (const o of sortedObjects()) {
      if (!o.visible) continue;
      const im = state.images[o.assetId];
      if (!im) continue;
      ctx.save();
      ctx.translate(o.x + o.width / 2, o.y + o.height / 2);
      if (o.flip && (o.flip.h || o.flip.v)) {
        ctx.scale(o.flip.h ? -1 : 1, o.flip.v ? -1 : 1);
      }
      ctx.drawImage(im, -o.width / 2, -o.height / 2, o.width, o.height);
      ctx.restore();
    }

    const fg = state.images['__foreground__'];
    if (fg) ctx.drawImage(fg, 0, 0);

    // highlight on top of everything so it is always visible
    if (state.hovered) drawHighlight(state.hovered, 'outline');
    if (state.selected && state.selected !== state.hovered) drawHighlight(state.selected, 'selected');

    if (state.showAreas) drawAreas();
    if (state.showFootprint) drawFootprints();
  }

  function drawHighlight(o, mode) {
    const im = state.images[o.assetId];
    if (!im) return;
    const color = mode === 'selected' ? '#7ee0c0' : (o.highlightType === 'bright' ? '#fff3b0' : '#ffd166');
    // silhouette outline: draw the alpha mask around the sprite
    const mask = alphaMask(o.assetId);
    if (!mask) return;
    const off = document.createElement('canvas');
    off.width = mask.width + 2; off.height = mask.height + 2;
    const g = off.getContext('2d');
    g.imageSmoothingEnabled = false;
    g.drawImage(im, 1, 1);
    g.globalCompositeOperation = 'source-in';
    g.fillStyle = color;
    g.fillRect(0, 0, off.width, off.height);

    const outline = document.createElement('canvas');
    outline.width = off.width; outline.height = off.height;
    const g2 = outline.getContext('2d');
    const dirs = [[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[1,-1],[-1,1],[1,1]];
    for (const [dx, dy] of dirs) g2.drawImage(off, dx, dy);

    ctx.save();
    ctx.globalAlpha = mode === 'selected' ? 0.95 : 0.85;
    ctx.drawImage(outline, o.x - 1, o.y - 1, o.width + 2, o.height + 2);
    ctx.restore();
    // repaint the sprite so the silhouette only shows up as a 1px ring
    ctx.drawImage(im, o.x, o.y, o.width, o.height);

    if (o.highlightType === 'bright' && mode !== 'selected') {
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.35;
      ctx.drawImage(im, o.x, o.y, o.width, o.height);
      ctx.restore();
    }
  }

  function drawAreas() {
    ctx.save();
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 2]);
    for (const o of sortedObjects()) {
      if (!o.interactable) continue;
      ctx.strokeStyle = 'rgba(126,224,192,0.85)';
      if (o.hitArea && o.hitArea.type === 'rectangle') {
        const r = o.hitArea.rect;
        ctx.strokeRect(r.x + 0.5, r.y + 0.5, r.width - 1, r.height - 1);
      } else if (o.hitArea && o.hitArea.type === 'polygon') {
        ctx.beginPath();
        o.hitArea.points.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]));
        ctx.closePath();
        ctx.stroke();
      } else if (o.image) {
        ctx.strokeRect(o.x + 0.5, o.y + 0.5, o.width - 1, o.height - 1);
        // tint only the opaque pixels so the area really is visible as alpha test
        const mask = alphaMask(o.assetId);
        if (mask) {
          const c = document.createElement('canvas');
          c.width = mask.width; c.height = mask.height;
          const g = c.getContext('2d');
          g.drawImage(state.images[o.assetId], 0, 0);
          g.globalCompositeOperation = 'source-in';
          g.fillStyle = 'rgba(126,224,192,0.22)';
          g.fillRect(0, 0, c.width, c.height);
          ctx.drawImage(c, o.x, o.y);
        }
      }
    }
    ctx.restore();
  }

  function drawFootprints() {
    ctx.save();
    ctx.strokeStyle = 'rgba(255,209,102,0.9)';
    ctx.lineWidth = 1;
    for (const o of sortedObjects()) {
      const f = o.footprint;
      if (!f) continue;
      const fx = o.x + (o.width / 2 - (f.width || 16) / 2) + ((f.x || 0) - o.width / 2 + (f.width || 0) / 2);
      ctx.strokeRect(o.x + (f.x || 0) + 0.5, o.y + o.height - (f.height || 16) + 0.5,
                     (f.width || 16) - 1, (f.height || 16) - 1);
    }
    ctx.restore();
  }

  // ------------------------------------------------------------------ info
  function showInfo(o) {
    if (!o) {
      infoEl.className = 'empty';
      infoEl.textContent = '未选中对象';
      return;
    }
    infoEl.className = '';
    const rows = [
      ['objectId', o.objectId],
      ['displayName', o.name],
      ['eventId', o.eventId || '—'],
      ['interactionType', o.interactionType],
      ['highlightType', o.highlightType],
      ['hitTestType', o.hitTestType],
      ['layer', o.layer],
      ['assetId', o.assetId],
      ['position', `${o.x}, ${o.y}  (${o.width}x${o.height})`],
      ['条件 conditionId', o.conditionId || '—'],
      ['可重复 repeatable', String(o.repeatable)],
      ['stateId', o.stateId],
    ];
    infoEl.innerHTML = `<div class="title">${o.name || o.objectId}</div>
      <div style="margin-bottom:8px">
        <span class="tag">${o.layer}</span>
        <span class="tag">${o.interactionType}</span>
        <span class="tag">${o.highlightType}</span>
      </div>
      <table>${rows.map(([k, v]) => `<tr><td class="k">${k}</td><td class="v">${v ?? ''}</td></tr>`).join('')}</table>`;
  }

  function showSceneInfo() {
    const s = state.scene;
    const rows = [
      ['场景编号', s.sceneId],
      ['场景名称', s.sceneName],
      ['尺寸', `${s.imageSize.width} x ${s.imageSize.height} px`],
      ['网格', `${s.mapSize.tilesW} x ${s.mapSize.tilesH} tiles @ ${s.tileSize}px`],
      ['对象数', `${s.objects.length}`],
      ['可交互', `${s.objects.filter(o => o.interactable).length}`],
      ['导出时间', s.generatedAt],
    ];
    sceneInfoEl.innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('');
  }

  // ---------------------------------------------------------------- events
  function worldFromEvent(ev) {
    const rect = canvas.getBoundingClientRect();
    const x = (ev.clientX - rect.left) / state.zoom;
    const y = (ev.clientY - rect.top) / state.zoom;
    return { x, y };
  }

  canvas.addEventListener('mousemove', (ev) => {
    const { x, y } = worldFromEvent(ev);
    const hit = hitTest(x, y);
    document.getElementById('hint').textContent =
      `(${Math.floor(x)}, ${Math.floor(y)})  ${hit ? '→ ' + hit.name + ' · ' + hit.objectId + ' · event=' + (hit.eventId || '—') : '无对象'}`;
    if (hit !== state.hovered) {
      state.hovered = hit;
      canvas.style.cursor = hit ? 'pointer' : 'default';
      render();
    }
  });

  canvas.addEventListener('mouseleave', () => {
    if (state.hovered) {
      state.hovered = null;
      canvas.style.cursor = 'default';
      render();
    }
  });

  canvas.addEventListener('click', (ev) => {
    const { x, y } = worldFromEvent(ev);
    const hit = hitTest(x, y);
    state.selected = hit;
    showInfo(hit);
    if (!hit) return;
    log(`点击 ${hit.name} · ${hit.objectId} · event=${hit.eventId || '—'}`, true);
    if ((hit.interactionType === 'pickup') && hit.repeatable === false) {
      // one-shot pickups disappear from the scene
      state.removed.add(hit.objectId);
      state.selected = null;
      state.hovered = null;
      showInfo(null);
      document.getElementById('hint').textContent =
        `已拾取 ${hit.name} · ${hit.objectId}（已从场景移除，点“重置场景”恢复）`;
      render();
      log(`拾取 ${hit.name} → 已从场景移除 (${hit.objectId})`, true);
    }
  });

  function setZoom(z) {
    state.zoom = Math.max(1, Math.min(6, z));
    zoomLabel.textContent = state.zoom + 'x';
    render();
  }

  document.getElementById('zoomIn').onclick = () => setZoom(state.zoom + 1);
  document.getElementById('zoomOut').onclick = () => setZoom(state.zoom - 1);
  document.getElementById('zoomFit').onclick = () => {
    const avail = stage.clientWidth - 40;
    setZoom(Math.max(1, Math.floor(avail / state.scene.imageSize.width)));
  };
  document.getElementById('showAreas').onchange = (e) => { state.showAreas = e.target.checked; render(); };
  document.getElementById('showFootprint').onchange = (e) => { state.showFootprint = e.target.checked; render(); };
  document.getElementById('reset').onclick = () => boot(sceneSelect.value || DEFAULT_SCENE);

  canvas.addEventListener('wheel', (ev) => {
    if (!ev.ctrlKey && !ev.metaKey) return;
    ev.preventDefault();
    setZoom(state.zoom + (ev.deltaY < 0 ? 1 : -1));
  }, { passive: false });

  // ------------------------------------------------------------------ boot
  async function boot(sceneId) {
    try {
      state.scene = null;
      state.images = {};
      state.masks = {};
      state.removed = new Set();
      state.hovered = null;
      state.selected = null;
      showInfo(null);
      logEl.innerHTML = '';

      state.baseDir = `../exports/${sceneId}/`;
      const resp = await fetch(state.baseDir + 'scene.json', { cache: 'no-store' });
      if (!resp.ok) throw new Error(`scene.json ${resp.status}`);
      const scene = await resp.json();
      state.scene = scene;

      const jobs = [
        loadImage(state.baseDir + scene.backgroundImage).then(im => state.images['__background__'] = im),
        loadImage(state.baseDir + scene.foregroundImage).then(im => state.images['__foreground__'] = im).catch(() => {}),
      ];
      for (const o of scene.objects) {
        if (!o.image || state.images[o.assetId]) continue;
        jobs.push(loadImage(state.baseDir + o.image).then(im => { state.images[o.assetId] = im; }).catch(() => {}));
      }
      await Promise.all(jobs);

      sceneSelect.value = sceneId;
      showSceneInfo();
      document.getElementById('zoomFit').click();
      log(`载入场景 ${scene.sceneId} · ${scene.objects.length} 个对象`);
    } catch (err) {
      log('载入失败: ' + err.message, true);
      infoEl.className = 'empty';
      infoEl.textContent = '载入失败：' + err.message + '\n请用 start_preview.bat 启动本地 HTTP 服务后访问。';
    }
  }

  async function initSceneList() {
    let scenes = [DEFAULT_SCENE];
    try {
      const r = await fetch('../exports/index.json', { cache: 'no-store' });
      if (r.ok) {
        const data = await r.json();
        scenes = data.scenes.map(s => s.sceneId);
      }
    } catch (e) { /* fall back to the default scene */ }
    sceneSelect.innerHTML = scenes.map(s => `<option value="${s}">${s}</option>`).join('');
    if (!scenes.includes(DEFAULT_SCENE) && scenes.length) sceneSelect.value = scenes[0];
  }

  (async () => {
    await initSceneList();
    boot(sceneSelect.value || DEFAULT_SCENE);
  })();
})();
