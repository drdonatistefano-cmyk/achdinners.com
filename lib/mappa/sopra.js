/* 30/11/2026 (Stefano: «Su Places e Dinners metti la mappa come in Events, prova a farmi un prototipo con quel tipo di
   mappa e con quel tipo di videata, fermo restando filtri»). PROTOTIPO.
   La pagina della mappa resta la stessa (filtri, elenco, schede, aggregatore, «La mia guida»): cambia solo il disegno.
   Al posto dell'Italia disegnata a mano c'è la carta vera di OpenStreetMap con Leaflet e i gruppi che si aprono
   ingrandendo, come nella scheda Mappa di Events. Lo stato della pagina (window.__mappa.S) e la carta si tengono allineati:
   chi sposta la carta aggiorna l'elenco «in vista»; chi usa i tasti della pagina (zone, regioni, posizione) muove la carta.
   Impostazioni dalla pagina: window.SOPRA = {titolo, unita:['locale','locali'], colori:[…per gruppo], seg:[{l, on(S), fai(S,clic,cambia)}]}. */
(function () {
  'use strict';
  const K42 = Math.cos(42 * Math.PI / 180) * 100;
  const geo = (x, y) => [47.2 - y / 100, x / K42 + 6.5];            // dal piano della pagina a lat/lon
  const piano = (la, lo) => [(lo - 6.5) * K42, (47.2 - la) * 100];   // e ritorno
  const CFG = window.SOPRA || {};
  const U = CFG.unita || ['luogo', 'luoghi'];
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let M, carta, gruppo, qui, ultimo = null, mio = 0, precisi = false;

  function pronto() {
    M = window.__mappa;
    if (!M || !M.P || !window.L || !L.markerClusterGroup) return setTimeout(pronto, 80);
    const box = document.getElementById('map');
    const div = document.createElement('div');
    div.id = 'lmap';
    box.insertBefore(div, box.firstChild);
    // i gesti sulla carta non devono arrivare anche alla vecchia mappa che sta sotto
    for (const ev of ['pointerdown', 'click', 'dblclick', 'wheel']) div.addEventListener(ev, e => e.stopPropagation(), { passive: ev === 'wheel' ? false : true });
    carta = L.map(div, { zoomControl: false, zoomSnap: .5, wheelPxPerZoomLevel: 90, tap: true, minZoom: 5, maxZoom: 19,
      scrollWheelZoom: matchMedia('(hover:hover) and (pointer:fine)').matches, worldCopyJump: false })
      .fitBounds([[36.6, 6.6], [47.1, 18.5]], matchMedia('(max-width:759px)').matches ? { paddingTopLeft: [8, CFG.altoTel || 190], paddingBottomRight: [8, 90] } : { paddingTopLeft: [20, 140], paddingBottomRight: [20, 30] });
    // 30/11 sera (Stefano: «va a scatti»): le tessere si chiedono a ingrandimento finito, non a ogni passo
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, updateWhenZooming: false,
      attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>' }).addTo(carta);
    carta.on('moveend', allinea);
    window.LVAI = vai;
    window.LZOOM = f => (f > 1 ? carta.zoomIn() : carta.zoomOut());
    window.LSEGNA = segna;
    seg();
    addEventListener('resize', () => setTimeout(impagina, 120));
    if (M.pd) M.pd().then(() => { precisi = true; ultimo = null; segna(); }).catch(() => {});
    allinea();
    document.documentElement.classList.add('sopra');
    impagina(); setTimeout(impagina, 300);
    // sul telefono la carta usa tutto lo schermo, come in Events: l'elenco si apre col suo tasto
    if (matchMedia('(max-width:759px)').matches) { const lb = document.getElementById('lbtn'); if (lb && lb.getAttribute('aria-pressed') === 'true') lb.click(); }
    setTimeout(() => carta.invalidateSize(), 200);
    addEventListener('resize', () => setTimeout(() => carta.invalidateSize(), 150));
    // la carta è pronta: si mostrano i comandi (mappa_veloce.py li tiene nascosti per non far vedere la vecchia videata)
    document.documentElement.classList.remove('sopra-attesa');
  }

  // telefono (Stefano 30/11 11:57: «organizzare meglio… le etichette più in alto, i filtri in basso a scomparsa»):
  // in alto la riga coi tasti veloci, sotto il titolo con l'aggregatore; in basso una barra sola con Guida, Filtri,
  // Azzera ed Elenco (il pannello dei filtri sale dal basso); i tasti della carta a destra, sotto il titolo
  const tel = () => matchMedia('(max-width:759px)').matches;
  function impagina() {
    const top = document.getElementById('top'), cr = document.getElementById('crumb'), z = document.getElementById('zoom'),
      s = document.getElementById('sopra'), box = document.getElementById('map');
    if (!top || !s) return;
    let bar = document.getElementById('sbar');
    if (tel()) {
      if (!bar) {
        bar = document.createElement('div'); bar.id = 'sbar'; box.appendChild(bar);
        for (const e of [...top.children]) if (e !== cr) bar.appendChild(e);
        const lb = document.getElementById('lbtn'); if (lb) bar.appendChild(lb);
      }
      const b = s.getBoundingClientRect(), r = box.getBoundingClientRect();
      top.style.top = '0px';
      const scarto = cr ? cr.getBoundingClientRect().top - top.getBoundingClientRect().top : 0;   // spazio sopra il titolo
      top.style.top = (b.bottom - r.top + 8 - scarto) + 'px';
      if (z) { z.style.setProperty('top', ((cr || top).getBoundingClientRect().bottom - r.top + 10) + 'px', 'important'); z.style.setProperty('bottom', 'auto', 'important'); }
    } else {
      if (bar) {
        for (const e of [...bar.children]) if (e.id === 'lbtn') box.insertBefore(e, z); else top.insertBefore(e, cr);
        bar.remove(); top.style.top = ''; if (z) z.style.removeProperty('bottom');
      }
      // computer (30/11 sera): i tasti + e − stavano sotto la riga «Ach's Places · luoghi»; ora vanno sotto di lei
      if (z) z.style.setProperty('top', (s.getBoundingClientRect().bottom - box.getBoundingClientRect().top + 10) + 'px', 'important');
    }
  }

  // dalla carta allo stato della pagina: centro e ingrandimento, poi elenco «in vista» e livelli
  function allinea() {
    const d = M.dim(), c = carta.getCenter(), b = carta.getBounds(), q = piano(c.lat, c.lng);
    const larg = (b.getEast() - b.getWest()) * K42;
    if (!d.W || !larg) return;
    M.S.cx = q[0]; M.S.cy = q[1]; M.S.k = Math.max(1, Math.min(48, d.W / larg / d.base));
    M.completo();
    if (M.S.pin) mettiQui(geo(M.S.pin[0], M.S.pin[1]));
  }

  // dallo stato della pagina alla carta (zone, regioni, «Tutta l'Italia», posizione, aggregatore)
  function vai(cx, cy, k) {
    const d = M.dim(), z = d.base * Math.max(1, Math.min(48, k)), c = geo(cx, cy);
    const mezzaL = d.W / z / 2 / K42, mezzaA = d.H / z / 2 / 100;
    mio = Date.now();
    carta.flyToBounds([[c[0] - mezzaA, c[1] - mezzaL], [c[0] + mezzaA, c[1] + mezzaL]], { duration: .6 });
  }

  function mettiQui(ll) {
    if (qui) carta.removeLayer(qui);
    qui = L.circleMarker(ll, { radius: 7, color: '#fff', weight: 2, fillColor: '#2a7de1', fillOpacity: 1, interactive: false }).addTo(carta);
  }

  // i punti: un segno per posto (un locale col suo punto preciso, oppure il comune), con il numero dentro
  function segna() {
    const m = M.conti();
    if (m === ultimo || !carta) return;
    ultimo = m;
    const per = new Map();
    for (const p of M.P) {
      if (!M.passa(p)) continue;
      const c = M.C[p.ci];
      const pr = precisi && p.la != null && isFinite(p.la) && p.la > 30;
      const k = pr ? p.la.toFixed(5) + ',' + p.lo.toFixed(5) : 'c' + p.ci;
      let v = per.get(k);
      if (!v) { v = { ll: pr ? [p.la, p.lo] : geo(c.x, c.y), com: !pr, ci: p.ci, ps: [] }; per.set(k, v); }
      v.ps.push(p.i);
    }
    if (gruppo) { gruppo.clearLayers(); } else { gruppo = L.markerClusterGroup({ chunkedLoading: true, animate: false,   // 30/11 sera: senza animazione dei gruppi, meno scatti
      maxClusterRadius: 48, showCoverageOnHover: false, spiderfyOnMaxZoom: true,
      disableClusteringAtZoom: 17,
      iconCreateFunction: cl => { let n = 0; for (const x of cl.getAllChildMarkers()) n += x.options.n;
        return L.divIcon({ className: 'mgru', html: '<span>' + n.toLocaleString('it-IT') + '</span>', iconSize: null }); } });
      carta.addLayer(gruppo); }
    const segni = [];
    for (const v of per.values()) {
      const g = M.P[v.ps[0]].g, col = (CFG.colori || [])[g] || 'var(--ac,#8a6d1f)';
      // 17/12/2026 (Stefano 22:50): il punto del Borgo più bello d'Italia ha un segno suo (oro, con la casetta)
      v.bo = v.ps.some(i => (M.P[i].fl || '').includes('b'));
      const mk = L.marker(v.ll, { n: v.ps.length, keyboard: false,
        icon: L.divIcon({ className: 'mpin' + (v.com ? ' comune' : '') + (v.bo ? ' borgo' : ''), iconSize: null,
          html: `<span style="--pc:${col}">${v.ps.length > 1 ? v.ps.length : ''}</span>` }) });
      mk.bindPopup(() => scheda(v), { maxWidth: 290, autoPanPaddingTopLeft: [20, 130], autoPanPaddingBottomRight: [20, 90] });
      segni.push(mk);
    }
    gruppo.addLayers(segni);
    const t = document.getElementById('sopran');
    if (t) t.textContent = `${m.tot.toLocaleString('it-IT')} ${m.tot === 1 ? U[0] : U[1]}`;
    // «La mia guida» vuota: si dice perché, invece di lasciare uno zero muto (i preferiti stanno nel telefono, per indirizzo)
    const av = document.getElementById('sopraav');
    if (av) { av.hidden = !(M.S.mia && !m.tot);
      // il telefono tiene i cuori per indirizzo: nell'anteprima (servizi.achplaces.com) non si vedono quelli di achdinners.com
      const vera = /(^|\.)ach(dinners|places)\.com$/.test(location.hostname);
      let nome = ''; try { nome = (JSON.parse(localStorage.getItem('dinners-mia') || 'null') || {}).nome || ''; } catch (_) {}
      // 30/11/2026 (Stefano 18:03): diceva «non ha ancora locali col cuore» anche a chi i cuori li ha, ma in un'altra app
      // o in un altro browser (il telefono tiene la memoria per ognuno): si dice dove sono e come portarli qui
      av.innerHTML = vera ? (nome ? `Su questo telefono la guida di <b>${esc(nome)}</b> non ha cuori. ` : 'Su questo telefono non ci sono cuori. ') +
          'I cuori restano dove li hai messi: Safari, Chrome e l\'icona sulla schermata Home hanno ognuno i loro. ' +
          'Li hai altrove? Lì apri «La mia guida», copia il link e aprilo qui. Oppure <a href="./">nella guida</a> apri un locale e tocca «♡ Preferito».'
        : 'Questa è un\'anteprima, su un indirizzo diverso dal sito: il telefono non le mostra i cuori messi su achdinners.com. ' +
          'Per provarla metti qualche cuore nella <a href="./">guida dell\'anteprima</a> e torna qui. Sul sito vero «La mia guida» vede i tuoi cuori.'; }
    segAccesi();
  }

  function scheda(v) {
    const c = M.C[v.ci], el = document.createElement('div');
    el.className = 'mpop';
    const ps = v.ps.slice().sort((a, b) => (M.P[b].sx || 0) - (M.P[a].sx || 0));
    const nomi = ps.slice(0, 5).map(i => `<button type="button" data-pi="${i}">${esc(M.P[i].n || U[0])}</button>`).join('');
    el.innerHTML = `<div class="mpt">${v.com ? esc(c.n) + ' <i>· centro del comune</i>' : esc(c.n)}${v.bo ? ' <i>· 🏘️ Borgo più bello d\'Italia</i>' : ''}</div>${nomi}` +
      (ps.length > 5 ? `<button type="button" class="mpa" data-tutti>Tutti i ${ps.length} ${U[1]} qui →</button>` : '');
    el.addEventListener('click', e => {
      const b = e.target.closest('[data-pi]');
      if (b) { carta.closePopup(); M.apri(+b.dataset.pi); return; }
      if (e.target.closest('[data-tutti]')) { carta.closePopup(); carta.flyTo(v.ll, Math.max(carta.getZoom(), 14), { duration: .6 });
        if (window.MAPSHEET) MAPSHEET('mid'); }
    });
    return el;
  }

  // la riga in alto come in Events: titolo, numero e i tasti veloci
  function seg() {
    const top = document.getElementById('top');
    if (!top || !CFG.seg) return;
    top.insertAdjacentHTML('afterend', `<div id="sopra" class="gl"><div class="st"><b>${esc(CFG.titolo || '')}</b> · <span id="sopran"></span></div>` +
      `<div class="ss" role="group" aria-label="Mostra">${CFG.seg.map((s, i) => `<button type="button" data-s="${i}">${esc(s.l)}</button>`).join('')}</div>` +
      `<div id="sopraav" class="sv" hidden></div></div>`);
    document.getElementById('sopra').addEventListener('click', e => {
      const b = e.target.closest('[data-s]');
      if (!b) return;
      CFG.seg[+b.dataset.s].fai(M.S, clic, M.cambia);
      segAccesi();
    });
  }
  // i tasti veloci usano i comandi del pannello «Filtri»: lo stesso filtro, due modi per sceglierlo
  function clic(sel) { const x = document.querySelector('#filt ' + sel); if (x) x.click(); }
  function segAccesi() {
    const box = document.getElementById('sopra');
    if (!box) return;
    box.querySelectorAll('[data-s]').forEach(b => {
      b.classList.toggle('on', !!CFG.seg[+b.dataset.s].on(M.S));
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', pronto); else pronto();
})();
