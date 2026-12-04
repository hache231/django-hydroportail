/* Carte interactive HydroPortail.
 *
 * - Filtres en cascade province > territoire > secteur, recherche, types, statut.
 * - Marqueurs regroupés (Leaflet.markercluster), légende, fiche station accessible.
 * - Aucune donnée n'est injectée en HTML : tout passe par textContent (pas de XSS possible).
 */

const config = JSON.parse(document.getElementById("map-config").textContent);
const $ = (selector, root = document) => root.querySelector(selector);

const ui = {
  form: $("[data-filter-form]"),
  search: $("#recherche"),
  province: $("#province"),
  territory: $("#territoire"),
  sector: $("#secteur"),
  status: $("#statut"),
  typeList: $("[data-type-list]"),
  count: $("[data-result-count]"),
  legend: $("[data-legend]"),
  error: $("[data-map-error]"),
  locate: $("[data-locate]"),
  panel: $("#panneau"),
  panelToggle: $(".panel-toggle"),
  panelClose: $("[data-panel-close]"),
  card: $("[data-station-card]"),
  cardTitle: $("[data-station-title]"),
  cardBody: $("[data-station-body]"),
  cardClose: $("[data-station-close]"),
};

const state = {
  types: [],
  hiddenTypes: new Set(),
  stations: [],
  areas: { province: new Map(), territory: new Map(), sector: new Map() },
  activeMarker: null,
  request: null,
};

/* --- Outils ------------------------------------------------------------------------------- */

function el(tag, { className, text, attrs } = {}, children = []) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
  for (const child of children) node.append(child);
  return node;
}

async function getJSON(path, params = {}, signal) {
  const url = new URL(`${config.api}${path}`, window.location.origin);
  for (const [key, value] of Object.entries(params)) {
    if (value !== "" && value !== null && value !== undefined) url.searchParams.set(key, value);
  }
  const response = await fetch(url, {
    headers: { Accept: "application/json" },
    credentials: "same-origin",
    signal,
  });
  if (response.status === 401) {
    window.location.reload(); // session expirée : la page redirige vers la connexion
    throw new Error("Session expirée");
  }
  if (!response.ok) throw new Error(`Erreur ${response.status}`);
  return response.json();
}

function showError(message) {
  ui.error.textContent = message;
  ui.error.hidden = !message;
}

function debounce(fn, delay) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

function colorFor(typeName) {
  return config.typeStyles[typeName]?.color || config.defaultTypeColor;
}

function plural(count, singular, pluralForm) {
  return `${count.toLocaleString("fr-FR")} ${count > 1 ? pluralForm : singular}`;
}

function formatHours(opening, closing) {
  if (!opening || !closing) return "Non renseignés";
  const open = opening.slice(0, 5);
  const close = closing.slice(0, 5);
  return open === "00:00" && close === "23:59" ? "24 h/24" : `${open} – ${close}`;
}

/* --- Carte -------------------------------------------------------------------------------- */

const map = L.map("carte", { zoomSnap: 0.5, minZoom: 4, maxZoom: 14, worldCopyJump: false });

if (config.tiles.url) {
  L.tileLayer(config.tiles.url, { attribution: config.tiles.attribution, maxZoom: 19 }).addTo(map);
} else {
  map.attributionControl.setPrefix("Leaflet · données de démonstration fictives");
  ui.locate.hidden = true; // sans fond de carte réel, se localiser n'a pas de sens
}

const countryLayer = L.geoJSON(null, {
  style: { color: "#0B2A3C", weight: 1.5, fillColor: "#F7F4EC", fillOpacity: 1 },
  interactive: false,
}).addTo(map);

const detailLayer = L.geoJSON(null, {
  style: { color: "#0E6E8C", weight: 1, dashArray: "4 3", fill: false },
  interactive: false,
}).addTo(map);

const selectionLayer = L.geoJSON(null, {
  style: { color: "#0E6E8C", weight: 3, fillColor: "#0E6E8C", fillOpacity: 0.06 },
  interactive: false,
}).addTo(map);

// Noms des provinces sous les marqueurs (markerPane = 600) mais au-dessus des contours.
map.createPane("labels").style.zIndex = 450;
const labelLayer = L.layerGroup().addTo(map);

const clusters = L.markerClusterGroup({
  showCoverageOnHover: false,
  maxClusterRadius: 45,
  spiderfyOnMaxZoom: true,
  iconCreateFunction: (cluster) =>
    L.divIcon({
      className: "cluster-marker",
      html: `<span>${cluster.getChildCount()}</span>`,
      iconSize: [38, 38],
    }),
}).addTo(map);

function stationIcon(typeName, active = false) {
  // La couleur provient de la configuration serveur, jamais des données saisies.
  return L.divIcon({
    className: `station-marker${active ? " station-marker--active" : ""}`,
    html: `<span style="background:${colorFor(typeName)}"></span>`,
    iconSize: [18, 18],
  });
}

let countryBounds = null;

function fitTo(bbox) {
  if (!bbox) {
    if (countryBounds) map.fitBounds(countryBounds, { padding: [20, 20] });
    return;
  }
  const [minX, minY, maxX, maxY] = bbox;
  map.fitBounds(
    [
      [minY, minX],
      [maxY, maxX],
    ],
    { padding: [30, 30], maxZoom: 11 },
  );
}

/* --- Référentiel et filtres en cascade ---------------------------------------------------- */

function fillSelect(select, items, placeholder) {
  select.replaceChildren(el("option", { text: placeholder, attrs: { value: "" } }));
  for (const item of items) select.append(el("option", { text: item.name, attrs: { value: item.code } }));
  select.disabled = items.length === 0;
}

function rememberAreas(level, items) {
  for (const item of items) state.areas[level].set(item.code, item);
}

async function loadTerritories(province) {
  fillSelect(ui.territory, [], "Tous les territoires");
  fillSelect(ui.sector, [], "Tous les secteurs");
  if (!province) return;
  const territories = await getJSON("/territories", { province });
  rememberAreas("territory", territories);
  fillSelect(ui.territory, territories, "Tous les territoires");
}

async function loadSectors(territory) {
  fillSelect(ui.sector, [], "Tous les secteurs");
  if (!territory) return;
  const sectors = await getJSON("/sectors", { territory });
  rememberAreas("sector", sectors);
  fillSelect(ui.sector, sectors, "Tous les secteurs");
}

async function showSelection() {
  const sector = ui.sector.value;
  const territory = ui.territory.value;
  const province = ui.province.value;
  selectionLayer.clearLayers();
  detailLayer.clearLayers();

  const [level, code] = sector
    ? ["sector", sector]
    : territory
      ? ["territory", territory]
      : province
        ? ["province", province]
        : [null, null];

  if (!level) {
    fitTo(null);
    return;
  }
  fitTo(state.areas[level].get(code)?.bbox);

  const parent = level === "sector" ? territory : level === "territory" ? province : null;
  const selected = await getJSON(`/boundaries/${level}`, parent ? { parent } : {});
  selectionLayer.addData({
    type: "FeatureCollection",
    features: selected.features.filter((f) => f.id === code),
  });

  const childLevel = { province: "territory", territory: "sector" }[level];
  if (childLevel) detailLayer.addData(await getJSON(`/boundaries/${childLevel}`, { parent: code }));
}

/* --- Points de distribution --------------------------------------------------------------- */

function renderTypeFilters() {
  ui.typeList.replaceChildren();
  for (const type of state.types) {
    const input = el("input", {
      attrs: { type: "checkbox", value: String(type.id), checked: "" },
    });
    input.addEventListener("change", () => {
      if (input.checked) state.hiddenTypes.delete(type.id);
      else state.hiddenTypes.add(type.id);
      renderStations();
    });
    const label = el("label", { className: "type-option" }, [
      input,
      el("span", { className: "swatch", attrs: { style: `background:${colorFor(type.name)}` } }),
      el("span", { text: type.name }),
      el("span", { className: "count", attrs: { "data-type-count": String(type.id) } }),
    ]);
    ui.typeList.append(label);
  }
}

function renderLegend() {
  ui.legend.replaceChildren(
    ...state.types.map((type) =>
      el("div", { className: "map-legend__item" }, [
        el("span", { className: "swatch", attrs: { style: `background:${colorFor(type.name)}` } }),
        el("span", { text: type.name }),
      ]),
    ),
  );
}

function renderStations() {
  clusters.clearLayers();
  state.activeMarker = null;
  const counts = new Map(state.types.map((type) => [type.id, 0]));
  const markers = [];

  for (const feature of state.stations) {
    const props = feature.properties;
    counts.set(props.type_id, (counts.get(props.type_id) || 0) + 1);
    if (state.hiddenTypes.has(props.type_id)) continue;

    const [lng, lat] = feature.geometry.coordinates;
    const marker = L.marker([lat, lng], {
      icon: stationIcon(props.type),
      title: `${props.name} (${props.type})`,
      alt: props.name,
      keyboard: true,
    });
    marker.stationCode = props.code;
    marker.stationType = props.type;
    marker.on("click", () => openStation(marker));
    markers.push(marker);
  }

  clusters.addLayers(markers);
  for (const [id, count] of counts) {
    const target = ui.typeList.querySelector(`[data-type-count="${id}"]`);
    if (target) target.textContent = count.toLocaleString("fr-FR");
  }
  ui.count.textContent = markers.length
    ? `${plural(markers.length, "point affiché", "points affichés")}`
    : "Aucun point ne correspond à ces filtres.";
}

async function loadStations() {
  state.request?.abort();
  state.request = new AbortController();
  ui.count.textContent = "Chargement des points…";
  try {
    const data = await getJSON(
      "/stations",
      {
        province: ui.province.value,
        territory: ui.territory.value,
        sector: ui.sector.value,
        status: ui.status.value,
        q: ui.search.value.trim(),
      },
      state.request.signal,
    );
    state.stations = data.features;
    showError("");
    renderStations();
  } catch (error) {
    if (error.name === "AbortError") return;
    ui.count.textContent = "";
    showError("Impossible de charger les points. Vérifiez votre connexion puis réessayez.");
  }
}

/* --- Fiche station ------------------------------------------------------------------------ */

function detailRow(term, value) {
  return [el("dt", { text: term }), el("dd", { text: value })];
}

function tagList(title, items) {
  if (!items.length) return [];
  return [
    el("h3", { className: "station-card__subtitle", text: title }),
    el("ul", { className: "tag-list" }, items.map((item) => el("li", { text: item }))),
  ];
}

async function openStation(marker) {
  if (state.activeMarker) state.activeMarker.setIcon(stationIcon(state.activeMarker.stationType));
  state.activeMarker = marker;
  marker.setIcon(stationIcon(marker.stationType, true));

  ui.card.hidden = false;
  ui.cardTitle.textContent = "Chargement…";
  ui.cardBody.replaceChildren();
  openPanel();

  try {
    const station = await getJSON(`/stations/${encodeURIComponent(marker.stationCode)}`);
    const p = station.properties;
    ui.cardTitle.textContent = p.name;
    const capacity = p.storage_capacity_m3 ? `${p.storage_capacity_m3.toLocaleString("fr-FR")} m³` : "Non renseignée";
    ui.cardBody.replaceChildren(
      el("p", {}, [
        el("span", { className: `badge badge--${p.status}`, text: p.status_label }),
        document.createTextNode(" "),
        el("span", { className: "badge", text: p.type }),
      ]),
      el("dl", { className: "station-details" }, [
        ...detailRow("Exploitant", p.operator),
        ...detailRow("Adresse", p.address),
        ...detailRow("Localisation", `${p.sector.name}, ${p.territory.name}, ${p.province.name}`),
        ...detailRow("Horaires", formatHours(p.opening_time, p.closing_time)),
        ...detailRow("Capacité", capacity),
      ]),
      ...tagList("Produits", p.products),
      ...tagList("Services", p.services),
      ...tagList("Approvisionnement", p.suppliers),
    );
  } catch {
    ui.cardTitle.textContent = "Fiche indisponible";
    ui.cardBody.replaceChildren(el("p", { text: "Impossible de charger ce point. Réessayez." }));
  }
  ui.cardTitle.focus();
}

function closeStation() {
  if (ui.card.hidden) return;
  ui.card.hidden = true;
  const marker = state.activeMarker;
  if (marker) {
    marker.setIcon(stationIcon(marker.stationType));
    state.activeMarker = null;
    const icon = marker.getElement();
    if (icon) icon.focus();
  }
}

/* --- Panneau mobile ----------------------------------------------------------------------- */

function openPanel() {
  ui.panel.classList.add("is-open");
  ui.panelToggle.setAttribute("aria-expanded", "true");
}

function togglePanel() {
  const open = ui.panel.classList.toggle("is-open");
  ui.panelToggle.setAttribute("aria-expanded", String(open));
  if (open) ui.panelClose.focus();
}

function closePanel() {
  ui.panel.classList.remove("is-open");
  ui.panelToggle.setAttribute("aria-expanded", "false");
  ui.panelToggle.focus();
}

/* --- Événements --------------------------------------------------------------------------- */

ui.province.addEventListener("change", async () => {
  await loadTerritories(ui.province.value);
  await Promise.all([loadStations(), showSelection()]);
});

ui.territory.addEventListener("change", async () => {
  await loadSectors(ui.territory.value);
  await Promise.all([loadStations(), showSelection()]);
});

ui.sector.addEventListener("change", () => Promise.all([loadStations(), showSelection()]));
ui.status.addEventListener("change", loadStations);
ui.search.addEventListener("input", debounce(loadStations, 300));
ui.form.addEventListener("submit", (event) => event.preventDefault());

ui.form.addEventListener("reset", () => {
  // Laisse le navigateur réinitialiser les champs avant de recharger.
  setTimeout(async () => {
    state.hiddenTypes.clear();
    fillSelect(ui.territory, [], "Tous les territoires");
    fillSelect(ui.sector, [], "Tous les secteurs");
    closeStation();
    renderTypeFilters();
    await Promise.all([loadStations(), showSelection()]);
  });
});

ui.cardClose.addEventListener("click", closeStation);
ui.panelToggle.addEventListener("click", togglePanel);
ui.panelClose.addEventListener("click", closePanel);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeStation();
});

ui.locate.addEventListener("click", () => map.locate({ setView: true, maxZoom: 12 }));
map.on("locationerror", () => showError("Votre position n'a pas pu être déterminée."));

/* --- Démarrage ---------------------------------------------------------------------------- */

async function init() {
  try {
    const [provinces, types, outline] = await Promise.all([
      getJSON("/provinces"),
      getJSON("/station-types"),
      getJSON("/boundaries/province"),
    ]);

    rememberAreas("province", provinces);
    fillSelect(ui.province, provinces, "Toutes les provinces");
    state.types = types;
    renderTypeFilters();
    renderLegend();

    countryLayer.addData(outline);
    countryBounds = countryLayer.getBounds();
    fitTo(null);

    for (const province of provinces) {
      const [lng, lat] = province.centroid;
      L.tooltip({
        pane: "labels",
        permanent: true,
        direction: "center",
        className: "area-label",
        interactive: false,
      })
        .setLatLng([lat, lng])
        .setContent(province.name)
        .addTo(labelLayer);
    }
    map.on("zoomend", () => {
      if (map.getZoom() > 7.5) map.removeLayer(labelLayer);
      else if (!map.hasLayer(labelLayer)) map.addLayer(labelLayer);
    });

    await loadStations();
  } catch {
    showError("La carte n'a pas pu être chargée. Rechargez la page.");
  }
}

init();
