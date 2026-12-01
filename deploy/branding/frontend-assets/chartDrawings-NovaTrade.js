/* NovaTrade Interactive Chart Drawing Editor, Custom Fibonacci & Breakout Alerts */

export const DEFAULT_FIB_LEVELS = [
  { ratio: 0, enabled: true, color: '#787b86' },
  { ratio: 0.236, enabled: true, color: '#f44336' },
  { ratio: 0.382, enabled: true, color: '#ff9800' },
  { ratio: 0.5, enabled: true, color: '#4caf50' },
  { ratio: 0.618, enabled: true, color: '#2196f3' },
  { ratio: 0.786, enabled: true, color: '#9c27b0' },
  { ratio: 1, enabled: true, color: '#787b86' },
  { ratio: 1.272, enabled: false, color: '#00bcd4' },
  { ratio: 1.618, enabled: false, color: '#e91e63' },
];

const COLOR_SWATCHES = ['#5b8cff', '#52c41a', '#faad14', '#f44336', '#2196f3', '#9c27b0', '#e91e63', '#00bcd4'];

const I18N = {
  tr: {
    editDrawing: 'Çizimi Düzenle',
    alertsTab: 'Alarmlar',
    manageTitle: 'Çizimler ve Alarmlar',
    autoFit: 'Skalayı Sığdır',
    editBtn: 'Düzenle',
    alertBtn: 'Alarm Kur',
    lockBtn: 'Kilitle',
    unlockBtn: 'Kilidi Aç',
    deleteBtn: 'Sil',
    labelField: 'Etiket / İsim',
    labelPlaceholder: 'Örn: Ana Direnç, Altın Oran...',
    colorField: 'Renk',
    widthField: 'Kalınlık',
    styleField: 'Çizgi Stili',
    solid: 'Düz',
    dashed: 'Kesikli',
    locked: 'Sabitle (Kilitle)',
    visible: 'Grafikte Göster',
    extendLines: 'Çizgileri Tam Genişlet',
    showPrices: 'Seviye Fiyatlarını Göster',
    showPercents: 'Yüzde Oranlarını Göster',
    coordsTitle: 'Koordinatlar (Fiyat)',
    pointLabel: 'Nokta',
    fibTitle: 'Fibonacci Seviyeleri',
    addLevel: '+ Seviye Ekle',
    resetLevels: 'Varsayılana Sıfırla',
    save: 'Kaydet',
    cancel: 'İptal',
    close: 'Kapat',
    createAlertTitle: 'Yeni Kırılım / Seviye Alarmı',
    targetField: 'Alarm Hedefi',
    targetLine: 'Çizgi / Trend Çizgisi',
    zoneUpper: 'Üst Bant',
    zoneLower: 'Alt Bant',
    zoneEnter: 'Bölge İçi / Giriş',
    fibSelectHint: 'Alarm kurulacak Fibonacci seviyelerini seçin:',
    conditionField: 'Koşul',
    condCrossAbove: 'Yukarı Kırılım (Fiyat Üzerine Çıkınca)',
    condCrossBelow: 'Aşağı Kırılım (Fiyat Altına İnince)',
    condCrossAny: 'Her İki Yön Kırılım',
    condTouch: 'Temas / Bölgeye Giriş',
    evalModeField: 'Değerlendirme',
    evalRealtime: 'Anlık Fiyat (Gerçek Zamanlı)',
    evalCandleClose: 'Mum Kapanışı',
    freqField: 'Sıklık',
    freqOnce: 'Tek Seferlik',
    freqEveryBar: 'Her Kırılımda (Sürekli)',
    tolField: 'Tolerans (%)',
    channelsField: 'Bildirim Kanalları',
    chBrowser: 'Uygulama İçi Zil',
    chTelegram: 'Telegram',
    chDiscord: 'Discord',
    chEmail: 'E-posta',
    chWebhook: 'Webhook',
    telegramTarget: 'Telegram Chat ID (boşsa profil ayarı kullanılır)',
    discordTarget: 'Discord Webhook URL (boşsa profil ayarı kullanılır)',
    emailTarget: 'E-posta Adresi (boşsa profil ayarı kullanılır)',
    webhookTarget: 'Webhook URL (boşsa profil ayarı kullanılır)',
    noteField: 'Alarm Notu (İsteğe Bağlı)',
    notePlaceholder: 'Örn: Kırılım onaylanırsa long ara...',
    createAlertBtn: 'Alarmı Oluştur',
    existingAlerts: 'Mevcut Alarmlar',
    noAlerts: 'Bu çizim için henüz alarm yok.',
    noDrawings: 'Bu sembol ve zaman diliminde kayıtlı çizim yok.',
    allAlertsTitle: 'Sembol Alarmları',
    pause: 'Duraklat',
    resume: 'Etkinleştir',
    test: 'Test Et',
    active: 'Aktif',
    paused: 'Duraklatıldı',
    triggered: 'Tetiklendi',
    savedToast: 'Çizim güncellendi',
    alertCreatedToast: 'Alarm oluşturuldu',
    alertDeletedToast: 'Alarm silindi',
    testResultToast: 'Test bildirimi gönderildi',
    selectFibWarning: 'En az bir Fibonacci seviyesi seçin',
    ratioPlaceholder: 'Örn: 0.705',
  },
  en: {
    editDrawing: 'Edit Drawing',
    alertsTab: 'Alerts',
    manageTitle: 'Drawings & Alerts',
    autoFit: 'Auto-Fit Scale',
    editBtn: 'Edit',
    alertBtn: 'Add Alert',
    lockBtn: 'Lock',
    unlockBtn: 'Unlock',
    deleteBtn: 'Delete',
    labelField: 'Label',
    labelPlaceholder: 'e.g. Major Resistance, Golden Pocket...',
    colorField: 'Color',
    widthField: 'Line Width',
    styleField: 'Line Style',
    solid: 'Solid',
    dashed: 'Dashed',
    locked: 'Lock Position',
    visible: 'Visible on Chart',
    extendLines: 'Extend Lines Full Width',
    showPrices: 'Show Level Prices',
    showPercents: 'Show Level Percentages',
    coordsTitle: 'Coordinates (Price)',
    pointLabel: 'Point',
    fibTitle: 'Fibonacci Levels',
    addLevel: '+ Add Level',
    resetLevels: 'Reset Defaults',
    save: 'Save',
    cancel: 'Cancel',
    close: 'Close',
    createAlertTitle: 'New Breakout / Level Alert',
    targetField: 'Target',
    targetLine: 'Line / Trendline',
    zoneUpper: 'Upper Band',
    zoneLower: 'Lower Band',
    zoneEnter: 'Inside / Enter Zone',
    fibSelectHint: 'Select Fibonacci level(s) to alert on:',
    conditionField: 'Condition',
    condCrossAbove: 'Cross Above (Breakout Up)',
    condCrossBelow: 'Cross Below (Breakdown)',
    condCrossAny: 'Cross Either Direction',
    condTouch: 'Touch / Enter Zone',
    evalModeField: 'Evaluation',
    evalRealtime: 'Realtime Price',
    evalCandleClose: 'Candle Close',
    freqField: 'Frequency',
    freqOnce: 'Once',
    freqEveryBar: 'Every Crossing',
    tolField: 'Tolerance (%)',
    channelsField: 'Notification Channels',
    chBrowser: 'In-App Bell',
    chTelegram: 'Telegram',
    chDiscord: 'Discord',
    chEmail: 'Email',
    chWebhook: 'Webhook',
    telegramTarget: 'Telegram Chat ID (optional override)',
    discordTarget: 'Discord Webhook URL (optional override)',
    emailTarget: 'Email Address (optional override)',
    webhookTarget: 'Webhook URL (optional override)',
    noteField: 'Note (Optional)',
    notePlaceholder: 'e.g. Look for breakout confirmation...',
    createAlertBtn: 'Create Alert',
    existingAlerts: 'Existing Alerts',
    noAlerts: 'No alerts attached to this drawing yet.',
    noDrawings: 'No saved drawings for this symbol & timeframe yet.',
    allAlertsTitle: 'Symbol Alerts',
    pause: 'Pause',
    resume: 'Resume',
    test: 'Test',
    active: 'Active',
    paused: 'Paused',
    triggered: 'Triggered',
    savedToast: 'Drawing updated',
    alertCreatedToast: 'Alert created',
    alertDeletedToast: 'Alert deleted',
    testResultToast: 'Test notification sent',
    selectFibWarning: 'Select at least one Fibonacci level',
    ratioPlaceholder: 'e.g. 0.705',
  },
};

function getStrings(locale) {
  return String(locale || '').toLowerCase().startsWith('tr') ? I18N.tr : I18N.en;
}

function esc(val) {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function hexToRgba(hex, alpha) {
  const s = String(hex || '').trim().replace('#', '');
  if (/^[0-9a-f]{6}$/i.test(s)) {
    const r = parseInt(s.slice(0, 2), 16);
    const g = parseInt(s.slice(2, 4), 16);
    const b = parseInt(s.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }
  return `rgba(91, 140, 255, ${alpha})`;
}

export function cloneDefaultFibLevels() {
  return DEFAULT_FIB_LEVELS.map((l) => ({ ...l }));
}

export function normalizeFibLevels(levels) {
  if (!Array.isArray(levels) || !levels.length) return cloneDefaultFibLevels();
  const seen = new Set();
  const out = [];
  for (const lv of levels) {
    if (!lv || typeof lv !== 'object') continue;
    const ratio = Number(lv.ratio);
    if (!Number.isFinite(ratio)) continue;
    const rounded = Math.round(ratio * 1e6) / 1e6;
    if (seen.has(rounded)) continue;
    seen.add(rounded);
    out.push({
      ratio: rounded,
      enabled: lv.enabled !== false,
      color: String(lv.color || '#2196f3').trim() || '#2196f3',
    });
  }
  return out.length ? out.sort((a, b) => a.ratio - b.ratio) : cloneDefaultFibLevels();
}

export function computeFibPrice(points, ratio) {
  if (!Array.isArray(points) || points.length < 2) return null;
  const y0 = Number(points[0]?.value);
  const y1 = Number(points[1]?.value);
  const r = Number(ratio);
  if (!Number.isFinite(y0) || !Number.isFinite(y1) || !Number.isFinite(r)) return null;
  return y1 + (y0 - y1) * r;
}

function fmtPrice(val, precision = 2) {
  const num = Number(val);
  if (!Number.isFinite(num)) return '--';
  const p = Math.max(0, Math.min(8, Number.isFinite(Number(precision)) ? Number(precision) : 2));
  return num.toFixed(p);
}

let overlaysRegistered = false;

export function registerNovaTradeOverlays(registerOverlay) {
  if (typeof registerOverlay !== 'function') return;

  // Custom editable Fibonacci retracement / extension overlay
  registerOverlay({
    name: 'ntFibonacci',
    totalStep: 3,
    lock: false,
    needDefaultPointFigure: true,
    needDefaultXAxisFigure: true,
    needDefaultYAxisFigure: true,
    createPointFigures: ({ coordinates, bounding, overlay, precision, yAxis }) => {
      if (!coordinates || coordinates.length === 0) return [];
      const points = overlay?.points || [];
      const ext = overlay?.extendData || {};
      const width = bounding?.width || 800;
      const lineWidth = Math.max(1, Number(ext.lineWidth || 1));
      const isDashed = ext.lineStyle === 'dashed';
      const showPrices = ext.showPrices !== false;
      const showPercents = ext.showPercents !== false;
      const extendLines = ext.extendLines !== false;
      const alertSet = new Set(
        Array.isArray(ext.alertLevels) ? ext.alertLevels.map((v) => Math.round(Number(v) * 1e6) / 1e6) : []
      );

      if (coordinates.length === 1 || points.length < 2 || !Number.isFinite(Number(points[0]?.value)) || !Number.isFinite(Number(points[1]?.value))) {
        return [{
          type: 'line',
          attrs: { coordinates: [{ x: 0, y: coordinates[0].y }, { x: width, y: coordinates[0].y }] },
          styles: { style: isDashed ? 'dashed' : 'solid', color: ext.color || '#2196f3', size: lineWidth, dashedValue: [6, 4] },
        }];
      }

      const levels = normalizeFibLevels(ext.fibLevels).filter((l) => l.enabled);
      const y0Px = coordinates[0].y;
      const y1Px = coordinates[1].y;
      const dyPx = y0Px - y1Px;
      const y0Val = Number(points[0].value);
      const y1Val = Number(points[1].value);
      const dyVal = y0Val - y1Val;
      const inCandle = yAxis && typeof yAxis.isInCandle === 'function' ? yAxis.isInCandle() : true;
      const dec = inCandle ? (precision?.price ?? 2) : (precision?.excludePriceVolumeMax ?? 2);

      const xStart = extendLines ? 0 : Math.min(coordinates[0].x, coordinates[1].x);
      const xEnd = extendLines ? width : Math.max(coordinates[0].x, coordinates[1].x);
      const textX = Math.max(4, xStart + 6);

      const figures = [];

      // Anchor diagonal guide line
      figures.push({
        type: 'line',
        attrs: { coordinates: [coordinates[0], coordinates[1]] },
        styles: { style: 'dashed', color: 'rgba(148,163,184,0.45)', size: 1, dashedValue: [4, 4] },
      });

      // Subtle zone fills between consecutive enabled levels
      const computed = levels.map((lv) => ({
        ...lv,
        y: y1Px + dyPx * lv.ratio,
        price: y1Val + dyVal * lv.ratio,
      }));

      for (let i = 0; i < computed.length - 1; i += 1) {
        const a = computed[i];
        const b = computed[i + 1];
        const top = Math.min(a.y, b.y);
        const h = Math.abs(b.y - a.y);
        if (h > 0.5) {
          figures.push({
            type: 'rect',
            isCheckEvent: false,
            attrs: { x: xStart, y: top, width: Math.max(1, xEnd - xStart), height: h },
            styles: { style: 'fill', color: hexToRgba(b.color || ext.color || '#2196f3', 0.06) },
          });
        }
      }

      for (const lv of computed) {
        const color = lv.color || ext.color || '#2196f3';
        const roundedRatio = Math.round(lv.ratio * 1e6) / 1e6;
        const hasBell = alertSet.has(roundedRatio);
        figures.push({
          type: 'line',
          attrs: { coordinates: [{ x: xStart, y: lv.y }, { x: xEnd, y: lv.y }] },
          styles: {
            style: isDashed ? 'dashed' : 'solid',
            color,
            size: hasBell ? Math.max(lineWidth, 1.5) : lineWidth,
            dashedValue: [6, 4],
          },
        });
        const parts = [];
        if (showPercents) parts.push(`${(lv.ratio * 100).toFixed(1)}%`);
        if (showPrices) parts.push(`(${Number(lv.price).toFixed(dec)})`);
        if (hasBell) parts.push('🔔');
        if (ext.label && lv.ratio === computed[computed.length - 1]?.ratio) {
          parts.unshift(`[${ext.label}]`);
        }
        if (parts.length) {
          figures.push({
            type: 'text',
            isCheckEvent: false,
            attrs: { x: textX, y: lv.y - 2, text: parts.join(' '), baseline: 'bottom' },
            styles: { color, size: 11, weight: hasBell ? 'bold' : 'normal', backgroundColor: 'transparent' },
          });
        }
      }

      return figures;
    },
  });

  // Enhanced rectangle supporting custom color/width/dashed/label/alert badge
  registerOverlay({
    name: 'qdRectangle',
    totalStep: 3,
    lock: false,
    needDefaultPointFigure: true,
    needDefaultXAxisFigure: true,
    needDefaultYAxisFigure: true,
    createPointFigures: ({ coordinates, overlay }) => {
      if (!coordinates?.[0] || !coordinates?.[1]) return [];
      const ext = overlay?.extendData || {};
      const borderColor = ext.color || '#5b8cff';
      const lineWidth = Math.max(1, Number(ext.lineWidth || 1));
      const isDashed = ext.lineStyle === 'dashed';
      const x = Math.min(coordinates[0].x, coordinates[1].x);
      const y = Math.min(coordinates[0].y, coordinates[1].y);
      const width = Math.abs(coordinates[1].x - coordinates[0].x);
      const height = Math.abs(coordinates[1].y - coordinates[0].y);
      const figures = [
        {
          type: 'rect',
          attrs: { x, y, width, height },
          styles: {
            style: 'stroke_fill',
            color: hexToRgba(borderColor, 0.1),
            borderColor,
            borderSize: lineWidth,
            borderStyle: isDashed ? 'dashed' : 'solid',
            borderDashedValue: [6, 4],
          },
        },
      ];
      const tag = [ext.label, ext.hasAlert ? '🔔' : ''].filter(Boolean).join(' ');
      if (tag) {
        figures.push({
          type: 'text',
          isCheckEvent: false,
          attrs: { x: x + 6, y: y - 4, text: tag, baseline: 'bottom' },
          styles: { color: borderColor, size: 11, weight: 'bold', backgroundColor: 'transparent' },
        });
      }
      return figures;
    },
  });

  // Enhanced arrow supporting custom color/width/dashed/label/alert badge
  registerOverlay({
    name: 'qdArrow',
    totalStep: 3,
    lock: false,
    needDefaultPointFigure: true,
    needDefaultXAxisFigure: true,
    needDefaultYAxisFigure: true,
    createPointFigures: ({ coordinates, overlay }) => {
      if (!coordinates?.[0] || !coordinates?.[1]) return [];
      const ext = overlay?.extendData || {};
      const color = ext.color || '#5b8cff';
      const size = Math.max(1, Number(ext.lineWidth || 1.5));
      const isDashed = ext.lineStyle === 'dashed';
      const t = coordinates[0];
      const a = coordinates[1];
      const ang = Math.atan2(a.y - t.y, a.x - t.x);
      const head = 10;
      const f = { x: a.x - head * Math.cos(ang - Math.PI / 6), y: a.y - head * Math.sin(ang - Math.PI / 6) };
      const m = { x: a.x - head * Math.cos(ang + Math.PI / 6), y: a.y - head * Math.sin(ang + Math.PI / 6) };
      const lineStyle = { style: isDashed ? 'dashed' : 'solid', color, size, dashedValue: [6, 4] };
      const figures = [
        { type: 'line', attrs: { coordinates: [t, a] }, styles: lineStyle },
        { type: 'line', attrs: { coordinates: [a, f] }, styles: { style: 'solid', color, size } },
        { type: 'line', attrs: { coordinates: [a, m] }, styles: { style: 'solid', color, size } },
      ];
      const tag = [ext.label, ext.hasAlert ? '🔔' : ''].filter(Boolean).join(' ');
      if (tag) {
        figures.push({
          type: 'text',
          isCheckEvent: false,
          attrs: { x: (t.x + a.x) / 2, y: (t.y + a.y) / 2 - 6, text: tag, baseline: 'bottom' },
          styles: { color, size: 11, weight: 'bold', backgroundColor: 'transparent' },
        });
      }
      return figures;
    },
  });

  overlaysRegistered = true;
}

export function resetChartPriceScale(chart) {
  if (!chart) return;
  try {
    if (typeof chart.setPaneOptions === 'function') {
      chart.setPaneOptions({ id: 'candle_pane', axisOptions: { name: 'normal' } });
    }
    const store = chart._chartStore;
    const internalChart = store && typeof store.getChart === 'function' ? store.getChart() : null;
    const candlePane = internalChart && typeof internalChart.getDrawPaneById === 'function'
      ? internalChart.getDrawPaneById('candle_pane')
      : null;
    const axisComp = candlePane && typeof candlePane.getAxisComponent === 'function'
      ? candlePane.getAxisComponent()
      : null;
    if (axisComp && typeof axisComp.setAutoCalcTickFlag === 'function') {
      axisComp.setAutoCalcTickFlag(true);
    }
    if (internalChart && typeof internalChart.adjustPaneViewport === 'function') {
      internalChart.adjustPaneViewport(false, true, true, true, true);
    }
    if (typeof chart.scrollToRealTime === 'function') {
      chart.scrollToRealTime();
    }
  } catch {
    // Non-critical fallback
  }
}

export function attachDrawingManager({
  getChart,
  getRootEl,
  getContext,
  getTheme,
  getApiClient,
  getLocale,
  getPrecision,
  onOverlayIdsChange,
}) {
  const drawingMap = new Map(); // overlayId -> drawingRecord
  let selectedOverlayId = null;
  let lastScopeKey = '';
  let scopeLoadSeq = 0;
  let destroyed = false;

  let toastEl = null;
  let toastTimer = null;
  let floatingBarEl = null;
  let modalBackdropEl = null;
  let alertCountBadgeEl = null;
  let toolbarBound = false;

  const isDark = () => String(getTheme() || '').toLowerCase() === 'dark';
  const t = (key) => getStrings(getLocale())[key] || key;

  function showToast(message, isErr = false) {
    const root = getRootEl();
    if (!root) return;
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'nt-draw-toast';
      root.appendChild(toastEl);
    }
    toastEl.textContent = message;
    toastEl.className = `nt-draw-toast ${isDark() ? 'nt-dark' : 'nt-light'} ${isErr ? 'nt-err' : 'nt-ok'} nt-visible`;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      if (toastEl) toastEl.classList.remove('nt-visible');
    }, 2600);
  }

  function syncOverlayIds() {
    if (typeof onOverlayIdsChange === 'function') {
      onOverlayIdsChange(Array.from(drawingMap.keys()));
    }
    updateAlertBadge();
  }

  function updateAlertBadge() {
    if (!alertCountBadgeEl) return;
    let activeCount = 0;
    for (const rec of drawingMap.values()) {
      for (const a of (rec.alerts || [])) {
        if (a.status === 'active') activeCount += 1;
      }
    }
    alertCountBadgeEl.textContent = activeCount > 0 ? String(activeCount) : '';
    alertCountBadgeEl.style.display = activeCount > 0 ? 'flex' : 'none';
  }

  function buildStylesForOverlay(rec) {
    const st = rec.styles || {};
    const color = st.color || '#5b8cff';
    const size = Math.max(1, Number(st.lineWidth || 1.5));
    const dashed = st.lineStyle === 'dashed';
    return {
      line: {
        color,
        size,
        style: dashed ? 'dashed' : 'solid',
        dashedValue: [6, 4],
      },
      rect: {
        color: hexToRgba(color, 0.1),
        borderColor: color,
        borderSize: size,
        borderStyle: dashed ? 'dashed' : 'solid',
        borderDashedValue: [6, 4],
      },
      polygon: {
        color: hexToRgba(color, 0.1),
        borderColor: color,
        borderSize: size,
      },
    };
  }

  function buildExtendData(rec) {
    const alerts = Array.isArray(rec.alerts) ? rec.alerts : [];
    const activeAlerts = alerts.filter((a) => a.status === 'active');
    const st = rec.styles || {};
    return {
      isDrawing: true,
      drawingId: rec.id || null,
      label: rec.label || '',
      color: st.color || (rec.tool_type === 'ntFibonacci' ? '#2196f3' : '#5b8cff'),
      lineWidth: Number(st.lineWidth || 1.5),
      lineStyle: st.lineStyle || 'solid',
      extendLines: st.extendLines !== false,
      showPrices: st.showPrices !== false,
      showPercents: st.showPercents !== false,
      fibLevels: rec.tool_type === 'ntFibonacci' ? normalizeFibLevels(rec.fib_levels) : [],
      alertLevels: activeAlerts.filter((a) => a.fib_level != null).map((a) => Number(a.fib_level)),
      hasAlert: activeAlerts.length > 0,
    };
  }

  function applyRecordToChart(overlayId, rec) {
    const chart = getChart();
    if (!chart || !overlayId || !rec) return;
    try {
      chart.overrideOverlay({
        id: overlayId,
        points: rec.points,
        lock: Boolean(rec.locked),
        visible: rec.visible !== false,
        styles: buildStylesForOverlay(rec),
        extendData: buildExtendData(rec),
      });
    } catch {
      // ignore if chart already disposed
    }
  }

  function getScope() {
    const ctx = getContext() || {};
    return {
      market: String(ctx.market || 'Crypto').trim() || 'Crypto',
      symbol: String(ctx.symbol || '').trim(),
      timeframe: String(ctx.timeframe || '1H').trim() || '1H',
      exchange_id: String(ctx.exchangeId || '').trim(),
      market_type: String(ctx.marketType || 'spot').trim() || 'spot',
    };
  }

  async function apiRequest(opts) {
    const ft = getApiClient();
    const res = await ft(opts);
    if (!res || res.code !== 1) {
      throw new Error(res?.msg || 'API request failed');
    }
    return res.data;
  }

  async function persistNewOrMovedOverlay(overlay, { isMove = false } = {}) {
    const scope = getScope();
    if (!scope.symbol || !overlay || !overlay.id) return;
    const points = Array.isArray(overlay.points)
      ? overlay.points
          .filter((p) => p && Number.isFinite(Number(p.value)))
          .map((p) => ({
            timestamp: p.timestamp != null ? Number(p.timestamp) : undefined,
            value: Number(p.value),
            dataIndex: p.dataIndex != null ? Number(p.dataIndex) : undefined,
          }))
      : [];
    if (!points.length) return;

    let rec = drawingMap.get(overlay.id);
    if (!rec) {
      rec = {
        id: overlay.extendData?.drawingId || null,
        client_id: String(overlay.id),
        market: scope.market,
        symbol: scope.symbol,
        exchange_id: scope.exchange_id,
        market_type: scope.market_type,
        timeframe: scope.timeframe,
        tool_type: overlay.name,
        label: overlay.extendData?.label || '',
        points,
        styles: {
          color: overlay.name === 'ntFibonacci' ? '#2196f3' : '#5b8cff',
          lineWidth: 1.5,
          lineStyle: 'solid',
          extendLines: true,
          showPrices: true,
          showPercents: true,
        },
        fib_levels: overlay.name === 'ntFibonacci' ? cloneDefaultFibLevels() : [],
        locked: Boolean(overlay.lock),
        visible: overlay.visible !== false,
        alerts: [],
      };
      drawingMap.set(overlay.id, rec);
    } else {
      rec.points = points;
    }

    try {
      const saved = await apiRequest({
        url: rec.id && isMove ? `/api/indicator/drawings/${rec.id}` : '/api/indicator/drawings',
        method: rec.id && isMove ? 'put' : 'post',
        data: {
          id: rec.id || undefined,
          client_id: rec.client_id || String(overlay.id),
          market: scope.market,
          symbol: scope.symbol,
          exchange_id: scope.exchange_id,
          market_type: scope.market_type,
          timeframe: scope.timeframe,
          tool_type: rec.tool_type,
          label: rec.label,
          points: rec.points,
          styles: rec.styles,
          fib_levels: rec.fib_levels,
          locked: Boolean(rec.locked),
          visible: rec.visible !== false,
        },
      });
      drawingMap.set(overlay.id, saved);
      applyRecordToChart(overlay.id, saved);
      syncOverlayIds();
      if (selectedOverlayId === overlay.id) renderFloatingBar();
    } catch (err) {
      console.warn('[NovaTrade] persist drawing failed:', err);
    }
  }

  function makeCallbacks() {
    return {
      onDrawEnd: (event) => {
        const ov = event?.overlay;
        if (ov) persistNewOrMovedOverlay(ov, { isMove: false });
        return false;
      },
      onPressedMoveEnd: (event) => {
        const ov = event?.overlay;
        if (ov) persistNewOrMovedOverlay(ov, { isMove: true });
        return false;
      },
      onSelected: (event) => {
        const ov = event?.overlay;
        if (ov?.id) {
          selectedOverlayId = ov.id;
          renderFloatingBar();
        }
        return false;
      },
      onDeselected: (event) => {
        const ov = event?.overlay;
        if (!ov || ov.id === selectedOverlayId) {
          setTimeout(() => {
            // Keep bar open if modal isn't focused or user clicked inside bar
            if (document.activeElement && floatingBarEl && floatingBarEl.contains(document.activeElement)) return;
            selectedOverlayId = null;
            renderFloatingBar();
          }, 120);
        }
        return false;
      },
      onDoubleClick: (event) => {
        const ov = event?.overlay;
        if (ov?.id) {
          selectedOverlayId = ov.id;
          openDrawingDialog(ov.id, 'edit');
          return true;
        }
        return false;
      },
      onRightClick: (event) => {
        if (event && typeof event.preventDefault === 'function') {
          event.preventDefault();
        }
        const ov = event?.overlay;
        if (ov?.id) {
          selectedOverlayId = ov.id;
          openDrawingDialog(ov.id, 'edit');
          return true;
        }
        return false;
      },
      onRemoved: (event) => {
        const ov = event?.overlay;
        if (ov?.id) {
          if (selectedOverlayId === ov.id) {
            selectedOverlayId = null;
            renderFloatingBar();
          }
        }
        return false;
      },
    };
  }

  function renderFloatingBar() {
    const root = getRootEl();
    const wrapper = root ? root.querySelector('.chart-wrapper') : null;
    if (!wrapper) return;
    if (!floatingBarEl) {
      floatingBarEl = document.createElement('div');
      floatingBarEl.className = 'nt-floating-draw-bar';
      wrapper.appendChild(floatingBarEl);
    }

    const rec = selectedOverlayId ? drawingMap.get(selectedOverlayId) : null;
    if (!rec) {
      floatingBarEl.style.display = 'none';
      return;
    }
    const alertCount = (rec.alerts || []).filter((a) => a.status === 'active').length;
    floatingBarEl.className = `nt-floating-draw-bar ${isDark() ? 'nt-dark' : 'nt-light'}`;
    floatingBarEl.style.display = 'flex';
    floatingBarEl.innerHTML = `
      <span class="nt-fbar-title">${esc(rec.label || rec.tool_type)}</span>
      <button type="button" class="nt-fbar-btn" data-act="edit" title="${esc(t('editBtn'))}">✏️ ${esc(t('editBtn'))}</button>
      <button type="button" class="nt-fbar-btn nt-fbar-alert" data-act="alert" title="${esc(t('alertBtn'))}">🔔 ${esc(t('alertBtn'))}${alertCount ? ` (${alertCount})` : ''}</button>
      <button type="button" class="nt-fbar-btn" data-act="lock">${rec.locked ? `🔓 ${esc(t('unlockBtn'))}` : `🔒 ${esc(t('lockBtn'))}`}</button>
      <button type="button" class="nt-fbar-btn nt-fbar-del" data-act="delete">🗑 ${esc(t('deleteBtn'))}</button>
    `;

    floatingBarEl.querySelectorAll('.nt-fbar-btn').forEach((b) => {
      b.onmousedown = (ev) => ev.preventDefault();
    });
    floatingBarEl.querySelector('[data-act="edit"]').onclick = () => openDrawingDialog(selectedOverlayId, 'edit');
    floatingBarEl.querySelector('[data-act="alert"]').onclick = () => openDrawingDialog(selectedOverlayId, 'alerts');
    floatingBarEl.querySelector('[data-act="lock"]').onclick = async () => {
      const nextLock = !rec.locked;
      rec.locked = nextLock;
      applyRecordToChart(selectedOverlayId, rec);
      renderFloatingBar();
      if (rec.id) {
        try {
          const updated = await apiRequest({
            url: `/api/indicator/drawings/${rec.id}`,
            method: 'put',
            data: { locked: nextLock },
          });
          drawingMap.set(selectedOverlayId, updated);
          renderFloatingBar();
        } catch (err) {
          showToast(err.message, true);
        }
      }
    };
    floatingBarEl.querySelector('[data-act="delete"]').onclick = () => deleteDrawingByOverlayId(selectedOverlayId);
  }

  async function deleteDrawingByOverlayId(overlayId) {
    const chart = getChart();
    const rec = drawingMap.get(overlayId);
    if (chart) {
      try {
        if (typeof chart.removeOverlay === 'function') chart.removeOverlay(overlayId);
        else if (typeof chart.removeOverlayById === 'function') chart.removeOverlayById(overlayId);
      } catch {}
    }
    drawingMap.delete(overlayId);
    if (selectedOverlayId === overlayId) {
      selectedOverlayId = null;
      renderFloatingBar();
    }
    syncOverlayIds();
    if (rec?.id) {
      try {
        await apiRequest({ url: `/api/indicator/drawings/${rec.id}`, method: 'delete' });
      } catch (err) {
        showToast(err.message, true);
      }
    }
  }

  function closeModal() {
    if (modalBackdropEl) {
      modalBackdropEl.remove();
      modalBackdropEl = null;
    }
  }

  async function openDrawingDialog(overlayId, initialTab = 'edit', prefillFibRatio = null) {
    let rec = drawingMap.get(overlayId);
    const chart = getChart();
    const chartOv = chart && typeof chart.getOverlayById === 'function' ? chart.getOverlayById(overlayId) : null;
    if (!rec && chartOv) {
      await persistNewOrMovedOverlay(chartOv);
      rec = drawingMap.get(overlayId);
    }
    if (!rec) return;

    // Ensure it exists in DB before adding alerts
    if (!rec.id && chartOv) {
      await persistNewOrMovedOverlay(chartOv);
      rec = drawingMap.get(overlayId) || rec;
    }

    closeModal();
    const backdrop = document.createElement('div');
    backdrop.className = `nt-draw-modal-backdrop ${isDark() ? 'nt-dark' : 'nt-light'}`;
    modalBackdropEl = backdrop;

    const modal = document.createElement('div');
    modal.className = 'nt-draw-modal';
    backdrop.appendChild(modal);

    let activeTab = initialTab;
    let draft = JSON.parse(JSON.stringify(rec));
    if (draft.tool_type === 'ntFibonacci') {
      draft.fib_levels = normalizeFibLevels(draft.fib_levels);
    }
    if (!draft.styles) draft.styles = {};

    const prec = getPrecision();

    function render() {
      const isFib = draft.tool_type === 'ntFibonacci';
      const isZone = ['qdRectangle', 'rectangle', 'parallelStraightLine', 'priceChannelLine'].includes(draft.tool_type);
      const alerts = draft.alerts || [];

      modal.innerHTML = `
        <div class="nt-modal-header">
          <div class="nt-modal-tabs">
            <button type="button" class="nt-tab-btn ${activeTab === 'edit' ? 'active' : ''}" data-tab="edit">${esc(t('editDrawing'))}</button>
            <button type="button" class="nt-tab-btn ${activeTab === 'alerts' ? 'active' : ''}" data-tab="alerts">🔔 ${esc(t('alertsTab'))} (${alerts.length})</button>
          </div>
          <button type="button" class="nt-modal-close" data-act="close">×</button>
        </div>
        <div class="nt-modal-body">
          ${activeTab === 'edit' ? renderEditTab(isFib) : renderAlertsTab(isFib, isZone, alerts)}
        </div>
        <div class="nt-modal-footer">
          ${activeTab === 'edit'
            ? `<button type="button" class="nt-btn nt-btn-ghost" data-act="cancel">${esc(t('cancel'))}</button>
               <button type="button" class="nt-btn nt-btn-primary" data-act="save">${esc(t('save'))}</button>`
            : `<button type="button" class="nt-btn nt-btn-ghost" data-act="close">${esc(t('close'))}</button>`}
        </div>
      `;

      modal.querySelector('[data-act="close"]').onclick = closeModal;
      modal.querySelectorAll('[data-tab]').forEach((btn) => {
        btn.onclick = () => {
          if (activeTab === 'edit') readEditInputs();
          activeTab = btn.dataset.tab;
          render();
        };
      });

      if (activeTab === 'edit') {
        bindEditTab(isFib);
      } else {
        bindAlertsTab(isFib, isZone, alerts);
      }
    }

    function renderEditTab(isFib) {
      const st = draft.styles || {};
      const color = st.color || (isFib ? '#2196f3' : '#5b8cff');
      const lineWidth = Number(st.lineWidth || 1.5);
      const lineStyle = st.lineStyle || 'solid';
      const pointsHtml = (draft.points || [])
        .map((pt, idx) => `
          <div class="nt-coord-item">
            <label>${esc(t('pointLabel'))} ${idx + 1}</label>
            <input type="number" step="any" class="nt-input nt-point-val" data-idx="${idx}" value="${esc(pt.value ?? '')}" />
          </div>`)
        .join('');

      const fibRowsHtml = isFib
        ? (draft.fib_levels || [])
            .map((lv, idx) => {
              const price = computeFibPrice(draft.points, lv.ratio);
              return `
                <div class="nt-fib-row" data-idx="${idx}">
                  <input type="checkbox" class="nt-fib-en" ${lv.enabled ? 'checked' : ''} />
                  <input type="number" step="0.001" class="nt-input nt-fib-ratio" value="${esc(lv.ratio)}" />
                  <span class="nt-fib-pct">${(Number(lv.ratio) * 100).toFixed(1)}%</span>
                  <span class="nt-fib-price">${price != null ? esc(fmtPrice(price, prec)) : '--'}</span>
                  <input type="color" class="nt-color-mini nt-fib-color" value="${esc(lv.color || '#2196f3')}" />
                  <button type="button" class="nt-icon-btn nt-fib-alert" title="${esc(t('alertBtn'))}">🔔</button>
                  <button type="button" class="nt-icon-btn nt-fib-del" title="${esc(t('deleteBtn'))}">×</button>
                </div>`;
            })
            .join('')
        : '';

      return `
        <div class="nt-form-grid">
          <div class="nt-field nt-col-2">
            <label>${esc(t('labelField'))}</label>
            <input type="text" id="nt-edit-label" class="nt-input" value="${esc(draft.label || '')}" placeholder="${esc(t('labelPlaceholder'))}" />
          </div>
          <div class="nt-field">
            <label>${esc(t('colorField'))}</label>
            <div class="nt-color-row">
              <input type="color" id="nt-edit-color" class="nt-color-mini" value="${esc(color)}" />
              <div class="nt-swatches">
                ${COLOR_SWATCHES.map((c) => `<button type="button" class="nt-swatch ${c === color ? 'active' : ''}" style="background:${c}" data-color="${c}"></button>`).join('')}
              </div>
            </div>
          </div>
          <div class="nt-field">
            <label>${esc(t('widthField'))}</label>
            <select id="nt-edit-width" class="nt-input">
              ${[1, 1.5, 2, 3, 4, 5].map((w) => `<option value="${w}" ${w === lineWidth ? 'selected' : ''}>${w}px</option>`).join('')}
            </select>
          </div>
          <div class="nt-field">
            <label>${esc(t('styleField'))}</label>
            <select id="nt-edit-style" class="nt-input">
              <option value="solid" ${lineStyle === 'solid' ? 'selected' : ''}>${esc(t('solid'))}</option>
              <option value="dashed" ${lineStyle === 'dashed' ? 'selected' : ''}>${esc(t('dashed'))}</option>
            </select>
          </div>
          <div class="nt-field nt-checks">
            <label class="nt-check"><input type="checkbox" id="nt-edit-lock" ${draft.locked ? 'checked' : ''} /> ${esc(t('locked'))}</label>
            <label class="nt-check"><input type="checkbox" id="nt-edit-visible" ${draft.visible !== false ? 'checked' : ''} /> ${esc(t('visible'))}</label>
            ${isFib ? `
              <label class="nt-check"><input type="checkbox" id="nt-edit-extend" ${st.extendLines !== false ? 'checked' : ''} /> ${esc(t('extendLines'))}</label>
              <label class="nt-check"><input type="checkbox" id="nt-edit-prices" ${st.showPrices !== false ? 'checked' : ''} /> ${esc(t('showPrices'))}</label>
              <label class="nt-check"><input type="checkbox" id="nt-edit-pcts" ${st.showPercents !== false ? 'checked' : ''} /> ${esc(t('showPercents'))}</label>
            ` : ''}
          </div>
        </div>
        <div class="nt-section">
          <div class="nt-section-title">${esc(t('coordsTitle'))}</div>
          <div class="nt-coords-row">${pointsHtml}</div>
        </div>
        ${isFib ? `
          <div class="nt-section">
            <div class="nt-section-head">
              <span class="nt-section-title">${esc(t('fibTitle'))}</span>
              <div class="nt-fib-actions">
                <input type="number" step="0.001" id="nt-fib-new-ratio" class="nt-input nt-input-sm" placeholder="${esc(t('ratioPlaceholder'))}" />
                <button type="button" class="nt-btn nt-btn-sm" id="nt-fib-add-btn">${esc(t('addLevel'))}</button>
                <button type="button" class="nt-btn nt-btn-sm nt-btn-ghost" id="nt-fib-reset-btn">${esc(t('resetLevels'))}</button>
              </div>
            </div>
            <div class="nt-fib-list">${fibRowsHtml}</div>
          </div>
        ` : ''}
      `;
    }

    function readEditInputs() {
      const labelEl = modal.querySelector('#nt-edit-label');
      if (!labelEl) return;
      draft.label = labelEl.value.trim();
      draft.styles = {
        ...(draft.styles || {}),
        color: modal.querySelector('#nt-edit-color')?.value || '#5b8cff',
        lineWidth: Number(modal.querySelector('#nt-edit-width')?.value || 1.5),
        lineStyle: modal.querySelector('#nt-edit-style')?.value || 'solid',
      };
      draft.locked = Boolean(modal.querySelector('#nt-edit-lock')?.checked);
      draft.visible = Boolean(modal.querySelector('#nt-edit-visible')?.checked);

      modal.querySelectorAll('.nt-point-val').forEach((inp) => {
        const idx = Number(inp.dataset.idx);
        const val = Number(inp.value);
        if (draft.points[idx] && Number.isFinite(val)) {
          draft.points[idx].value = val;
        }
      });

      if (draft.tool_type === 'ntFibonacci') {
        draft.styles.extendLines = Boolean(modal.querySelector('#nt-edit-extend')?.checked);
        draft.styles.showPrices = Boolean(modal.querySelector('#nt-edit-prices')?.checked);
        draft.styles.showPercents = Boolean(modal.querySelector('#nt-edit-pcts')?.checked);
        const rows = [];
        modal.querySelectorAll('.nt-fib-row').forEach((row) => {
          const ratio = Number(row.querySelector('.nt-fib-ratio')?.value);
          if (Number.isFinite(ratio)) {
            rows.push({
              ratio: Math.round(ratio * 1e6) / 1e6,
              enabled: Boolean(row.querySelector('.nt-fib-en')?.checked),
              color: row.querySelector('.nt-fib-color')?.value || '#2196f3',
            });
          }
        });
        draft.fib_levels = normalizeFibLevels(rows);
      }
    }

    function bindEditTab(isFib) {
      modal.querySelector('[data-act="cancel"]').onclick = closeModal;
      modal.querySelectorAll('.nt-swatch').forEach((sw) => {
        sw.onclick = () => {
          const col = modal.querySelector('#nt-edit-color');
          if (col) col.value = sw.dataset.color;
          modal.querySelectorAll('.nt-swatch').forEach((x) => x.classList.toggle('active', x === sw));
        };
      });

      if (isFib) {
        modal.querySelectorAll('.nt-point-val').forEach((inp) => {
          inp.oninput = () => {
            readEditInputs();
            modal.querySelectorAll('.nt-fib-row').forEach((row, idx) => {
              const lv = draft.fib_levels[idx];
              const priceEl = row.querySelector('.nt-fib-price');
              if (lv && priceEl) {
                const p = computeFibPrice(draft.points, lv.ratio);
                priceEl.textContent = p != null ? fmtPrice(p, prec) : '--';
              }
            });
          };
        });
        modal.querySelectorAll('.nt-fib-ratio').forEach((inp) => {
          inp.oninput = () => {
            const row = inp.closest('.nt-fib-row');
            const ratio = Number(inp.value);
            const pctEl = row.querySelector('.nt-fib-pct');
            const priceEl = row.querySelector('.nt-fib-price');
            if (Number.isFinite(ratio)) {
              pctEl.textContent = `${(ratio * 100).toFixed(1)}%`;
              const p = computeFibPrice(draft.points, ratio);
              priceEl.textContent = p != null ? fmtPrice(p, prec) : '--';
            }
          };
        });
        modal.querySelectorAll('.nt-fib-del').forEach((btn) => {
          btn.onclick = () => {
            readEditInputs();
            const idx = Number(btn.closest('.nt-fib-row').dataset.idx);
            if (draft.fib_levels.length > 1) {
              draft.fib_levels.splice(idx, 1);
              render();
            }
          };
        });
        modal.querySelectorAll('.nt-fib-alert').forEach((btn) => {
          btn.onclick = () => {
            readEditInputs();
            const idx = Number(btn.closest('.nt-fib-row').dataset.idx);
            const lv = draft.fib_levels[idx];
            if (lv) {
              prefillFibRatio = lv.ratio;
              activeTab = 'alerts';
              render();
            }
          };
        });
        modal.querySelector('#nt-fib-add-btn').onclick = () => {
          readEditInputs();
          const val = Number(modal.querySelector('#nt-fib-new-ratio')?.value);
          if (!Number.isFinite(val)) return;
          draft.fib_levels.push({ ratio: Math.round(val * 1e6) / 1e6, enabled: true, color: '#2196f3' });
          draft.fib_levels = normalizeFibLevels(draft.fib_levels);
          render();
        };
        modal.querySelector('#nt-fib-reset-btn').onclick = () => {
          readEditInputs();
          draft.fib_levels = cloneDefaultFibLevels();
          render();
        };
      }

      modal.querySelector('[data-act="save"]').onclick = async () => {
        readEditInputs();
        applyRecordToChart(overlayId, draft);
        if (draft.id) {
          try {
            const saved = await apiRequest({
              url: `/api/indicator/drawings/${draft.id}`,
              method: 'put',
              data: {
                label: draft.label,
                points: draft.points,
                styles: draft.styles,
                fib_levels: draft.fib_levels,
                locked: draft.locked,
                visible: draft.visible,
              },
            });
            drawingMap.set(overlayId, saved);
            applyRecordToChart(overlayId, saved);
            if (selectedOverlayId === overlayId) renderFloatingBar();
            showToast(t('savedToast'));
          } catch (err) {
            showToast(err.message, true);
            return;
          }
        }
        closeModal();
      };
    }

    function renderAlertsTab(isFib, isZone, alerts) {
      const condBadge = {
        cross_above: '↑ ' + t('condCrossAbove').split(' ')[0] + ' ' + t('condCrossAbove').split(' ')[1],
        cross_below: '↓ ' + t('condCrossBelow').split(' ')[0] + ' ' + t('condCrossBelow').split(' ')[1],
        cross_any: '⇅ ' + t('condCrossAny'),
        touch_or_enter: '◎ ' + t('condTouch'),
      };
      const statusBadge = {
        active: `<span class="nt-badge nt-badge-active">${esc(t('active'))}</span>`,
        paused: `<span class="nt-badge nt-badge-paused">${esc(t('paused'))}</span>`,
        triggered: `<span class="nt-badge nt-badge-trig">${esc(t('triggered'))}</span>`,
      };

      const existingHtml = alerts.length
        ? alerts
            .map((a) => {
              const fibTag = a.fib_level != null ? `Fib ${(Number(a.fib_level) * 100).toFixed(1)}%` : (a.target_kind === 'zone_upper' ? t('zoneUpper') : a.target_kind === 'zone_lower' ? t('zoneLower') : a.target_kind === 'zone_enter' ? t('zoneEnter') : t('targetLine'));
              const toggleAct = a.status === 'active' ? 'pause' : 'resume';
              const toggleLbl = a.status === 'active' ? t('pause') : t('resume');
              return `
                <div class="nt-alert-item" data-aid="${a.id}">
                  <div class="nt-alert-main">
                    <div><strong>${esc(fibTag)}</strong> · ${esc(condBadge[a.condition] || a.condition)} ${statusBadge[a.status] || ''}</div>
                    <div class="nt-alert-meta">${esc(a.evaluation_mode)} · ${esc(a.frequency)} · ${(a.channels || []).join(', ')}${a.note ? ` · ${esc(a.note)}` : ''}</div>
                  </div>
                  <div class="nt-alert-acts">
                    <button type="button" class="nt-btn nt-btn-sm nt-btn-ghost" data-alert-act="test">${esc(t('test'))}</button>
                    <button type="button" class="nt-btn nt-btn-sm nt-btn-ghost" data-alert-act="${toggleAct}">${esc(toggleLbl)}</button>
                    <button type="button" class="nt-btn nt-btn-sm nt-btn-danger" data-alert-act="delete">${esc(t('deleteBtn'))}</button>
                  </div>
                </div>`;
            })
            .join('')
        : `<div class="nt-empty-hint">${esc(t('noAlerts'))}</div>`;

      let targetHtml = '';
      if (isFib) {
        const fibs = (draft.fib_levels || []).filter((l) => l.enabled);
        targetHtml = `
          <div class="nt-field nt-col-2">
            <label>${esc(t('fibSelectHint'))}</label>
            <div class="nt-fib-pick-grid">
              ${fibs
                .map((lv) => {
                  const p = computeFibPrice(draft.points, lv.ratio);
                  const checked = prefillFibRatio != null ? Math.abs(Number(prefillFibRatio) - Number(lv.ratio)) < 1e-6 : lv.ratio === 0.618;
                  return `<label class="nt-fib-pick"><input type="checkbox" class="nt-alert-fib-chk" value="${esc(lv.ratio)}" ${checked ? 'checked' : ''} /> ${(lv.ratio * 100).toFixed(1)}% <small>(${p != null ? esc(fmtPrice(p, prec)) : '--'})</small></label>`;
                })
                .join('')}
            </div>
          </div>`;
      } else if (isZone) {
        targetHtml = `
          <div class="nt-field nt-col-2">
            <label>${esc(t('targetField'))}</label>
            <select id="nt-alert-target-kind" class="nt-input">
              <option value="zone_upper">${esc(t('zoneUpper'))}</option>
              <option value="zone_lower">${esc(t('zoneLower'))}</option>
              <option value="zone_enter">${esc(t('zoneEnter'))}</option>
            </select>
          </div>`;
      }

      return `
        <div class="nt-section">
          <div class="nt-section-title">${esc(t('existingAlerts'))}</div>
          <div class="nt-alerts-list">${existingHtml}</div>
        </div>
        <div class="nt-section">
          <div class="nt-section-title">${esc(t('createAlertTitle'))}</div>
          <div class="nt-form-grid">
            ${targetHtml}
            <div class="nt-field">
              <label>${esc(t('conditionField'))}</label>
              <select id="nt-alert-cond" class="nt-input">
                <option value="cross_above">${esc(t('condCrossAbove'))}</option>
                <option value="cross_below">${esc(t('condCrossBelow'))}</option>
                <option value="cross_any">${esc(t('condCrossAny'))}</option>
                <option value="touch_or_enter">${esc(t('condTouch'))}</option>
              </select>
            </div>
            <div class="nt-field">
              <label>${esc(t('evalModeField'))}</label>
              <select id="nt-alert-eval" class="nt-input">
                <option value="realtime">${esc(t('evalRealtime'))}</option>
                <option value="candle_close">${esc(t('evalCandleClose'))}</option>
              </select>
            </div>
            <div class="nt-field">
              <label>${esc(t('freqField'))}</label>
              <select id="nt-alert-freq" class="nt-input">
                <option value="once">${esc(t('freqOnce'))}</option>
                <option value="every_bar">${esc(t('freqEveryBar'))}</option>
              </select>
            </div>
            <div class="nt-field">
              <label>${esc(t('tolField'))}</label>
              <input type="number" id="nt-alert-tol" class="nt-input" min="0" max="10" step="0.05" value="0" />
            </div>
            <div class="nt-field nt-col-2">
              <label>${esc(t('channelsField'))}</label>
              <div class="nt-checks">
                <label class="nt-check"><input type="checkbox" class="nt-ch-chk" value="browser" checked /> ${esc(t('chBrowser'))}</label>
                <label class="nt-check"><input type="checkbox" class="nt-ch-chk" value="telegram" /> ${esc(t('chTelegram'))}</label>
                <label class="nt-check"><input type="checkbox" class="nt-ch-chk" value="discord" /> ${esc(t('chDiscord'))}</label>
                <label class="nt-check"><input type="checkbox" class="nt-ch-chk" value="email" /> ${esc(t('chEmail'))}</label>
                <label class="nt-check"><input type="checkbox" class="nt-ch-chk" value="webhook" /> ${esc(t('chWebhook'))}</label>
              </div>
            </div>
            <div id="nt-extra-targets" class="nt-field nt-col-2" style="display:none"></div>
            <div class="nt-field nt-col-2">
              <label>${esc(t('noteField'))}</label>
              <input type="text" id="nt-alert-note" class="nt-input" placeholder="${esc(t('notePlaceholder'))}" />
            </div>
          </div>
          <div style="margin-top:10px;text-align:right;">
            <button type="button" class="nt-btn nt-btn-primary" id="nt-create-alert-btn">🔔 ${esc(t('createAlertBtn'))}</button>
          </div>
        </div>
      `;
    }

    function bindAlertsTab(isFib, isZone) {
      const syncChannelInputs = () => {
        const checked = Array.from(modal.querySelectorAll('.nt-ch-chk:checked')).map((el) => el.value);
        const box = modal.querySelector('#nt-extra-targets');
        const fields = [];
        if (checked.includes('telegram')) fields.push(`<input type="text" id="nt-t-tg" class="nt-input" placeholder="${esc(t('telegramTarget'))}" />`);
        if (checked.includes('discord')) fields.push(`<input type="text" id="nt-t-dc" class="nt-input" placeholder="${esc(t('discordTarget'))}" />`);
        if (checked.includes('email')) fields.push(`<input type="text" id="nt-t-em" class="nt-input" placeholder="${esc(t('emailTarget'))}" />`);
        if (checked.includes('webhook')) fields.push(`<input type="text" id="nt-t-wh" class="nt-input" placeholder="${esc(t('webhookTarget'))}" />`);
        box.style.display = fields.length ? 'grid' : 'none';
        box.style.gap = '6px';
        box.innerHTML = fields.join('');
      };
      modal.querySelectorAll('.nt-ch-chk').forEach((chk) => {
        chk.onchange = syncChannelInputs;
      });

      modal.querySelectorAll('[data-alert-act]').forEach((btn) => {
        btn.onclick = async () => {
          const aid = Number(btn.closest('.nt-alert-item').dataset.aid);
          const act = btn.dataset.alertAct;
          try {
            if (act === 'delete') {
              await apiRequest({ url: `/api/indicator/drawing-alerts/${aid}`, method: 'delete' });
              draft.alerts = (draft.alerts || []).filter((x) => x.id !== aid);
              showToast(t('alertDeletedToast'));
            } else if (act === 'pause' || act === 'resume') {
              const updated = await apiRequest({
                url: `/api/indicator/drawing-alerts/${aid}`,
                method: 'put',
                data: { status: act === 'pause' ? 'paused' : 'active' },
              });
              draft.alerts = (draft.alerts || []).map((x) => (x.id === aid ? updated : x));
            } else if (act === 'test') {
              await apiRequest({ url: `/api/indicator/drawing-alerts/${aid}/test`, method: 'post', data: {} });
              showToast(t('testResultToast'));
            }
            drawingMap.set(overlayId, draft);
            applyRecordToChart(overlayId, draft);
            syncOverlayIds();
            render();
          } catch (err) {
            showToast(err.message, true);
          }
        };
      });

      modal.querySelector('#nt-create-alert-btn').onclick = async () => {
        const channels = Array.from(modal.querySelectorAll('.nt-ch-chk:checked')).map((el) => el.value);
        if (!channels.length) channels.push('browser');
        const targets = {};
        const tg = modal.querySelector('#nt-t-tg')?.value?.trim();
        const dc = modal.querySelector('#nt-t-dc')?.value?.trim();
        const em = modal.querySelector('#nt-t-em')?.value?.trim();
        const wh = modal.querySelector('#nt-t-wh')?.value?.trim();
        if (tg) targets.telegram_chat_id = tg;
        if (dc) targets.discord_webhook = dc;
        if (em) targets.email = em;
        if (wh) targets.webhook_url = wh;

        const payload = {
          drawing_id: draft.id,
          condition: modal.querySelector('#nt-alert-cond')?.value || 'cross_above',
          evaluation_mode: modal.querySelector('#nt-alert-eval')?.value || 'realtime',
          frequency: modal.querySelector('#nt-alert-freq')?.value || 'once',
          tolerance_pct: Number(modal.querySelector('#nt-alert-tol')?.value || 0),
          channels,
          targets,
          note: modal.querySelector('#nt-alert-note')?.value?.trim() || '',
        };

        if (isFib) {
          const picked = Array.from(modal.querySelectorAll('.nt-alert-fib-chk:checked')).map((c) => Number(c.value));
          if (!picked.length) {
            showToast(t('selectFibWarning'), true);
            return;
          }
          payload.target_kind = 'fib_level';
          payload.fib_levels = picked;
        } else if (isZone) {
          payload.target_kind = modal.querySelector('#nt-alert-target-kind')?.value || 'zone_upper';
        } else {
          payload.target_kind = 'line';
        }

        try {
          const res = await apiRequest({
            url: '/api/indicator/drawing-alerts',
            method: 'post',
            data: payload,
          });
          const created = Array.isArray(res?.items) ? res.items : [];
          draft.alerts = [...(draft.alerts || []), ...created];
          drawingMap.set(overlayId, draft);
          applyRecordToChart(overlayId, draft);
          syncOverlayIds();
          if (selectedOverlayId === overlayId) renderFloatingBar();
          showToast(t('alertCreatedToast'));
          render();
        } catch (err) {
          showToast(err.message, true);
        }
      };
    }

    backdrop.onclick = (e) => {
      if (e.target === backdrop) closeModal();
    };
    const root = getRootEl() || document.body;
    root.appendChild(backdrop);
    render();
  }

  function openAllManagerDialog() {
    closeModal();
    const backdrop = document.createElement('div');
    backdrop.className = `nt-draw-modal-backdrop ${isDark() ? 'nt-dark' : 'nt-light'}`;
    modalBackdropEl = backdrop;

    const modal = document.createElement('div');
    modal.className = 'nt-draw-modal';
    backdrop.appendChild(modal);

    const entries = Array.from(drawingMap.entries());
    const rowsHtml = entries.length
      ? entries
          .map(([ovId, rec]) => {
            const activeAlerts = (rec.alerts || []).filter((a) => a.status === 'active').length;
            const totalAlerts = (rec.alerts || []).length;
            return `
              <div class="nt-alert-item" data-ovid="${esc(ovId)}">
                <div class="nt-alert-main">
                  <div><strong>${esc(rec.label || rec.tool_type)}</strong> <small>(${esc(rec.tool_type)})</small></div>
                  <div class="nt-alert-meta">🔔 ${activeAlerts} / ${totalAlerts} ${esc(t('alertsTab'))}</div>
                </div>
                <div class="nt-alert-acts">
                  <button type="button" class="nt-btn nt-btn-sm nt-btn-ghost" data-mgr-act="edit">${esc(t('editBtn'))}</button>
                  <button type="button" class="nt-btn nt-btn-sm nt-btn-primary" data-mgr-act="alerts">🔔</button>
                  <button type="button" class="nt-btn nt-btn-sm nt-btn-danger" data-mgr-act="delete">🗑</button>
                </div>
              </div>`;
          })
          .join('')
      : `<div class="nt-empty-hint">${esc(t('noDrawings'))}</div>`;

    modal.innerHTML = `
      <div class="nt-modal-header">
        <strong style="font-size:15px;">${esc(t('manageTitle'))}</strong>
        <button type="button" class="nt-modal-close" data-act="close">×</button>
      </div>
      <div class="nt-modal-body">${rowsHtml}</div>
      <div class="nt-modal-footer">
        <button type="button" class="nt-btn nt-btn-ghost" data-act="close">${esc(t('close'))}</button>
      </div>
    `;

    modal.querySelectorAll('[data-act="close"]').forEach((b) => { b.onclick = closeModal; });
    modal.querySelectorAll('[data-mgr-act]').forEach((btn) => {
      btn.onclick = async () => {
        const ovId = btn.closest('.nt-alert-item').dataset.ovid;
        const act = btn.dataset.mgrAct;
        if (act === 'delete') {
          await deleteDrawingByOverlayId(ovId);
          openAllManagerDialog();
        } else {
          openDrawingDialog(ovId, act);
        }
      };
    });

    backdrop.onclick = (e) => {
      if (e.target === backdrop) closeModal();
    };
    (getRootEl() || document.body).appendChild(backdrop);
  }

  function injectToolbarButtons() {
    if (toolbarBound) return;
    const root = getRootEl();
    const toolbar = root ? root.querySelector('.drawing-toolbar') : null;
    if (!toolbar) return;
    toolbarBound = true;

    const div = document.createElement('div');
    div.className = 'drawing-tool-btn nt-toolbar-extra';
    div.title = t('manageTitle');
    div.innerHTML = `<span style="font-size:14px;line-height:1">🔔</span><span class="nt-toolbar-badge" style="display:none"></span>`;
    alertCountBadgeEl = div.querySelector('.nt-toolbar-badge');
    div.onclick = () => openAllManagerDialog();

    const fitBtn = document.createElement('div');
    fitBtn.className = 'drawing-tool-btn nt-toolbar-extra';
    fitBtn.title = t('autoFit');
    fitBtn.innerHTML = `<svg class="drawing-tool-icon" viewBox="0 0 20 20" aria-hidden="true"><g><polyline points="3,7 3,3 7,3"></polyline><polyline points="13,3 17,3 17,7"></polyline><polyline points="17,13 17,17 13,17"></polyline><polyline points="7,17 3,17 3,13"></polyline></g></svg>`;
    fitBtn.onclick = () => resetChartPriceScale(getChart());

    toolbar.appendChild(div);
    toolbar.appendChild(fitBtn);
    updateAlertBadge();
  }

  function createDrawing(overlayName, extra = {}) {
    const chart = getChart();
    if (!chart || typeof chart.createOverlay !== 'function') return null;
    const callbacks = makeCallbacks();
    const isFib = overlayName === 'ntFibonacci';
    const overlaySpec = {
      name: overlayName,
      lock: false,
      styles: buildStylesForOverlay({
        styles: { color: isFib ? '#2196f3' : '#5b8cff', lineWidth: 1.5, lineStyle: 'solid' },
      }),
      extendData: {
        isDrawing: true,
        color: isFib ? '#2196f3' : '#5b8cff',
        lineWidth: 1.5,
        lineStyle: 'solid',
        extendLines: true,
        showPrices: true,
        showPercents: true,
        fibLevels: isFib ? cloneDefaultFibLevels() : [],
        alertLevels: [],
        hasAlert: false,
        ...(extra.extendData || {}),
      },
      ...callbacks,
      ...extra,
    };
    const id = chart.createOverlay(overlaySpec);
    return id || null;
  }

  function clearChartOverlaysOnly() {
    const chart = getChart();
    if (chart) {
      for (const id of drawingMap.keys()) {
        try {
          if (typeof chart.removeOverlay === 'function') chart.removeOverlay(id);
          else if (typeof chart.removeOverlayById === 'function') chart.removeOverlayById(id);
        } catch {}
      }
    }
    drawingMap.clear();
    selectedOverlayId = null;
    renderFloatingBar();
    syncOverlayIds();
  }

  async function clearScopeDrawings() {
    clearChartOverlaysOnly();
    const scope = getScope();
    if (!scope.symbol) return;
    try {
      await apiRequest({
        url: '/api/indicator/drawings/clear',
        method: 'delete',
        params: {
          market: scope.market,
          symbol: scope.symbol,
          timeframe: scope.timeframe,
        },
      });
    } catch (err) {
      console.warn('[NovaTrade] clear drawings failed:', err);
    }
  }

  async function restoreDrawingsForScope() {
    const scope = getScope();
    if (!scope.symbol || !getChart()) return;
    const seq = ++scopeLoadSeq;
    try {
      const data = await apiRequest({
        url: '/api/indicator/drawings',
        method: 'get',
        params: {
          market: scope.market,
          symbol: scope.symbol,
          timeframe: scope.timeframe,
        },
      });
      if (destroyed || seq !== scopeLoadSeq) return;
      clearChartOverlaysOnly();
      const items = Array.isArray(data?.items) ? data.items : [];
      const chart = getChart();
      if (!chart) return;
      const callbacks = makeCallbacks();
      for (const rec of items) {
        if (!rec.points || !rec.points.length) continue;
        const overlayName = rec.tool_type === 'fibonacciLine' ? 'ntFibonacci' : rec.tool_type;
        const normalizedRec = { ...rec, tool_type: overlayName };
        try {
          const ovId = chart.createOverlay({
            name: overlayName,
            points: normalizedRec.points,
            lock: Boolean(normalizedRec.locked),
            visible: normalizedRec.visible !== false,
            styles: buildStylesForOverlay(normalizedRec),
            extendData: buildExtendData(normalizedRec),
            ...callbacks,
          });
          if (ovId) {
            drawingMap.set(ovId, normalizedRec);
          }
        } catch (err) {
          console.warn('[NovaTrade] restore drawing overlay failed:', err);
        }
      }
      syncOverlayIds();
    } catch (err) {
      console.warn('[NovaTrade] load drawings failed:', err);
    }
  }

  function onDataLoaded() {
    injectToolbarButtons();
    const scope = getScope();
    const key = `${scope.market}|${scope.symbol}|${scope.timeframe}|${scope.exchange_id}|${scope.market_type}`;
    if (key !== lastScopeKey) {
      lastScopeKey = key;
      resetChartPriceScale(getChart());
      restoreDrawingsForScope();
    }
  }

  function handleOverlayRemoved(overlayId) {
    if (drawingMap.has(overlayId)) {
      drawingMap.delete(overlayId);
      if (selectedOverlayId === overlayId) {
        selectedOverlayId = null;
        renderFloatingBar();
      }
      syncOverlayIds();
    }
  }

  function destroy() {
    destroyed = true;
    clearTimeout(toastTimer);
    closeModal();
    if (floatingBarEl) {
      floatingBarEl.remove();
      floatingBarEl = null;
    }
    if (toastEl) {
      toastEl.remove();
      toastEl = null;
    }
  }

  const keyHandler = (e) => {
    if (e.key === 'Escape' && modalBackdropEl) closeModal();
  };
  document.addEventListener('keydown', keyHandler);

  return {
    createDrawing,
    clearScopeDrawings,
    clearChartOverlaysOnly,
    onDataLoaded,
    handleOverlayRemoved,
    openAllManagerDialog,
    destroy: () => {
      document.removeEventListener('keydown', keyHandler);
      destroy();
    },
  };
}
