/* 志望校マップ — app.js
 * データ: window.UNIV_DATA（data/univ_index.js）と、大学ごとの詳細 data/u/{code}.js（開いたときに読み込む）
 *       どちらも tools/build.py で生成
 */
(function () {
  'use strict';
  const D = window.UNIV_DATA;
  const O = D.origin;

  // ------------------------------------------------------------ helpers
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmtMin = (m) => {
    if (m == null) return '—';
    const h = Math.floor(m / 60), mm = m % 60;
    return h ? `${h}時間${mm ? mm + '分' : ''}` : `${mm}分`;
  };
  const num = (v) => (v == null || v === '' ? '—' : Number(v).toLocaleString('ja-JP'));
  const TYPE_CLS = { '国立': 'national', '公立': 'public', '私立': 'private' };
  const TMAX = 480; // スライダーの右端＝制限なし
  const TBANDS = [
    { max: 60, color: '#1a9850', label: '1時間以内' },
    { max: 120, color: '#66a61e', label: '2時間以内' },
    { max: 180, color: '#e6ab02', label: '3時間以内' },
    { max: 240, color: '#d95f02', label: '4時間以内' },
    { max: 360, color: '#a6361c', label: '6時間以内' },
    { max: 99999, color: '#6a1b4d', label: '6時間超' },
  ];
  const tcolor = (m) => (TBANDS.find((b) => m <= b.max) || TBANDS[TBANDS.length - 1]).color;
  const METHOD_KEYS = ['前期', '中期', '後期', '私立一般', '共テ利用', '学校推薦型', '総合型'];
  const METHOD_LABEL = { '前期': '前期（国公立）', '中期': '中期（国公立）', '後期': '後期（国公立）', '私立一般': '一般（私立）', '共テ利用': '共テ利用（私立）' };
  const HS_OPTS = [35, 37.5, 40, 42.5, 45, 47.5, 50, 52.5, 55, 57.5, 60, 62.5, 65, 67.5, 70, 72.5];
  const FEE_OPTS = [80, 100, 120, 130, 140, 150, 160, 180, 200, 250];
  const man = (y) => (y == null ? '—' : (Math.round(y / 1000) / 10).toLocaleString('ja-JP', { maximumFractionDigits: 1 }) + '万円');
  const hsText = (r) => {
    if (!r) return '';
    const a = r.min, b = r.max;
    const n = a == null ? '' : a === b ? a.toFixed(1) : `${a.toFixed(1)}～${b.toFixed(1)}`;
    return r.bf ? (n ? `${n}・BF` : 'BF') : n;
  };
  const loose = (x) => { let t = String(x || '').replace(/\s/g, ''), p; do { p = t; t = t.replace(/(学科|課程|専攻|コース|学系|科|学)$/, ''); } while (p !== t); return t; };

  // ------------------------------------------------------------ state
  const st = {
    q: '', fields: new Set(), prefs: new Set(D.prefs), types: new Set(['国立', '公立', '私立']),
    methods: new Set(), maxTime: TMAX, sort: 'time', selected: null, onlyField: true,
    hsMin: null, hsMax: null, feeMax: null,
  };
  const DET = (window.UNIV_DETAIL = window.UNIV_DETAIL || {});
  const loading = {};
  function loadDetail(u) {
    if (u._loaded) return Promise.resolve(u);
    if (!loading[u.code]) {
      loading[u.code] = new Promise((resolve, reject) => {
        const sc = document.createElement('script');
        sc.src = `data/u/${u.code}.js`;
        sc.onload = () => {
          const d = DET[u.code];
          if (!d) { reject(new Error('no data')); return; }
          Object.assign(u, { general: d.general, generalResults: d.generalResults, recommend: d.recommend, recResults: d.recResults, schedule: d.schedule || [], venues: d.venues || [] });
          for (const f of u.faculties) { f.desc = d.desc[f.key] || ''; f.hsm = d.hsm[f.key] || []; f.hs = (d.hs || {})[f.key] || []; f.fees = (d.fees || {})[f.key] || []; }
          u._loaded = true;
          resolve(u);
        };
        sc.onerror = () => { delete loading[u.code]; reject(new Error('load failed')); };
        document.head.appendChild(sc);
      });
    }
    return loading[u.code];
  }

  // per university helpers
  for (const u of D.univs) {
    u._methods = new Set(u.mcat);
    u._facByKey = {};
    for (const f of u.faculties) u._facByKey[f.key] = f;
    u._facFull = {};
    for (const f of u.faculties) u._facFull[f.key] = f.full;
    u._text = [u.name, ...u.faculties.map((f) => f.name + ' ' + f.departments.map((d) => d.name).join(' '))].join(' ');
    for (const c of u.campuses) c._u = u;
  }

  // ------------------------------------------------------------ filtering
  function facMatchesField(f) {
    if (!st.fields.size) return true;
    return f.fields.some((x) => st.fields.has(x));
  }
  const hsActive = () => st.hsMin != null || st.hsMax != null;
  function facMatchesHs(f) {
    if (!hsActive()) return true;
    const r = f.hsRange;
    if (!r) return false;
    // BF（ボーダー・フリー）は 35.0 未満として扱う
    const lo = r.bf ? 30 : r.min, hi = r.max != null ? r.max : 30;
    return (st.hsMin == null || hi >= st.hsMin) && (st.hsMax == null || lo <= st.hsMax);
  }
  function facMatchesFee(f) {
    if (st.feeMax == null) return true;
    return !!f.feeRange && f.feeRange[0] <= st.feeMax * 10000;
  }
  const facOk = (f) => facMatchesField(f) && facMatchesHs(f) && facMatchesFee(f);
  const facFilterOn = () => st.fields.size || hsActive() || st.feeMax != null;
  function depMatchesField(fields) {
    if (!st.fields.size) return true;
    return (fields || []).some((x) => st.fields.has(x));
  }
  function textHit(u) {
    if (!st.q) return { ok: true, facs: null };
    const q = st.q.toLowerCase();
    if (u.name.toLowerCase().includes(q)) return { ok: true, facs: null };
    const facs = u.faculties.filter((f) => (f.name + ' ' + f.departments.map((d) => d.name).join(' ')).toLowerCase().includes(q)).map((f) => f.key);
    return { ok: facs.length > 0, facs: new Set(facs) };
  }
  // returns list of visible campuses with matched faculties
  function visibleCampuses() {
    const out = [];
    for (const u of D.univs) {
      if (!st.prefs.has(u.pref) || !st.types.has(u.type)) continue;
      if (st.methods.size && ![...st.methods].some((m) => u._methods.has(m))) continue;
      const th = textHit(u);
      if (!th.ok) continue;
      for (const c of u.campuses) {
        if (c.outside) continue;
        if (c.travelMin != null && c.travelMin > st.maxTime && st.maxTime < TMAX) continue;
        const facs = c.fac.map(([k, note]) => ({ f: u._facByKey[k], key: k, note })).filter((x) => x.f);
        const hits = facs.filter((x) => facOk(x.f) && (!th.facs || th.facs.has(x.key)));
        if ((facFilterOn() || th.facs) && !hits.length) continue;
        out.push({ u, c, facs, hits: facFilterOn() || th.facs ? hits.map((x) => x.key) : null });
      }
    }
    return out;
  }

  // ------------------------------------------------------------ map
  const map = L.map('map', { zoomControl: true, preferCanvas: true }).setView([35.45, 138.6], 8);
  L.tileLayer('https://cyberjapandata.gsi.go.jp/xyz/pale/{z}/{x}/{y}.png', {
    maxZoom: 18, minZoom: 5,
    attribution: '地図: <a href="https://maps.gsi.go.jp/development/ichiran.html" target="_blank" rel="noopener">国土地理院 淡色地図</a>',
  }).addTo(map);

  // distance rings
  for (const km of [50, 100, 200, 300, 500, 800, 1200]) {
    L.circle([O.lat, O.lng], { radius: km * 1000, color: '#8b93a3', weight: 1, dashArray: '4 6', fill: false, interactive: false }).addTo(map);
    const lat = O.lat + km / 111.0;
    L.tooltip({ permanent: true, direction: 'center', className: 'ring-label' }).setLatLng([lat, O.lng]).setContent(`${km}km`).addTo(map);
  }
  const originIcon = L.divIcon({ className: '', html: '<div class="origin-icon">★</div>', iconSize: [30, 30], iconAnchor: [15, 15] });
  L.marker([O.lat, O.lng], { icon: originIcon, zIndexOffset: 1000 }).addTo(map)
    .bindPopup(`<div class="pop"><h3>${esc(O.name)}</h3><div class="pc">${esc(O.address)}（最寄り：${esc(O.station)}）</div><div class="pt" style="margin-top:6px">所要時間は、ここから${esc(O.station)}まで徒歩約10分を含めた目安です。</div></div>`);

  const layer = L.layerGroup().addTo(map);
  const markers = new Map(); // campus id -> marker

  function popupHtml(v) {
    const { u, c, facs, hits } = v;
    const tags = facs.map((x) => {
      const hs = hsText(x.f.hsRange);
      return `<span class="${hits && hits.includes(x.key) ? 'hit' : ''}">${esc(x.f.full)}${x.note ? '<small>' + esc(x.note) + '</small>' : ''}${hs ? `<small class="hs">偏差値 ${esc(hs)}</small>` : ''}</span>`;
    }).join('');
    return `<div class="pop">
      <div class="pc"><span class="badge ${TYPE_CLS[u.type]}">${esc(u.type)}</span> ${esc(u.pref)}</div>
      <h3>${esc(u.name)}</h3>
      <div class="pc">${esc(c.name)}｜${esc(c.address)}</div>
      <div class="pf">${tags || '<span>（学部の対応はKei-Netに記載なし）</span>'}</div>
      <div class="pt"><span class="dot" style="background:${tcolor(c.travelMin)}"></span>都留高校から <b>${fmtMin(c.travelMin)}</b>（${c.est ? '推定' : '目安'}）・直線 ${c.distKm}km</div>
      <button type="button" data-open="${u.code}" data-camp="${c.id}">詳しく見る</button>
    </div>`;
  }

  function renderMap(vis) {
    layer.clearLayers();
    markers.clear();
    for (const v of vis) {
      const c = v.c;
      if (c.lat == null) continue;
      const m = L.circleMarker([c.lat, c.lng], {
        radius: v.u.code === st.selected ? 11 : 8, color: '#fff', weight: 2, fillColor: tcolor(c.travelMin), fillOpacity: .95,
      });
      m.bindTooltip(`${v.u.name}　${c.name !== 'キャンパス' ? c.name : ''}`, { className: 'tt', direction: 'top', offset: [0, -6] });
      m.bindPopup(() => popupHtml(v), { maxWidth: 340 });
      m.addTo(layer);
      markers.set(c.id, m);
    }
  }
  map.on('popupopen', (e) => {
    const b = e.popup.getElement().querySelector('button[data-open]');
    if (b) b.addEventListener('click', () => openDetail(b.dataset.open, b.dataset.camp));
  });

  $('#legend').innerHTML = '<b>都留高校からの所要時間（目安）</b>' +
    TBANDS.map((b) => `<div class="row"><span class="dot" style="background:${b.color}"></span>${b.label}</div>`).join('') +
    '<div class="row"><span class="dot" style="background:#d7263d"></span>都留高校　<span style="color:#8b93a3">破線＝直線距離</span></div>';

  // ------------------------------------------------------------ sidebar filters
  function chip(label, on, n, text) {
    return `<button type="button" class="chip ${on ? 'on' : ''}" data-v="${esc(label)}">${esc(text || label)}${n != null ? `<span class="n">${n}</span>` : ''}</button>`;
  }
  function fieldCounts() {
    const cnt = {};
    for (const u of D.univs) {
      const s = new Set();
      for (const f of u.faculties) for (const x of f.fields) s.add(x);
      for (const x of s) cnt[x] = (cnt[x] || 0) + 1;
    }
    return cnt;
  }
  const FCNT = fieldCounts();
  const PCNT = {};
  for (const u of D.univs) PCNT[u.pref] = (PCNT[u.pref] || 0) + 1;
  function renderFilters() {
    $('#f-field').innerHTML = D.fields.map((f) => chip(f, st.fields.has(f), FCNT[f] || 0)).join('');
    $('#f-region').innerHTML = D.regions.map(([r, ps]) => {
      const n = ps.filter((p) => st.prefs.has(p)).length;
      return `<button type="button" class="chip ${n === ps.length ? 'on' : n ? 'part' : ''}" data-v="${esc(r)}">${esc(r)}</button>`;
    }).join('');
    $('#f-pref').innerHTML = D.regions.map(([r, ps]) => `<div class="pref-row"><span class="pref-r">${esc(r)}</span>${ps.map((p) => chip(p, st.prefs.has(p), PCNT[p] || 0)).join('')}</div>`).join('');
    $('#pref-sum').textContent = st.prefs.size === D.prefs.length ? '全国' : `${st.prefs.size}都道府県を選択中`;
    const types = ['国立', '公立', '私立'].filter((t) => D.univs.some((u) => u.type === t));
    $('#f-type').innerHTML = types.map((t) => chip(t, st.types.has(t))).join('');
    $('#f-method').innerHTML = METHOD_KEYS.map((m) => chip(m, st.methods.has(m), null, METHOD_LABEL[m])).join('');
    $('#time-label').textContent = st.maxTime >= TMAX ? '制限なし' : `${fmtMin(st.maxTime)}以内`;
  }
  function toggle(set, v) { set.has(v) ? set.delete(v) : set.add(v); }
  $('#f-field').addEventListener('click', (e) => { const b = e.target.closest('.chip'); if (!b) return; toggle(st.fields, b.dataset.v); update(); });
  $('#f-pref').addEventListener('click', (e) => { const b = e.target.closest('.chip'); if (!b) return; toggle(st.prefs, b.dataset.v); update(); });
  $('#f-region').addEventListener('click', (e) => {
    const b = e.target.closest('.chip'); if (!b) return;
    const ps = (D.regions.find(([r]) => r === b.dataset.v) || [0, []])[1];
    // 全部選ばれている地方を押すとその地方だけ外す。全国表示のときに押すとその地方だけにする
    if (st.prefs.size === D.prefs.length) { st.prefs = new Set(ps); }
    else if (ps.every((p) => st.prefs.has(p))) ps.forEach((p) => st.prefs.delete(p));
    else ps.forEach((p) => st.prefs.add(p));
    update();
  });
  document.querySelector('[data-pref="all"]').addEventListener('click', () => { st.prefs = new Set(D.prefs); update(); });
  document.querySelector('[data-pref="near"]').addEventListener('click', () => { st.prefs = new Set(['山梨', '長野', '静岡', '東京', '神奈川', '埼玉']); update(); });
  $('#f-type').addEventListener('click', (e) => { const b = e.target.closest('.chip'); if (!b) return; toggle(st.types, b.dataset.v); update(); });
  $('#f-method').addEventListener('click', (e) => { const b = e.target.closest('.chip'); if (!b) return; toggle(st.methods, b.dataset.v); update(); });
  document.querySelector('[data-clear="field"]').addEventListener('click', () => { st.fields.clear(); update(); });
  $('#f-time').addEventListener('input', (e) => { st.maxTime = +e.target.value; update(); });
  $('#sort').addEventListener('change', (e) => { st.sort = e.target.value; update(); });
  const opt = (v, l, sel) => `<option value="${v}" ${sel ? 'selected' : ''}>${l}</option>`;
  $('#f-hsmin').innerHTML = opt('', '下限なし', true) + HS_OPTS.map((v) => opt(v, v.toFixed(1) + '以上')).join('');
  $('#f-hsmax').innerHTML = opt('', '上限なし', true) + HS_OPTS.map((v) => opt(v, v.toFixed(1) + '以下')).join('');
  $('#f-fee').innerHTML = opt('', '制限なし', true) + FEE_OPTS.map((v) => opt(v, v + '万円以下')).join('');
  $('#f-hsmin').addEventListener('change', (e) => { st.hsMin = e.target.value ? +e.target.value : null; update(); });
  $('#f-hsmax').addEventListener('change', (e) => { st.hsMax = e.target.value ? +e.target.value : null; update(); });
  $('#f-fee').addEventListener('change', (e) => { st.feeMax = e.target.value ? +e.target.value : null; update(); });
  let qt;
  $('#q').addEventListener('input', (e) => { clearTimeout(qt); qt = setTimeout(() => { st.q = e.target.value.trim(); update(); }, 150); });

  // ------------------------------------------------------------ list
  function renderList(vis) {
    const byU = new Map();
    for (const v of vis) {
      if (!byU.has(v.u.code)) byU.set(v.u.code, { u: v.u, rows: [] });
      byU.get(v.u.code).rows.push(v);
    }
    let groups = [...byU.values()];
    const minT = (g) => Math.min(...g.rows.map((r) => r.c.travelMin ?? 9999));
    const minD = (g) => Math.min(...g.rows.map((r) => r.c.distKm ?? 9999));
    const gfacs = (g) => { const ks = new Set(); for (const r of g.rows) for (const x of r.facs) if (!r.hits || r.hits.includes(x.key)) ks.add(x.key); return [...ks].map((k) => g.u._facByKey[k]).filter(Boolean); };
    for (const g of groups) {
      const fs = gfacs(g);
      const his = fs.map((f) => f.hsRange).filter(Boolean);
      const nums = his.flatMap((r) => [r.min, r.max]).filter((v) => v != null);
      g.hs = his.length ? { min: nums.length ? Math.min(...nums) : null, max: nums.length ? Math.max(...nums) : null, bf: his.some((r) => r.bf) } : null;
      const fees = fs.map((f) => f.feeRange).filter(Boolean);
      g.fee = fees.length ? [Math.min(...fees.map((r) => r[0])), Math.max(...fees.map((r) => r[1]))] : null;
    }
    const hsKey = (g) => (g.hs ? (g.hs.max != null ? g.hs.max : 30) : -1);
    if (st.sort === 'time') groups.sort((a, b) => minT(a) - minT(b));
    else if (st.sort === 'dist') groups.sort((a, b) => minD(a) - minD(b));
    else if (st.sort === 'name') groups.sort((a, b) => a.u.name.localeCompare(b.u.name, 'ja'));
    else if (st.sort === 'hsdesc') groups.sort((a, b) => hsKey(b) - hsKey(a) || minT(a) - minT(b));
    else if (st.sort === 'hsasc') groups.sort((a, b) => (hsKey(a) < 0 ? 999 : hsKey(a)) - (hsKey(b) < 0 ? 999 : hsKey(b)) || minT(a) - minT(b));
    else if (st.sort === 'fee') groups.sort((a, b) => (a.fee ? a.fee[0] : 9e9) - (b.fee ? b.fee[0] : 9e9) || minT(a) - minT(b));
    else groups.sort((a, b) => D.prefs.indexOf(a.u.pref) - D.prefs.indexOf(b.u.pref) || minT(a) - minT(b));
    for (const g of groups) g.rows.sort((a, b) => (a.c.travelMin ?? 9999) - (b.c.travelMin ?? 9999));

    $('#list-count').textContent = `${groups.length}大学・${vis.length}キャンパス`;
    if (!groups.length) {
      $('#list').innerHTML = '<li class="empty">条件に合う大学がありません。<br>条件をゆるめてみてください。</li>';
      return;
    }
    $('#list').innerHTML = groups.map((g) => {
      const u = g.u;
      const rows = g.rows.map((r) => {
        const fnames = (r.hits ? r.facs.filter((x) => r.hits.includes(x.key)) : r.facs).map((x) => x.f.name.replace(/\s*(新|改|名)$/, '')).join('・');
        return `<div class="camp-row" data-camp="${r.c.id}"><span class="cfac">${esc(r.c.name !== 'キャンパス' ? r.c.name + '：' : '')}${esc(fnames)}</span><span class="tm"><span class="dot" style="background:${tcolor(r.c.travelMin)}"></span>${fmtMin(r.c.travelMin)}</span></div>`;
      }).join('');
      return `<li class="uitem ${st.selected === u.code ? 'active' : ''}" data-code="${u.code}">
        <div class="top"><span class="badge ${TYPE_CLS[u.type]}">${esc(u.type)}</span><span class="badge pref">${esc(u.pref)}</span><span class="uname">${esc(u.name)}</span></div>
        <div class="umeta">${g.hs ? `<span>偏差値 <b>${esc(hsText(g.hs))}</b></span>` : '<span class="note">偏差値 —</span>'}${g.fee ? `<span>初年度 <b>${man(g.fee[0])}</b>${g.fee[1] !== g.fee[0] ? '～' : ''}</span>` : ''}</div>
        ${rows}</li>`;
    }).join('');
  }
  $('#list').addEventListener('click', (e) => {
    const li = e.target.closest('.uitem');
    if (!li) return;
    const row = e.target.closest('.camp-row');
    openDetail(li.dataset.code, row ? row.dataset.camp : null, true);
  });
  $('#list').addEventListener('mouseover', (e) => {
    const row = e.target.closest('.camp-row');
    if (row && markers.has(row.dataset.camp)) markers.get(row.dataset.camp).openTooltip();
  });

  // ------------------------------------------------------------ update
  let lastVis = [];
  let fitKey = '';
  function fitVisible(force) {
    const pts = lastVis.filter((v) => v.c.lat != null).map((v) => [v.c.lat, v.c.lng]);
    pts.push([O.lat, O.lng]);
    const key = pts.map((p) => p.join(',')).join('|');
    if (!force && key === fitKey) return;
    fitKey = key;
    const right = st.selected ? Math.min(760, window.innerWidth * 0.62) + 30 : 30;
    map.flyToBounds(L.latLngBounds(pts).pad(0.08), { paddingTopLeft: [30, 30], paddingBottomRight: [right, 30], maxZoom: 11, duration: .5 });
  }
  function update(noFit) {
    renderFilters();
    lastVis = visibleCampuses();
    renderMap(lastVis);
    renderList(lastVis);
    if (st.selected) renderDetail();
    if (!noFit) fitVisible(false);
  }
  const FitCtl = L.Control.extend({
    options: { position: 'topleft' },
    onAdd() {
      const b = L.DomUtil.create('button', 'fit-btn');
      b.type = 'button'; b.title = '表示中の大学がすべて入るように地図を合わせる'; b.textContent = '全体表示';
      L.DomEvent.on(b, 'click', (e) => { L.DomEvent.stop(e); fitVisible(true); });
      return b;
    },
  });
  map.addControl(new FitCtl());

  // ------------------------------------------------------------ detail panel
  let tab = 'overview';
  function openDetail(code, campId, fly) {
    st.selected = code;
    const u = D.univs.find((x) => x.code === code);
    if (!u) return;
    renderDetail();
    if (!u._loaded) loadDetail(u).then(() => { if (st.selected === code) renderDetail(); }).catch(() => {
      if (st.selected === code) $('.dbody').innerHTML = `<div class="warn">詳細データ（data/u/${esc(code)}.js）を読み込めませんでした。ファイル一式がそろっているか確認してください。</div>`;
    });
    $('#detail').classList.add('open');
    $('#detail').setAttribute('aria-hidden', 'false');
    document.querySelectorAll('.uitem').forEach((el) => el.classList.toggle('active', el.dataset.code === code));
    const camps = u.campuses.filter((c) => c.lat != null && !c.outside);
    if (fly && camps.length) {
      const target = campId ? camps.find((c) => c.id === campId) : null;
      // 詳細パネルが右側を覆うので、左にずらして表示する
      const pad = { paddingTopLeft: [40, 40], paddingBottomRight: [Math.min(760, window.innerWidth * 0.62) + 40, 40] };
      if (target) map.flyTo(offsetLatLng(target), Math.max(map.getZoom(), 11), { duration: .6 });
      else map.flyToBounds(L.latLngBounds(camps.map((c) => [c.lat, c.lng])).pad(0.3), Object.assign({ maxZoom: 12, duration: .6 }, pad));
    }
    renderMap(lastVis);
  }
  function offsetLatLng(c) {
    const z = Math.max(map.getZoom(), 11);
    const p = map.project([c.lat, c.lng], z);
    const shift = Math.min(760, window.innerWidth * 0.62) / 2;
    return map.unproject(p.add([shift, 0]), z);
  }
  function closeDetail() {
    st.selected = null;
    $('#detail').classList.remove('open');
    $('#detail').setAttribute('aria-hidden', 'true');
    document.querySelectorAll('.uitem').forEach((el) => el.classList.remove('active'));
    renderMap(lastVis);
  }
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (!$('#about').hidden) $('#about').hidden = true; else closeDetail(); } });

  function renderDetail() {
    const u = D.univs.find((x) => x.code === st.selected);
    if (!u) return;
    const scroll = $('.dbody') ? $('.dbody').scrollTop : 0;
    const keepScroll = renderDetail._last === u.code + tab;
    renderDetail._last = u.code + tab;
    const tabs = [['overview', '概要・キャンパス'], ['general', '一般選抜'], ['sched', '入試日程'], ['rec', '学校推薦型・総合型'], ['src', '出典・リンク']];
    $('#detail-inner').innerHTML = `
      <div class="dhead">
        <div class="row1">
          <div>
            <div class="meta"><span class="badge ${TYPE_CLS[u.type]}">${esc(u.type)}</span><span class="badge pref">${esc(u.pref)}</span>
              <a href="${esc(u.hp)}" target="_blank" rel="noopener">大学公式サイト</a>
              ${u.admissionUrl ? `<a href="${esc(u.admissionUrl)}" target="_blank" rel="noopener">入試情報（公式）</a>` : ''}</div>
            <h2>${esc(u.name)}</h2>
          </div>
          <button class="close-btn" type="button" id="dclose" title="閉じる（Esc）">×</button>
        </div>
        <p class="blurb">${esc(u.blurb)}${u.blurbAuto ? '<span class="note">（Kei-Netの沿革・学部一覧から自動作成）</span>' : ''}</p>
        <div class="tabs">${tabs.map(([k, l]) => `<button type="button" class="tab ${tab === k ? 'on' : ''}" data-tab="${k}">${l}</button>`).join('')}</div>
      </div>
      <div class="dbody">${!u._loaded && tab !== 'src' ? '<p class="note" style="padding:20px">読み込み中…</p>' : tab === 'overview' ? overviewHtml(u) : tab === 'general' ? generalHtml(u) : tab === 'sched' ? schedHtml(u) : tab === 'rec' ? recHtml(u) : srcHtml(u)}</div>`;
    $('#dclose').addEventListener('click', closeDetail);
    $('#detail-inner').querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => { tab = b.dataset.tab; renderDetail(); }));
    const of = $('#onlyfield');
    if (of) of.addEventListener('change', (e) => { st.onlyField = e.target.checked; renderDetail(); });
    $('#detail-inner').querySelectorAll('[data-jump]').forEach((b) => b.addEventListener('click', () => {
      const t = document.getElementById(b.dataset.jump);
      if (t) $('.dbody').scrollTo({ top: t.offsetTop - 60, behavior: 'smooth' });
    }));
    $('#detail-inner').querySelectorAll('[data-flyto]').forEach((b) => b.addEventListener('click', () => {
      const c = u.campuses.find((x) => x.id === b.dataset.flyto);
      if (c) { map.flyTo(offsetLatLng(c), Math.max(map.getZoom(), 13), { duration: .6 }); const m = markers.get(c.id); if (m) setTimeout(() => m.openTooltip(), 700); }
    }));
    if (keepScroll) $('.dbody').scrollTop = scroll;
  }

  const fieldTags = (fs) => (fs || []).map((x) => `<span class="ftag ${st.fields.has(x) ? 'hit' : ''}">${esc(x)}</span>`).join('');
  const facLabel = (name) => esc(String(name).replace(/\s*(新|改|名)$/, (m) => ({ '新': '（新設）', '改': '（改組）', '名': '（名称変更）' }[m.trim()])));

  function filterToggle() {
    if (!facFilterOn()) return '';
    const conds = [];
    if (st.fields.size) conds.push([...st.fields].join('・'));
    if (hsActive()) conds.push(`偏差値${st.hsMin != null ? st.hsMin.toFixed(1) : ''}～${st.hsMax != null ? st.hsMax.toFixed(1) : ''}`);
    if (st.feeMax != null) conds.push(`初年度${st.feeMax}万円以下`);
    return `<label class="toggle"><input type="checkbox" id="onlyfield" ${st.onlyField ? 'checked' : ''}> 絞り込み条件（${esc(conds.join('／'))}）に合う学部だけ表示</label>`;
  }

  // ---------- overview
  function overviewHtml(u) {
    const camps = u.campuses.map((c) => {
      const fac = c.fac.map(([k, note]) => {
        const f = u._facByKey[k];
        return (f ? facLabel(f.full) : esc(k)) + (note ? `<small class="note">${esc(note)}</small>` : '');
      }).join('、');
      return `<div class="card">
        <h4><span>${esc(c.name)}</span>${c.outside ? '' : `<button class="link" type="button" data-flyto="${c.id}">地図で見る</button>`}</h4>
        ${c.outside ? `<div class="note"><b>対象の6都県の外にあるキャンパス</b>のため、地図と所要時間には含めていません。</div>` : `<div><span class="bigtime" style="color:${tcolor(c.travelMin)}">${fmtMin(c.travelMin)}</span> <span class="note">都留高校からの${c.est ? '<b>推定</b>' : '目安'}｜直線距離 ${c.distKm}km</span></div>
        <div class="route">${esc(c.route)}${c.est ? '<div class="note">※ 最寄りの主要駅までの時間と、駅からの距離をもとに計算した推定値です。駅からはバス・徒歩などになります。</div>' : ''}</div>`}
        <dl class="kv"><dt>学部</dt><dd>${fac || '—'}</dd><dt>所在地</dt><dd>${esc(c.address)}</dd><dt>アクセス</dt><dd>${c.access.map(esc).join('<br>')}</dd></dl>
      </div>`;
    }).join('');
    const facRows = u.faculties.filter((f) => !facFilterOn() || !st.onlyField || facOk(f)).map((f) => {
      const camp = f.campuses.map((id) => u.campuses.find((c) => c.id === id)).filter(Boolean).map((c) => esc(c.name)).join('・');
      const used = new Set();
      const hsOf = (name) => {
        const i = f.hs.findIndex((r, j) => !used.has(j) && loose(r.dep) && (loose(r.dep) === loose(name) || loose(name).endsWith(loose(r.dep).replace(/^.*－/, ''))));
        if (i < 0) return '';
        used.add(i);
        return f.hs[i].hs;
      };
      const deps = f.departments.map((d) => { const h = hsOf(d.name); return `<tr class="${st.fields.size && depMatchesField(d.fields) ? 'hit' : ''}"><td>${esc(d.name)}</td><td class="num">${d.capacity != null ? d.capacity + '人' : '—'}</td><td class="num">${h ? `<b>${esc(h)}</b>` : '<span class="note">—</span>'}</td><td>${fieldTags(d.fields)}</td></tr>`; }).join('');
      const rest = f.hs.filter((r, j) => !used.has(j));
      const restHtml = rest.length ? `<div class="hs-rest"><span class="note">河合塾の区分ごとのボーダー偏差値：</span>${rest.map((r) => `<span class="hs-chip">${esc(r.dep || '学部全体')} <b>${esc(r.hs || '—')}</b></span>`).join('')}</div>` : '';
      const hsr = hsText(f.hsRange);
      const head = `<div class="fac-sum">${hsr ? `<span>偏差値 <b>${esc(hsr)}</b></span>` : '<span class="note">偏差値 掲載なし</span>'}${f.rateRange ? `<span>共テ得点率 <b>${f.rateRange[0] === f.rateRange[1] ? f.rateRange[0] : f.rateRange[0] + '～' + f.rateRange[1]}%</b></span>` : ''}${f.feeRange ? `<span>初年度納入金 <b>${man(f.feeRange[0])}${f.feeRange[1] !== f.feeRange[0] ? '～' + man(f.feeRange[1]) : ''}</b></span>` : '<span class="note">学費 掲載なし</span>'}</div>`;
      const fees = f.fees.length ? `<details class="fees"><summary class="note">▶ 学費の内訳（${esc(u.feeYear)}・Kei-Net）</summary><table class="t"><tr><th>区分</th><th>内訳</th><th class="num">初年度合計</th></tr>${f.fees.map((x) => `<tr><td>${esc(x.label || '学部共通')}</td><td>${Object.entries(x.raw).filter(([k]) => !/^上記合計額/.test(k)).map(([k, v]) => `${esc(k)} ${esc(v)}`).join('<br>')}${x.note ? `<div class="note">${esc(x.note)}</div>` : ''}</td><td class="num">${x.totals.length ? x.totals.map((t) => `${t[0] ? esc(t[0]) + '：' : ''}<b>${num(t[1])}円</b>`).join('<br>') : x.total ? `<b>${num(x.total)}円</b>` : '—'}</td></tr>`).join('')}</table></details>` : '';
      return `<div class="fac-block" id="ov-${esc(f.key)}">
        <h4>${facLabel(f.full)} <span class="note">${camp ? '｜' + camp : ''}</span></h4>
        ${head}
        <table class="t"><tr><th>学科・専攻・コース</th><th class="num">入学定員</th><th class="num">偏差値</th><th>分野</th></tr>${deps}</table>
        ${restHtml}${fees}
        ${f.desc ? `<details style="margin-top:6px"><summary class="note">学部の特色（河合塾「栄冠めざして」より）</summary><p style="white-space:pre-wrap;line-height:1.7;font-size:13px">${esc(f.desc)}</p></details>` : ''}
      </div>`;
    }).join('');
    return `
      <div class="sec"><h3>キャンパスと都留高校からの行き方</h3>
        <p class="note">所要時間は都留高校→大月駅（徒歩約10分）と乗換・待ち時間を含めたおおよその目安です。実際の時刻表アプリで確認してください。</p>
        <div class="cards">${camps}</div></div>
      <div class="sec"><h3>学部・学科（入学定員・偏差値・学費）</h3>
        <div class="toolbar">${filterToggle()}<span class="note">出典：Kei-Net「学部・学科」「偏差値（ボーダーライン）」「学費」</span></div>
        <p class="note">偏差値は河合塾が予想する<b>ボーダー偏差値</b>（${esc(u.borderYear || '')}・合格可能性50％のライン、一般選抜の個別試験）です。「BF」はボーダー・フリー（不合格者が少なくボーダーを設定できない）。共テ得点率は共通テストのボーダー得点率です。学費は<b>初年度納入金</b>（${esc(u.feeYear || '')}）で、2年目以降は入学金がなくなります。</p>
        ${facRows || '<p class="note">選択中の分野に当てはまる学部はありません。</p>'}
        ${(u.extraFee || []).length ? `<details class="fees"><summary class="note">▶ 学部に結びつけられなかった学費の区分（改組前の学部名など・Kei-Net掲載のまま）</summary><table class="t"><tr><th>区分</th><th class="num">初年度合計</th></tr>${u.extraFee.map((x) => `<tr><td>${esc(x.fac)}</td><td class="num">${x.totals.length ? x.totals.map((t) => `${t[0] ? esc(t[0]) + '：' : ''}<b>${num(t[1])}円</b>`).join('<br>') : x.total ? `<b>${num(x.total)}円</b>` : '—'}</td></tr>`).join('')}</table></details>` : ''}</div>`;
  }

  // ---------- subjects table
  const cleanName = (s) => String(s).replace(/^[①②③④]\s*/, '').replace(/^理科基礎\s+/, '').replace(/^英語\s+([RL])$/, '英語$1').trim();
  function scoreHtml(t) {
    if (!t || !t.score) return '<p class="note">情報なし</p>';
    const s = t.score;
    const info = Object.entries(t.info || {}).filter(([k, v]) => v && v !== '－').map(([k, v]) => `${esc(k.replace(/\s+/g, ''))}：<b>${esc(v)}</b>`).join('　');
    const rows = s.items.map((g) => {
      const subs = g.subjects.map(([n, m, p]) => `<span class="mk"><i>${esc(m)}</i>${esc(cleanName(n))}${p ? `<small>(${esc(p)})</small>` : ''}</span>`).join('');
      const extra = [g.count ? `${esc(g.count)}科目` : '', g.range ? esc(g.range) : '', g.note ? esc(g.note) : ''].filter(Boolean).join('／');
      return `<tr><td class="g">${esc(g.group)}</td><td>${subs}${extra ? `<div class="note">${extra}</div>` : ''}</td><td class="p">${esc(g.pts && g.pts !== '－' ? g.pts.replace(/\s*第１$/, '') : '')}${/第１$/.test(g.pts || '') ? '<div class="note">第1解答科目</div>' : ''}</td></tr>`;
    }).join('');
    return `<div class="testbox"><h5><span>${esc(t.name)}</span><span>${s.total != null ? '満点 ' + esc(s.total) : ''}</span></h5>
      ${info ? `<div class="info">${info}</div>` : ''}
      ${rows ? `<table class="subj">${rows}</table>` : '<p class="note">課される科目の記載なし</p>'}
      ${s.eng ? `<div class="remark">英語資格・検定試験：${esc(s.eng)}</div>` : ''}
      ${s.other ? `<div class="remark">その他：${esc(s.other)}</div>` : ''}
      ${s.remarks ? `<div class="remark">備考：${esc(s.remarks)}</div>` : ''}</div>`;
  }

  // ---------- general
  function generalHtml(u) {
    const facs = groupBy(u.general, (g) => g.key);
    const resBy = groupBy(u.generalResults.filter((r) => !/^【/.test(r.fac)), (r) => r.key);
    const keys = uniq([...facs.keys(), ...resBy.keys()]);
    const blocks = [];
    const nav = [];
    for (const k of keys) {
      const f = u._facByKey[k];
      let list = facs.get(k) || [];
      if (st.fields.size && st.onlyField) list = list.filter((g) => depMatchesField(g.fields) || (f && facMatchesField(f) && !g.dep));
      if (facFilterOn() && st.onlyField && f && !(facMatchesHs(f) && facMatchesFee(f))) list = [];
      const res = resBy.get(k) || [];
      if (facFilterOn() && st.onlyField && !list.length && !(f && facOk(f))) continue;
      const name = u._facFull[k] || (f ? f.full : (res[0] && res[0].fac) || k);
      nav.push(`<button type="button" class="chip" data-jump="g-${esc(k)}">${facLabel(name)}</button>`);
      const exams = list.map((g) => {
        const r = g.res;
        const bd = g.border && (g.border.hs || g.border.rate) ? `<div class="bd">ボーダー ${g.border.hs ? `偏差値 <b>${esc(g.border.hs)}</b>` : ''}${g.border.hs && g.border.rate ? '・' : ''}${g.border.rate ? `共テ <b>${esc(g.border.rate)}</b>` : ''}</div>` : '';
        const ratio = r ? `<div class="ratio">${u.resultYear}年度 実質倍率 <b>${r.ratio != null ? r.ratio.toFixed(1) : '—'}</b>${r.agg ? `<br><span class="note">（${r.agg === '共テ' ? '共テ利用' : '一般'}方式全体の値）</span>` : ''}<br>志願${num(r.app)}・受験${num(r.exam)}・合格${num(r.pass_)}${bd}</div>` : `<div class="ratio note">実質倍率：下の結果表を参照${bd}</div>`;
        return `<details class="exam"><summary>
            <div class="ttl"><span class="m ${esc(g.method.replace(/[^前中後期]/g, ''))}">${esc(g.method)}</span>${esc(g.dep || '（学部一括）')}　<span class="note">募集人員 ${esc(g.cap || '—')}</span><div>${fieldTags(g.fields)}</div>${g.sched ? `<div class="sched-inline">${g.sched.map((x) => `<span>${g.sched.length > 1 ? `<i>${esc(x.method)}</i>` : ''}出願締切 <b>${esc(x.deadline)}</b>　試験 <b>${esc(x.exam)}</b>　発表 <b>${esc(x.announce)}</b>　手続締切 <b>${esc(x.procedure)}</b></span>`).join('')}</div>` : ''}</div>${ratio}</summary>
          <div class="body"><div class="two-col">${g.tests.map(scoreHtml).join('')}</div>
          ${(g.notes || []).map((n) => `<div class="remark">${esc(n)}</div>`).join('')}</div></details>`;
      }).join('');
      const rtab = res.length ? `<table class="t" style="margin-top:6px"><tr><th>学科等／日程（${u.resultYear}年度入試）</th><th class="num">志願者</th><th class="num">受験者</th><th class="num">合格者</th><th class="num">実質倍率</th></tr>
        ${res.map((r) => `<tr><td>${esc(r.dep)}${r.method ? '／' + esc(r.method) : ''}</td><td class="num">${num(r.app)}</td><td class="num">${num(r.exam)}</td><td class="num">${num(r.pass_)}${r.extra ? `<small class="note">${esc(r.extra)}</small>` : ''}</td><td class="num"><b>${r.ratio != null ? r.ratio.toFixed(1) : '—'}</b></td></tr>`).join('')}</table>` : '<p class="note">入試結果の掲載なし</p>';
      blocks.push(`<div class="fac-block" id="g-${esc(k)}"><h4>${facLabel(name)}</h4>
        ${exams || '<p class="note">' + u.subjectYear + 'の一般選抜の科目情報なし</p>'}
        <details ${list.length ? '' : 'open'}><summary class="note" style="cursor:pointer">▶ ${u.resultYear}年度 一般選抜の入試結果（全件）</summary>${rtab}</details>
        ${f && f.hsm && f.hsm.length ? `<details><summary class="note" style="cursor:pointer">▶ 河合塾ボーダー（方式別・${esc(u.borderYear)}）</summary><table class="t" style="margin-top:6px"><tr><th>学科等</th><th>方式・日程</th><th class="num">共テ得点率</th><th class="num">偏差値</th></tr>${f.hsm.map((x) => `<tr><td>${esc(x.dep)}</td><td>${esc(x.method)}</td><td class="num">${esc(x.rate || '—')}</td><td class="num">${esc(x.hs || '—')}</td></tr>`).join('')}</table></details>` : ''}</div>`);
    }
    const total = u.generalResults.filter((r) => /^【/.test(r.fac));
    return `
      <div class="warn">科目は <b>${esc(u.subjectYear)}</b>（Kei-Net掲載の予定）、倍率は <b>${u.resultYear}年度入試</b>の実績で、<b>実質倍率＝受験者÷合格者</b>（受験者不明のときは志願者÷合格者）です。大学公式の発表には「志願倍率＝志願者÷募集人員」が載っていることが多く、数字が大きく違うことがあります。必ず大学の<b>学生募集要項</b>で最終確認してください。</div>
      <div class="toolbar" style="margin-top:10px">${filterToggle()}<span class="note">各行をクリックすると共通テスト・個別試験の科目と配点が開きます。</span></div>
      <div class="legend-marks">●必須　○教科内で選択　◇他の教科と選択　（「●1」など数字付きは2つで1科目扱い）　ボーダーは河合塾の予想（${esc(u.borderYear || '')}）です。</div>
      <div class="facnav">${nav.join('')}</div>
      ${blocks.join('') || '<p class="note">表示できる一般選抜の情報がありません。</p>'}
      ${total.length ? `<div class="sec"><h3>大学全体（${u.resultYear}年度）</h3><table class="t"><tr><th>区分</th><th class="num">志願者</th><th class="num">受験者</th><th class="num">合格者</th><th class="num">実質倍率</th></tr>${total.map((r) => `<tr><td>${esc(r.dep)}</td><td class="num">${num(r.app)}</td><td class="num">${num(r.exam)}</td><td class="num">${num(r.pass_)}</td><td class="num"><b>${r.ratio != null ? r.ratio.toFixed(1) : '—'}</b></td></tr>`).join('')}</table></div>` : ''}`;
  }

  // ---------- schedule
  // 国公立の全国共通の日程（文部科学省「2027年度入学者選抜についての実施要領」国立大学・公立大学）
  const NATIONAL_FRAME = {
    common: [['大学入学共通テスト（本試験）', '2027年1月16日（土）・17日（日）'], ['個別試験（二次）の出願期間', '1月25日（月）～2月3日（水）　※締切の時刻・必着か消印有効かは大学ごとに違います']],
    rows: [
      ['前期日程', '2月25日から', '国立 3月6日～10日／公立 3月1日～10日', '3月15日'],
      ['公立大学中期日程', '3月8日以降', '3月20日～24日', '3月27日までに各大学が設定'],
      ['後期日程', '3月12日以降', '3月20日～24日', '国立 3月27日／公立 3月27日までに各大学が設定'],
    ],
    note: '2段階選抜（第1段階）の結果発表：前期 2月10日まで、中期 2月18日まで、後期 2月28日まで。前期日程で合格し3月15日までに入学手続をした人は、中期・後期に合格しても合格者になりません。',
  };
  const SCHED_LEGEND = '（消）＝消印有効／（必）＝必着／「自」＝入試日を自由に選べる／「指」＝入試日が指定される／日程を「・」「～」でつないだものは、そのすべての日に受験が必要。「-」は個別の試験なし（共通テストのみ）。';
  function schedHtml(u) {
    const kNat = u.type !== '私立';
    const frame = kNat ? `<div class="sec"><h3>国公立大学の共通日程（2027年度入試）</h3>
        <table class="t"><tr><th>項目</th><th>日程</th></tr>${NATIONAL_FRAME.common.map(([a, b]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td></tr>`).join('')}</table>
        <table class="t" style="margin-top:8px"><tr><th>日程</th><th>試験</th><th>合格発表</th><th>入学手続締切</th></tr>${NATIONAL_FRAME.rows.filter((r) => u.type === '公立' || !/公立大学中期/.test(r[0])).map((r) => `<tr><td><b>${esc(r[0])}</b></td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td>${esc(r[3])}</td></tr>`).join('')}</table>
        <p class="note">${esc(NATIONAL_FRAME.note)}</p>
        <p class="note">出典：文部科学省「国立大学／公立大学の2027年度入学者選抜についての実施要領」。大学・学部ごとの正確な試験日・発表日・手続締切は、<a href="${esc(u.admissionUrl || u.hp)}" target="_blank" rel="noopener">大学公式の入試情報</a>の学生募集要項で確認してください。</p></div>` : '';
    let list = u.schedule || [];
    if (facFilterOn() && st.onlyField) list = list.filter((it) => { const f = u._facByKey[it.key]; return !f || facOk(f); });
    const byFac = groupBy(list, (it) => it.fac);
    const blocks = [...byFac.entries()].map(([fac, items]) => `<div class="fac-block"><h4>${esc(fac)}</h4>
        <table class="t sched"><tr><th>学科等</th><th>日程・方式</th><th>出願締切</th><th>入試日</th><th>合格発表</th><th>手続締切</th></tr>
        ${items.map((it) => `<tr><td>${esc(it.deps || '学部全体')}</td><td>${esc(it.method)}</td><td><b>${esc(it.deadline)}</b></td><td>${esc(it.exam)}</td><td>${esc(it.announce)}</td><td><b>${esc(it.procedure)}</b></td></tr>`).join('')}</table></div>`).join('');
    const ven = (u.venues || []).length ? `<div class="sec"><h3>試験会場（一般選抜）</h3><table class="t"><tr><th>日程・方式</th><th>学部（学科）</th><th>入試日</th><th>試験会場</th></tr>
        ${u.venues.map((v) => `<tr><td>${esc(v.label)}</td><td>${esc(v.fac || '全学部')}</td><td>${esc(v.exam)}</td><td>${esc(v.venue).replace(/甲府|東京|八王子|立川|新宿|横浜|松本/g, (m) => `<b class="near">${m}</b>`)}</td></tr>`).join('')}</table>
        <p class="note">オレンジ色は都留高校から行きやすい会場（甲府・東京など）です。遠くの大学でも、地方会場で受けられることがあります。会場は大学に指定・制限されることがあります。</p></div>` : '';
    const indiv = blocks ? `<div class="sec"><h3>一般選抜の日程（${esc(u.subjectYear)}）</h3><p class="note">${esc(SCHED_LEGEND)}</p>
        <div class="toolbar">${filterToggle()}</div>${blocks}</div>` :
      (kNat ? `<div class="warn">大学・学部ごとの日程は、Kei-Netでは12月下旬ごろに掲載される予定で、まだ載っていません。上の共通日程を目安にしてください。</div>` : `<div class="warn">Kei-Netにこの大学の一般選抜の日程が載っていません。<a href="${esc(u.admissionUrl || u.hp)}" target="_blank" rel="noopener">大学公式の入試情報</a>で確認してください。</div>`);
    return `<div class="warn">日程は Kei-Net（河合塾）と文部科学省の資料によるもので、Kei-Net に載っているのは<b>出願の締切日</b>です。<b>出願の受付開始日・締切の時刻</b>は大学ごとに違うので、必ず学生募集要項で確認してください。学校推薦型・総合型選抜の日程は「学校推薦型・総合型」タブの各募集に載っています。</div>
      ${frame}${indiv}${ven}`;
  }

  // ---------- recommend / AO
  function recHtml(u) {
    if (!u.recommend.length && !u.recResults.length) {
      return `<div class="warn">Kei-Netには、この大学の学校推薦型選抜・総合型選抜の情報が掲載されていません。実施の有無を含め、<a href="${esc(u.admissionUrl || u.hp)}" target="_blank" rel="noopener">大学公式の入試情報</a>で確認してください。</div>`;
    }
    let list = u.recommend;
    if (st.fields.size && st.onlyField) list = list.filter((r) => depMatchesField(r.fields));
    const byKind = groupBy(list, (r) => r.kind);
    const sec = [];
    for (const kind of ['学校推薦型選抜', '総合型選抜']) {
      const L2 = byKind.get(kind) || [];
      const resK = u.recResults.filter((r) => r.kind === kind);
      if (!L2.length && !resK.length) continue;
      const items = L2.map((r) => {
        const req = Object.entries(r.req).map(([k, v]) => `<span><b>${esc(k)}</b>${esc(v)}</span>`).join('');
        const sched = r.schedule.length ? `<table class="t sched"><tr><th></th><th>出願締切</th><th>試験日</th><th>合格発表</th><th>手続締切</th></tr>${r.schedule.map((s) => `<tr><td>${esc(s.stage)}</td><td>${esc(s.deadline)}</td><td>${esc(s.exam)}</td><td>${esc(s.announce)}</td><td>${esc(s.procedure)}</td></tr>`).join('')}</table>` : '';
        const stages = r.stages.map((s) => `<div style="margin-top:6px"><b>${esc(s.title)}</b>：${esc(s.subjects)}${s.remarks ? `<div class="remark">${esc(s.remarks)}</div>` : ''}</div>`).join('');
        const usesKyotsu = r.stages.some((s) => /共通テスト/.test(s.subjects));
        return `<details class="exam"><summary><div class="ttl"><span class="m ${kind === '総合型選抜' ? 'ao' : 'rec'}">${kind === '総合型選抜' ? '総合型' : '推薦'}</span>${esc(r.fac)} ${esc(r.dep)}${r.sub ? '（' + esc(r.sub) + '）' : ''}
            <div class="note">${esc(r.name)}　募集人員 ${esc(r.cap || '—')}${usesKyotsu ? '　<b style="color:#c0661b">共通テストあり</b>' : '　共通テストなし'}</div><div>${fieldTags(r.fields)}</div></div>
            <div class="ratio">${r.req['評定／概評'] ? `評定 <b>${esc(r.req['評定／概評'])}</b>以上` : ''}</div></summary>
          <div class="body">
            ${req ? `<div class="note">出願要件</div><div class="req">${req}</div>` : ''}
            ${r.notes.map((n) => `<div class="remark">${esc(n)}</div>`).join('')}
            ${r.docs ? `<div style="margin-top:6px"><b>出願書類</b>：${esc(r.docs)}</div>` : ''}
            ${stages}
            ${sched ? `<div style="margin-top:8px">${sched}</div>` : ''}
          </div></details>`;
      }).join('');
      const rtab = resK.length ? `<table class="t"><tr><th>学部・学科等／区分（${resK[0] ? esc(u.recResultYear) : ''}年度入試）</th><th class="num">募集</th><th class="num">志願者</th><th class="num">受験者</th><th class="num">合格者</th><th class="num">実質倍率</th></tr>
        ${resK.map((r) => `<tr><td>${esc(r.fac)}　${esc(r.label)}</td><td class="num">${num(r.cap)}</td><td class="num">${num(r.app)}</td><td class="num">${num(r.exam)}</td><td class="num">${num(r.pass_)}</td><td class="num"><b>${r.ratio != null ? r.ratio.toFixed(1) : '—'}</b></td></tr>`).join('')}</table>` : '<p class="note">結果の掲載なし</p>';
      sec.push(`<div class="sec"><h3>${kind}</h3>${items || '<p class="note">選択中の分野に当てはまる募集はありません。</p>'}
        <details style="margin-top:8px"><summary class="note" style="cursor:pointer">▶ ${esc(u.recResultYear || '')}年度 ${kind}の入試結果（全件）</summary>${rtab}</details></div>`);
    }
    return `<div class="warn">出願要件・日程・試験内容は <b>${esc(u.subjectYear)}</b>（Kei-Net掲載）の情報です。倍率は実質倍率（受験者÷合格者）で計算しています。指定校推薦は大学が公表していないため載っていません。</div>
      <div class="toolbar" style="margin-top:10px">${filterToggle()}</div>${sec.join('')}`;
  }

  // ---------- sources
  function srcHtml(u) {
    const k = u.keinet;
    const li = (lbl, url, note) => url ? `<li><span class="lbl">${lbl}</span><a href="${esc(url)}" target="_blank" rel="noopener">${esc(url)}</a>${note ? ` <span class="note">${note}</span>` : ''}</li>` : '';
    return `
      <div class="sec"><h3>大学公式（一次情報）</h3><ul class="src-list">
        ${li('大学公式サイト', u.hp)}
        ${li('入試情報（学部）', u.admissionUrl)}
        ${u.resultUrl ? li('入試結果・選抜状況', u.resultUrl, '倍率の根拠') : '<li><span class="lbl">入試結果・選抜状況</span><span class="note">公式ページを特定できませんでした。入試情報のページからたどってください。</span></li>'}
      </ul></div>
      <div class="sec"><h3>河合塾 Kei-Net（このアプリのデータの取得元）</h3><ul class="src-list">
        ${li('学部・学科', k.dept)}${li('キャンパス所在地', k.campus)}${li('入試科目（一般）', k.subject)}${li('入試結果（一般）', k.result)}
        ${li('学校推薦型選抜', k.rec)}${li('総合型選抜', k.ao)}${li('入試結果（推薦・総合）', k.recResult)}
        ${li('偏差値（ボーダーライン）', k.border, '偏差値・共テ得点率の根拠')}${li('入試日程・会場', k.schedule, '出願締切・入試日・発表・手続締切の根拠')}${li('学費', k.expense, '初年度納入金の根拠')}
      </ul>
      <p class="note">Kei-Netは河合塾が大学の発表をもとにまとめたものです。本アプリの数値は ${esc(D.checked)} に取得しました。</p></div>
      <div class="sec"><h3>その他</h3><ul class="src-list">
        ${u.type !== '私立' ? `${li('国立大学の日程（文部科学省）', 'https://www.mext.go.jp/content/20260928-mxt_daigakuc02-000052178_5-9.pdf', '国立大学の2027年度入学者選抜についての実施要領')}${li('公立大学の日程（文部科学省）', 'https://www.mext.go.jp/content/20260928-mxt_daigakuc02-000052178_5-9-1.pdf', '公立大学の2027年度入学者選抜についての実施要領')}` : ''}
        ${li('キャンパスの座標', 'https://msearch.gsi.go.jp/address-search/AddressSearch', '国土地理院 住所検索APIで住所から変換')}
        <li><span class="lbl">所要時間・経路</span><span class="note">一般的な経路から作った目安です（${esc(D.checked)}時点）。「推定」と書かれたものは、主要駅までの時間と駅からの距離から計算した値です。実際の乗換案内で確認してください。</span></li>
      </ul></div>`;
  }

  // ------------------------------------------------------------ util
  function groupBy(arr, fn) { const m = new Map(); for (const x of arr) { const k = fn(x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); } return m; }
  function uniq(a) { return [...new Set(a)]; }

  // ------------------------------------------------------------ about
  $('#about-body').innerHTML = `
    <p>山梨県立都留高等学校（${esc(O.address)}）を起点に、全国の大学を地図で比べるためのアプリです。国公立・私立あわせて${D.univs.length}大学を収録しています。</p>
    <ul>
      <li><b>地図の色</b>：都留高校からの所要時間の目安です。破線の円は直線距離です。</li>
      <li><b>分野で絞り込み</b>：学科名から自動で分野を付けています。気になる分野を選ぶと、当てはまる学部があるキャンパスだけが表示されます。</li>
      <li><b>偏差値・学費で絞り込み</b>：河合塾のボーダー偏差値の範囲や、初年度納入金の上限で学部を絞れます。一覧は偏差値順・学費順にも並べ替えられます。</li>
      <li><b>詳細</b>：マーカーか左の一覧をクリックすると、学部・学科、一般選抜の科目と配点、${'推薦・総合型の出願要件'}、前年度の倍率、根拠リンクが見られます。</li>
    </ul>
    <h3>データについて</h3>
    <ul>
      <li>学部・入試科目・推薦／総合型の情報：河合塾 Kei-Net（大学の発表をもとにした情報）。科目は ${esc(D.univs[0].subjectYear)} の予定です。私立大学の「特色」欄は、Kei-Netの沿革と学部一覧から自動で作った説明です。</li>
      <li>倍率：前年度（${esc(D.univs[0].resultYear)}年度入試）の<b>実質倍率（受験者÷合格者）</b>です。私立大学は学科ごとに「一般方式全体」「共テ利用方式全体」でまとめて発表されていることが多く、その場合は方式全体の値を表示しています。大学の発表に多い「志願倍率（志願者÷募集人員）」とは別の数字です。</li>
      <li>入試日程：私立大学はKei-Netの「入試日程・会場」（出願締切・入試日・合格発表・手続締切）。国公立大学は大学別の日程がまだKei-Netに載っていないため、文部科学省の実施要領にある全国共通の日程を載せています。</li>
      <li>偏差値：河合塾のボーダー偏差値・共通テストボーダー得点率（${esc((D.univs.find((u) => u.borderYear) || {}).borderYear || '')}の予想）。合格可能性50％のラインで、模試の偏差値と比べるための目安です。</li>
      <li>学費：Kei-Net掲載の初年度納入金（${esc((D.univs.find((u) => u.feeYear) || {}).feeYear || '')}）。教科書代・実習費などが別にかかることがあります。</li>
      <li>キャンパスの位置：国土地理院の住所検索で住所から求めました。所要時間は目安で、「推定」は主要駅までの時間と駅からの距離から計算した値です。北海道・四国・九州・沖縄などは羽田空港からの飛行機を使う経路で見積もっています（出発前の待ち時間を含みます）。</li>
      <li>データ取得日：${esc(D.checked)}。入試は毎年変わります。<b>出願の前に、必ず大学の学生募集要項で確認してください。</b></li>
    </ul>`;
  $('#btn-about').addEventListener('click', () => { $('#about').hidden = false; });
  $('#about').addEventListener('click', (e) => { if (e.target.id === 'about' || e.target.hasAttribute('data-close')) $('#about').hidden = true; });

  $('#stat').textContent = `収録：${D.univs.length}大学・${D.univs.reduce((a, u) => a + u.campuses.filter((c) => !c.outside).length, 0)}キャンパス｜データ取得 ${D.checked}`;
  update();
})();
