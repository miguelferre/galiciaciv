// Map-art extension: tile improvements (autovías and main roads, railway, ports, airports), wonders and protected
// land, and the largest daily mobility flows ("trade routes"), each as a static layer drawn into the cached map
// (nothing animates; an idle map draws no frames), with a switch in the "Mapa" menu.
//
// Data: infrastructure.json, wonders.json and trade.json (loaded eagerly by main.js right after the first frame;
// app.loadData returns the same promise). A missing file (null) leaves its layers off and their switches harmless.
// galiciaciv has no military.json (no open data, D-002): there is no switch for it and its layers stay empty.
// Defaults: roads, rail, ports & airports and wonders on (see each layer's minRpx), trade routes and Camino de Santiago off.
import { createModel } from "./model.js";
import { makeLayers } from "./layers.js";
import { tips } from "./tips.js";
import { t } from "../../i18n.js";
import { esc } from "../../format.js";
import { quakeLegend } from "./seismic.js";
import { DO_COLORS } from "./model.js";

const TOGGLES = [
  { id: "roads", label: t("Carreteras"), icon: "t-road", def: true, title: t("Autopistas, autovías y vías rápidas (OpenStreetMap, como dibujo del mapa)"), layers: ["roads"] },
  { id: "rail", label: t("Ferrocarril"), icon: "t-rail", def: true, title: t("Líneas de tren, incluida la alta velocidad (OpenStreetMap, como dibujo del mapa)"), layers: ["rail"] },
  { id: "hubs", label: t("Puertos y aeropuertos"), icon: "d-harbor", def: true, title: t("Puertos de interés general y aeropuertos de Galicia (sin cifras de tráfico)"), layers: ["hubs"] },
  { id: "wonders", label: t("Maravillas"), icon: "w-landmark", def: true, title: t("Patrimonio Mundial, monumentos BIC, fiestas de interés turístico internacional y parque nacional"), layers: ["wonders", "protected", "plates"] },
  { id: "trade", label: t("Comercio y movilidad"), icon: "t-trade", def: false, title: t("Los mayores flujos diarios de viajes entre comarcas (MITMA)"), layers: ["trade"] },
  { id: "camino", label: t("Camino de Santiago"), icon: "m-shell", def: false, title: t("Trazado de los Caminos de Santiago en Galicia (IGN-CNIG, datos de la FEAACS), como ayuda a la marcha"), layers: ["camino"] },
  { id: "seismic", label: t("Sismos"), icon: "m-seismic", def: false, title: t("Terremotos de magnitud 2 o más desde 2000 (catálogo del IGN)"), layers: ["seismic"] },
  { id: "wineDo", label: t("Denominaciones de origen"), icon: "m-wine", def: false, title: t("Zonas de las denominaciones de origen de vino, por concellos (pliegos de condiciones)"), layers: ["wine_do", "wine_do_names"] },
  { id: "fp", label: t("Centros de FP"), icon: "l-degrees", def: false, title: t("Centros con oferta de Formación Profesional 2026-27 (Xunta de Galicia) y proyectos industriales estratégicos (PIE)"), layers: ["fp"] },
];

export function install(app) {
  const model = createModel(app.w);
  const on = Object.fromEntries(TOGGLES.map((t) => [t.id, t.def]));
  const layers = makeLayers(model, on, { tips, app });
  for (const l of layers) app.registerStaticLayer(l);

  const apply = (name, data) => {
    model.setData(name, data);
    if (name === "do") renderLegends();
    app.requestDraw();
  };
  const load = (name) => {
    if (app.data[name] !== undefined) apply(name, app.data[name]);
    else app.loadData(name).then((d) => apply(name, d), (err) => console.warn(`map layers: ${name} failed to load`, err));
  };
  // Legends of the layers that need one (a small panel above the lens dock, one block per switched-on layer).
  const legends = document.createElement("div");
  legends.className = "panel layer-legends";
  legends.hidden = true;
  legends.setAttribute("aria-label", t("Leyenda de las capas"));
  document.getElementById("lens-area")?.insertBefore(legends, document.getElementById("legend"));
  const legendHtml = {
    seismic: () => `<div class="ll-block"><div class="ll-title">${t("Sismos · magnitud")}</div><div class="ll-row">${quakeLegend().map((q) =>
      `<span class="ll-q"><i style="width:${Math.round(q.r * 2)}px;height:${Math.round(q.r * 2)}px;background:${q.fill}"></i>${q.min < 4 ? esc(String(q.min).replace(".", ",")) : "4+"}</span>`).join("")}</div>
      <div class="ll-note">${t("Lejos solo los de magnitud 2,8 o más; al acercar salen todos.")}</div></div>`,
    wineDo: () => {
      const rows = (model.wineDo.length ? model.wineDo.map((d) => ({ name: d.do.name, color: d.color })) : Object.entries(DO_COLORS).map(([id, color]) => ({ name: id, color })));
      return `<div class="ll-block"><div class="ll-title">${t("Denominaciones de origen")}</div><div class="ll-row">${rows.map((r) =>
        `<span class="ll-q"><i class="sq" style="background:${r.color}"></i>${esc(r.name)}</span>`).join("")}</div>
        <div class="ll-note"><i class="sq part"></i>${t("Color pleno: concello entero; color suave: solo parte del concello.")}</div></div>`;
    },
  };
  // On a phone the legend starts folded to one line, so it does not cover half of the map; a tap opens it.
  let legendOpen = null;
  const renderLegends = () => {
    const html = Object.keys(legendHtml).filter((k) => on[k]).map((k) => legendHtml[k]()).join("");
    if (legendOpen === null) legendOpen = !app.isMobile();
    legends.innerHTML = html ? `<details class="ll-fold"${legendOpen ? " open" : ""}><summary>${t("Leyenda de las capas")}</summary>${html}</details>` : "";
    legends.querySelector("details")?.addEventListener("toggle", (e) => { legendOpen = e.target.open; });
    legends.hidden = !html;
  };

  for (const t of TOGGLES) {
    app.ui.addMapToggle({
      id: t.id, label: t.label, icon: t.icon, title: t.title, default: t.def,
      get: () => on[t.id],
      set: (v) => {
        on[t.id] = !!v;
        if (t.id === "camino" && on.camino && !model.camino) load("camino");
        if (t.id === "fp" && on.fp && !model.fp) load("fp");
        if (t.id === "seismic" && on.seismic && !model.seismic.length) load("seismic");
        if (t.id === "wineDo" && on.wineDo && !model.wineDo.length) load("do");
        renderLegends();
        app.requestDraw();
      },
    });
  }

  for (const name of ["infrastructure", "wonders", "trade"]) load(name);
  // camino.json is fetched only when the Camino de Santiago switch is first turned on (or an advisor already loaded it).

  if (app.data.camino) apply("camino", app.data.camino);
  // fp.json: fetched when the switch is first turned on (or an advisor already loaded it). A shared link with layers=fp turns it on after this.
  if (app.data.fp) apply("fp", app.data.fp);
  // seismic.json and do.json: same, fetched when their switches first turn on (a link with layers=seismic,wineDo turns them on after this).
  if (app.data.seismic) apply("seismic", app.data.seismic);
  if (app.data.do) apply("do", app.data.do);
  renderLegends();
  app.on?.("data", ({ name, data }) => { if (name === "fp" && data && !model.fp) apply("fp", data); });

  // For debugging and the gallery: the model and switches.
  app.mapArt = { model, on, layers };
}
