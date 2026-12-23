"use strict";
{
  const FACILITIES = window.FACILITIES;
  const HOME = window.HOME; // 車時間の起点。公開版にはない
  const LEVEL = { official: "公式確認", review: "口コミ", timewindow: "時間帯条件" };
  const LEVEL_ORDER = ["official", "timewindow", "review"];
  const SAUNA = { yes: "サウナあり", no: "サウナなし", paused: "サウナ休止中", unknown: "サウナ未確認" };
  const INITIAL = { prefecture: "東京都", level: "all", sauna: false, sort: HOME ? "near" : "level" };

  const $ = id => document.getElementById(id);
  const PHOTOS = FACILITIES.some(f => f.photos); // 写真なしの公開版(tools/build_public.py)では false
  const byId = new Map(FACILITIES.map(f => [f.id, f]));
  const wide = matchMedia("(min-width: 1000px)");
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  // 施設ページから戻ったときや再読み込みで、条件と現在地順を引き継ぐ
  const state = { ...INITIAL, here: null, ...history.state?.filters };
  let shown = [];

  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const thumb = (name, size) => `thumbs/${name}-${size}.webp`;
  const photo = name => `assets/${name}.jpg`;
  const mark = f => `<span class="mark ${f.category}"></span>`;

  // 施設名の「※男性専用」「★天然温泉」は名前と分けて見せる
  const splitName = name => name.match(/^(.*?)\s*([※★].*)?$/).slice(1);

  // 本文中のURLはホスト名のリンクにする
  const linkify = text => String(text ?? "").split(/(https?:\/\/[^\s／、]+)/).map((part, i) =>
    i % 2 ? `<a href="${esc(part)}" target="_blank" rel="noopener noreferrer">${esc(new URL(part).hostname)}</a>` : esc(part)).join("");

  function km(a, b) {
    const r = Math.PI / 180;
    const h = Math.sin((b.lat - a.lat) * r / 2) ** 2 +
      Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lng - a.lng) * r / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(h));
  }
  function driveText(min) {
    if (min == null) return "車では到達不可";
    const h = Math.floor(min / 60), m = min % 60;
    return "約" + (h ? `${h}時間` : "") + (m || !h ? `${m}分` : "");
  }

  /* ---- 一覧 ---- */
  function select() {
    const near = f => f.driveMin ?? Infinity;
    const compare = {
      near: (a, b) => near(a) - near(b),
      price: (a, b) => a.priceYen - b.priceYen || near(a) - near(b),
      level: (a, b) => LEVEL_ORDER.indexOf(a.category) - LEVEL_ORDER.indexOf(b.category) || a.address.localeCompare(b.address, "ja"),
      here: (a, b) => km(state.here, a) - km(state.here, b),
    }[state.sort];
    return FACILITIES.filter(f =>
      (state.prefecture === "all" || f.prefecture === state.prefecture) &&
      (state.level === "all" || f.category === state.level) &&
      (!state.sauna || f.sauna === "yes")).sort(compare);
  }

  function photoNote(f) {
    const n = f.photos.length;
    if (!n) return "写真未確認（この施設と確認できた写真がありません）";
    if (f.photoNote === "no-tub") return `浴槽の写真は未確認です（内観・外観の写真${n}枚。他施設の写真では埋めていません）`;
    if (f.photoNote === "exterior") return "内観・浴槽の写真は未確認です（外観の写真のみ。他施設の写真では埋めていません）";
    if (n < 4) return `写真は出典で確認できた${n}枚のみ（他施設の写真では埋めていません）`;
    return "";
  }

  function closedHtml(f) {
    if (!f.closed) return `<dt>定休日</dt><dd class="long">${/休/.test(f.features) ? "下の特徴欄に記載" : "記載なし"}</dd>`;
    return `<dt>定休日</dt><dd${f.closed.length > 14 ? ' class="long"' : ""}>${esc(f.closed)}</dd>`;
  }

  function placeHtml(f) {
    const far = state.here && `直線${km(state.here, f).toFixed(1)}km`;
    if (!HOME) return far ? `<div><dt>現在地から</dt><dd>${far}</dd></div>` : "";
    return `<div><dt>${HOME.name}から車で</dt><dd>${driveText(f.driveMin)}${f.driveKm != null ? `<small>${f.driveKm}km</small>` : ""}${far ? `<small>現在地から${far}</small>` : ""}</dd></div>`;
  }

  function cardHtml(f) {
    const [name, tag] = splitName(f.name);
    const note = PHOTOS ? photoNote(f) : "";
    const link = f.website || f.reference;
    const site = link ? `<a href="${esc(link)}" target="_blank" rel="noopener noreferrer">${f.website ? "公式サイト" : "参考サイト"}</a>` : "";
    const maps = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(`${name} ${f.address}`);
    return `<article class="card${PHOTOS ? "" : " plain"}" id="card-${f.id}" data-id="${f.id}">
      ${PHOTOS ? `<div class="strip"><div class="photos" data-n="${f.photos.length}">${f.photos.map(([p, color], i) =>
        `<button type="button" data-photo="${i}" style="background:${color}" aria-label="${esc(name)}の写真${i + 1}を拡大"><img alt="" data-src="${thumb(p, f.photos.length > 1 && innerWidth < 600 ? "s" : "m")}" decoding="async"></button>`).join("")}</div>${f.photos.length > 2 ? `<button type="button" class="slide prev" data-slide="-1" aria-label="前の写真" hidden></button><button type="button" class="slide next" data-slide="1" aria-label="次の写真"></button>` : ""}</div>` : ""}
      ${note ? `<p class="photo-note">${note}</p>` : ""}
      <h3 tabindex="-1">${PHOTOS ? esc(name) : `<a href="spot/${f.id}/">${esc(name)}</a>`}${tag ? `<small>${esc(tag)}</small>` : ""}</h3>
      <p class="address">${esc(f.address)}</p>
      <p class="badges"><span class="level">${mark(f)}${LEVEL[f.category]}</span><span class="sauna ${f.sauna}">${SAUNA[f.sauna]}${f.saunaNote ? `（${esc(f.saunaNote)}）` : ""}</span></p>
      <dl class="facts">
        <div><dt>料金</dt><dd>${esc(f.priceText)}</dd></div>
        ${placeHtml(f)}
        <div>${closedHtml(f)}</div>
      </dl>
      ${f.features ? `<p class="text">${linkify(f.features)}</p>` : ""}
      <p class="basis"><b>根拠</b>${linkify(f.basis)}</p>
      ${f.recheck ? `<p class="basis"><b>要確認</b>料金・定休日は公式情報で確認できていません</p>` : ""}
      <p class="actions">${site}<a href="${maps}" target="_blank" rel="noopener noreferrer">Googleマップで開く</a><button type="button" data-locate>地図で位置を見る</button></p>
    </article>`;
  }

  function loadPhotos(strip, count) {
    for (const img of [...strip.querySelectorAll("img")].slice(0, count)) {
      if (!img.dataset.src) continue;
      img.src = img.dataset.src;
      img.removeAttribute("data-src");
    }
  }
  // 画面に近づいたら、見えている2枚だけを読み込む(残りは横に送り始めたとき)
  const loader = new IntersectionObserver(entries => {
    for (const { isIntersecting, target } of entries) {
      if (!isIntersecting) continue;
      loader.unobserve(target);
      loadPhotos(target, 2);
    }
  }, { rootMargin: "300px 0px" });

  function render() {
    shown = select();
    loader.disconnect();
    $("cards").innerHTML = shown.map(cardHtml).join("");
    document.querySelectorAll(".photos").forEach(el => loader.observe(el));
    $("empty").hidden = shown.length > 0;
    $("status").innerHTML = `<b>${shown.length}</b>件を表示中` +
      (state.level === "review" ? "（公式発表ではなく、口コミでOKとされている施設です）" : "");
    $("prefecture").value = state.prefecture;
    $("level").value = state.level;
    $("sort").value = state.sort;
    $("sauna").setAttribute("aria-pressed", state.sauna);
    if (map) drawPins();
  }

  function change(patch) {
    Object.assign(state, patch);
    history.replaceState({ filters: { ...state } }, "");
    render();
    // 一覧の途中で条件を変えたら先頭へ戻す
    const top = $("stage").getBoundingClientRect().top + scrollY - $("bar").offsetHeight;
    if (scrollY > top) scrollTo({ top });
  }

  function goToCard(id, focus) {
    document.querySelectorAll(".card.selected").forEach(el => el.classList.remove("selected"));
    const card = $("card-" + id);
    if (!card) return;
    card.classList.add("selected");
    card.scrollIntoView({ behavior: calm.matches ? "auto" : "smooth", block: "start" });
    if (focus) card.querySelector("h3").focus({ preventScroll: true });
  }

  /* ---- 現在地 ---- */
  function showError(message) {
    for (const id of ["error", "map-error"]) {
      $(id).textContent = message;
      $(id).hidden = !message;
    }
  }
  function locate(moveMap) {
    const fail = message => {
      $("here").textContent = "現在地へ移動";
      $("sort").value = state.sort;
      showError(message);
    };
    if (!navigator.geolocation) return fail("この環境では位置情報が使えません。" + (HOME ? `${HOME.name}基準で表示しています。` : "都道府県から選んでください。"));
    $("here").textContent = "現在地を取得中…";
    navigator.geolocation.getCurrentPosition(({ coords }) => {
      state.here = { lat: coords.latitude, lng: coords.longitude };
      $("here").textContent = "現在地へ移動";
      showError("");
      // 公開版は全国の人が使うので、県の絞り込みを外して近い順にする
      change(HOME ? { sort: "here" } : { sort: "here", prefecture: "all" });
      if ($("nearby")) $("nearby").hidden = true;
      if (moveMap && map) map.setView(state.here, 13);
    }, () => fail("現在地を取得できませんでした。位置情報の許可を確認してください。"), { timeout: 10000 });
  }

  /* ---- 地図（必要になってから読み込む） ---- */
  let map = null, mapReady = null, pinLayer = null, pins = new Map();

  function load(tag, attrs) {
    return new Promise((resolve, reject) => {
      const el = Object.assign(document.createElement(tag), attrs, { onload: resolve, onerror: reject });
      document.head.prepend(el); // 自前のCSSが後勝ちになるよう先頭へ
    });
  }
  function openMap() {
    return mapReady ??= Promise.all([
      load("link", { rel: "stylesheet", href: "vendor/leaflet/leaflet.css" }),
      load("script", { src: "vendor/leaflet/leaflet.js" }),
      load("script", { src: "js/prefectures.js" }),
    ]).then(startMap).catch(() => {
      mapReady = null;
      showError("地図を読み込めませんでした。各施設の「Googleマップで開く」から場所を確認できます。");
    });
  }
  function startMap() {
    map = L.map("map", { zoomControl: false, minZoom: 4, maxZoom: 18 });
    map.attributionControl.setPrefix(false);
    L.control.zoom({ position: "bottomright", zoomInTitle: "拡大", zoomOutTitle: "縮小" }).addTo(map);
    // タイルが届かなくても県の形は見えるよう、都道府県界を下に敷く
    map.createPane("land").style.zIndex = 150;
    const css = getComputedStyle(document.documentElement);
    const land = L.geoJSON(window.PREFECTURES, { pane: "land", interactive: false, attribution: "地球地図日本（国土地理院）を加工" }).addTo(map);
    const paint = () => land.setStyle({ fillColor: css.getPropertyValue("--land"), fillOpacity: 1, color: css.getPropertyValue("--line"), weight: 1 });
    paint();
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", paint);
    new MutationObserver(paint).observe(document.documentElement, { attributeFilter: ["data-theme"] });
    L.tileLayer("https://cyberjapandata.gsi.go.jp/xyz/pale/{z}/{x}/{y}.png", {
      minZoom: 4, maxZoom: 18,
      attribution: '<a href="https://maps.gsi.go.jp/development/ichiran.html" target="_blank" rel="noopener noreferrer">地理院タイル</a>',
    }).addTo(map);
    pinLayer = L.layerGroup().addTo(map);
    new ResizeObserver(() => map.invalidateSize()).observe($("map"));
    drawPins();
  }

  function drawPins() {
    pinLayer.clearLayers();
    map.closePopup();
    pins = new Map(shown.map(f => {
      const [name] = splitName(f.name);
      const pin = L.marker([f.lat, f.lng], {
        title: name, alt: `${name}（${LEVEL[f.category]}）`,
        icon: L.divIcon({ className: "pin", iconSize: [34, 34], popupAnchor: [0, -8], html: mark(f) }),
      }).bindPopup(`<strong>${esc(name)}</strong>${LEVEL[f.category]}・${SAUNA[f.sauna]}<br>${esc(f.priceText)}<br><button type="button" class="solid" data-card="${f.id}">施設の詳細を見る</button>`, { minWidth: 210, maxWidth: 260 });
      pin.on("popupopen", () => { highlight(f.id, true); if (wide.matches) goToCard(f.id); });
      pin.on("popupclose", () => highlight(f.id, false));
      return [f.id, pin.addTo(pinLayer)];
    }));
    const origin = state.here ?? HOME;
    if (origin) L.marker(origin, { interactive: false, keyboard: false, icon: L.divIcon({ className: "origin", iconSize: [64, 20], html: `<span>${state.here ? "現在地" : HOME.name}</span>` }) }).addTo(pinLayer);
    fit();
  }
  function fit() {
    if (!shown.length) return void map.setView(state.here ?? HOME ?? [36.2, 138.2], state.here || HOME ? 10 : 5);
    map.fitBounds(L.latLngBounds([...shown, state.here ?? HOME].filter(Boolean).map(p => [p.lat, p.lng])), { padding: [36, 36], maxZoom: 14, animate: false });
  }
  const highlight = (id, on) => pins.get(id)?.getElement()?.classList.toggle("on", on);

  const behind = () => [document.querySelector(".noren"), $("intro"), $("bar"), $("list"), document.querySelector(".areas"), document.querySelector(".foot")].filter(Boolean);
  function toggleSheet(open) {
    if (open === document.body.classList.contains("map-open")) return;
    document.body.classList.toggle("map-open", open);
    behind().forEach(el => { el.inert = open; });
    if (open || !wide.matches) (open ? $("map-close") : $("open-map")).focus({ preventScroll: true });
  }
  async function showOnMap(id) {
    if (!wide.matches) toggleSheet(true);
    await openMap();
    const pin = pins.get(id);
    if (!pin) return;
    map.invalidateSize();
    map.setView(pin.getLatLng(), 14, { animate: false });
    pin.openPopup();
  }

  /* ---- 写真の拡大 ---- */
  const viewer = $("viewer"), reel = $("reel");
  let index = 0, total = 0;
  function openViewer(f, start) {
    const [name] = splitName(f.name);
    $("viewer-title").textContent = name;
    total = f.photos.length;
    // 大きい写真は表示する1枚と隣だけ読み込む
    reel.innerHTML = f.photos.map(([p], i) => `<img alt="${esc(name)}の写真${i + 1}" data-src="${photo(p)}">`).join("");
    viewer.showModal();
    index = start;
    reel.scrollTo({ left: start * reel.clientWidth, behavior: "instant" });
    turned();
  }
  function turned() {
    [index, index + 1, index - 1].forEach(i => {
      const img = reel.children[i];
      if (img?.dataset.src) { img.src = img.dataset.src; delete img.dataset.src; }
    });
    $("viewer-count").textContent = `${index + 1} / ${total}`;
    $("prev").disabled = index === 0;
    $("next").disabled = index === total - 1;
  }
  function turn(step) {
    const to = Math.min(total - 1, Math.max(0, index + step));
    reel.scrollTo({ left: to * reel.clientWidth, behavior: calm.matches ? "auto" : "smooth" });
  }
  if (viewer) {
    reel.addEventListener("scroll", () => {
      const i = Math.round(reel.scrollLeft / reel.clientWidth);
      if (i !== index && i >= 0 && i < total) { index = i; turned(); }
    }, { passive: true });
    $("prev").addEventListener("click", () => turn(-1));
    $("next").addEventListener("click", () => turn(1));
    $("viewer-close").addEventListener("click", () => viewer.close());
    viewer.addEventListener("keydown", e => {
      const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (step) { e.preventDefault(); turn(step); }
    });
    viewer.addEventListener("close", () => reel.replaceChildren());
  }

  /* ---- 操作 ---- */
  const count = (key, value) => FACILITIES.filter(f => f[key] === value).length;
  const prefectures = [...new Set(FACILITIES.map(f => f.prefecture))].sort((a, b) => count("prefecture", b) - count("prefecture", a));
  $("prefecture").innerHTML = `<option value="all">全都道府県（${FACILITIES.length}）</option>` +
    prefectures.map(p => `<option value="${esc(p)}">${esc(p)}（${count("prefecture", p)}）</option>`).join("");
  $("level").innerHTML = '<option value="all">確認レベル：すべて</option>' +
    Object.entries(LEVEL).map(([k, v]) => `<option value="${k}">${v}（${count("category", k)}）</option>`).join("");
  document.querySelectorAll("[data-count]").forEach(el => {
    const [key, value] = el.dataset.count.split(":");
    el.textContent = value ? count(key, value) : FACILITIES.length;
  });

  $("prefecture").addEventListener("change", e => change({ prefecture: e.target.value }));
  $("level").addEventListener("change", e => change({ level: e.target.value }));
  $("sort").addEventListener("change", e => e.target.value === "here" ? locate(false) : change({ sort: e.target.value }));
  $("nearby")?.addEventListener("click", () => locate(true));
  $("sauna").addEventListener("click", () => change({ sauna: !state.sauna }));
  $("reset").addEventListener("click", () => change({ prefecture: "all", level: "all", sauna: false }));

  $("cards").addEventListener("click", e => {
    const button = e.target.closest("button");
    if (!button) return;
    const { id } = button.closest(".card").dataset;
    if (button.dataset.slide) {
      const strip = button.parentElement.firstElementChild;
      strip.scrollBy({ left: button.dataset.slide * strip.clientWidth, behavior: calm.matches ? "auto" : "smooth" });
    } else if (button.dataset.photo) openViewer(byId.get(id), +button.dataset.photo);
    else showOnMap(id);
  });
  for (const type of ["pointerover", "touchstart", "focusin", "scroll"]) {
    $("cards").addEventListener(type, e => {
      const strip = e.target.closest?.(".strip")?.firstElementChild;
      if (!strip) return;
      loadPhotos(strip);
      const [prev, next] = strip.parentElement.querySelectorAll(".slide");
      if (type !== "scroll" || !prev) return;
      prev.hidden = strip.scrollLeft < 8;
      next.hidden = strip.scrollLeft > strip.scrollWidth - strip.clientWidth - 8;
    }, { passive: true, capture: true });
  }
  if (matchMedia("(hover: hover)").matches) {
    for (const [type, on] of [["mouseover", true], ["mouseout", false]]) {
      $("cards").addEventListener(type, e => {
        const card = e.target.closest(".card");
        if (card && !card.contains(e.relatedTarget)) highlight(card.dataset.id, on);
      });
    }
  }

  $("open-map").addEventListener("click", async () => {
    toggleSheet(true);
    await openMap();
    if (map) { map.invalidateSize(); fit(); }
  });
  $("map-close").addEventListener("click", () => toggleSheet(false));
  $("here").addEventListener("click", () => locate(true));
  $("fit").addEventListener("click", () => { if (map) { map.closePopup(); fit(); } });
  $("map").addEventListener("click", e => {
    const { card } = e.target.dataset;
    if (!card) return;
    toggleSheet(false);
    goToCard(card, true);
  });
  addEventListener("keydown", e => { if (e.key === "Escape") toggleSheet(false); });
  wide.addEventListener("change", () => { toggleSheet(false); if (wide.matches) openMap(); });

  // 一覧が見えている間だけ「地図で見る」を出す
  new IntersectionObserver(([entry]) => $("open-map").classList.toggle("ready", entry.isIntersecting),
    { rootMargin: "0px 0px -25% 0px" }).observe($("stage"));

  // 施設ページから「#f001」で来たら、その施設の県に切り替えて表示する
  const linked = byId.get(location.hash.slice(1));
  if (linked && !history.state?.filters) state.prefecture = linked.prefecture;
  if (state.here && $("nearby")) $("nearby").hidden = true;
  render();
  if (linked) addEventListener("load", () => showOnMap(linked.id));
  // 広い画面では、写真の読み込みが落ち着いてから地図を用意する
  const idle = window.requestIdleCallback ?? (fn => setTimeout(fn, 300));
  addEventListener("load", () => { if (wide.matches) idle(() => openMap()); });
}
