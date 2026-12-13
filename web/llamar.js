import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.1/firebase-app.js";
import { getAuth, onAuthStateChanged } from "https://www.gstatic.com/firebasejs/11.0.1/firebase-auth.js";
import {
  collection,
  doc,
  getFirestore,
  limit,
  onSnapshot,
  orderBy,
  query,
  updateDoc,
} from "https://www.gstatic.com/firebasejs/11.0.1/firebase-firestore.js";

import { firebaseConfig } from "./firebase-config.js";

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const db = getFirestore(app);

const authGate = document.getElementById("auth-gate");
const callApp = document.getElementById("call-app");
const callList = document.getElementById("call-list");
const callEmpty = document.getElementById("call-empty");
const callSearch = document.getElementById("call-search");
const callResultFilter = document.getElementById("call-result-filter");
const potencialTabs = document.getElementById("potencial-tabs");
const btnExportCsv = document.getElementById("btn-export-csv");

const scriptModal = document.getElementById("script-modal");
const scriptClose = document.getElementById("script-close");
const scriptBadge = document.getElementById("script-badge");
const scriptTitle = document.getElementById("script-title");
const scriptSub = document.getElementById("script-sub");
const scriptText = document.getElementById("script-text");
const scriptNotes = document.getElementById("script-notes");
const btnSaveNotes = document.getElementById("btn-save-notes");
const notesFeedback = document.getElementById("notes-feedback");

let callLeads = [];
let activeFilter = "todos";
let selectedItem = null;

const RESULTADOS_LLAMADA = [
  "Pendiente",
  "No contestó",
  "Volver a llamar",
  "Pidió cotización",
  "Agendó muestras",
  "No interesado",
  "Ganado",
];

onAuthStateChanged(auth, (user) => {
  if (user) {
    authGate.classList.add("hidden");
    callApp.classList.remove("hidden");
    cargarEmpresasParaLlamar();
  } else {
    callApp.classList.add("hidden");
    authGate.classList.remove("hidden");
  }
});

function cargarEmpresasParaLlamar() {
  const q = query(collection(db, "leads"), orderBy("creado_en_iso", "desc"), limit(300));
  onSnapshot(q, (snap) => {
    const todos = snap.docs.map((d) => ({ id: d.id, ...d.data() }));
    // Mostrar empresas que tengan teléfono real
    callLeads = todos
      .filter((l) => Boolean((l.telefono || "").trim()))
      .sort((a, b) => (b.potencial_score || 50) - (a.potencial_score || 50));
    renderizar();
  });
}

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function obtenerFiltrados() {
  const q = callSearch.value.trim().toLowerCase();
  const resFiltro = callResultFilter.value;

  return callLeads.filter((l) => {
    const res = l.resultado_llamada || "Pendiente";
    if (resFiltro !== "todos" && res !== resFiltro) return false;

    if (activeFilter === "ALTO" && (l.potencial_nivel || "MEDIO") !== "ALTO") return false;
    if (activeFilter === "MEDIO" && (l.potencial_nivel || "MEDIO") !== "MEDIO") return false;
    if (activeFilter === "salud" && l.nicho_dotacion !== "salud") return false;
    if (activeFilter === "restaurantes_hoteles" && l.nicho_dotacion !== "restaurantes_hoteles") return false;

    if (q) {
      const blob = `${l.nombre || ""} ${l.contacto_nombre || ""} ${l.ciudad || ""} ${l.telefono || ""} ${l.sector || ""} ${l.correo || ""}`.toLowerCase();
      if (!blob.includes(q)) return false;
    }
    return true;
  });
}

function formatearTelHref(tel) {
  const digits = String(tel || "").replace(/[^0-9]/g, "");
  if (!digits) return "#";
  if (digits.startsWith("57")) return `tel:+${digits}`;
  if (digits.length === 10 && digits.startsWith("3")) return `tel:+57${digits}`;
  if (digits.length === 7) return `tel:+57604${digits}`;
  return `tel:+57${digits}`;
}

function formatearWaHref(lead) {
  const digits = String(lead.celular || lead.telefono || "").replace(/[^0-9]/g, "");
  const text = encodeURIComponent(lead.mensaje_whatsapp || "");
  if (digits.length === 10 && digits.startsWith("3")) {
    return `https://wa.me/57${digits}?text=${text}`;
  }
  return `https://wa.me/?text=${text}`;
}

function renderizar() {
  document.getElementById("kpi-call-total").textContent = callLeads.length;
  document.getElementById("kpi-call-alto").textContent = callLeads.filter((l) => (l.potencial_nivel || "") === "ALTO").length;
  document.getElementById("kpi-call-pendientes").textContent = callLeads.filter((l) => (l.resultado_llamada || "Pendiente") === "Pendiente").length;
  document.getElementById("kpi-call-interesados").textContent = callLeads.filter((l) =>
    ["Pidió cotización", "Agendó muestras", "Ganado"].includes(l.resultado_llamada)
  ).length;

  const lista = obtenerFiltrados();
  callList.innerHTML = "";

  if (lista.length === 0) {
    callEmpty.classList.remove("hidden");
    return;
  }
  callEmpty.classList.add("hidden");

  for (const lead of lista) {
    const nivel = lead.potencial_nivel || "MEDIO";
    const score = lead.potencial_score || 60;
    const resultadoActual = lead.resultado_llamada || "Pendiente";

    const row = document.createElement("div");
    row.className = "call-row";

    const optionsHtml = RESULTADOS_LLAMADA.map(
      (opt) => `<option value="${opt}" ${opt === resultadoActual ? "selected" : ""}>${opt}</option>`
    ).join("");

    row.innerHTML = `
      <div class="call-main">
        <div>
          <span class="badge ${nivel === "ALTO" ? "badge-alto" : "badge-medio"}">
            ${nivel === "ALTO" ? "🔥" : "⭐"} Potencial ${nivel} (${score} pts)
          </span>
          <span class="badge badge-para_llamar">${escapeHtml(lead.capacidad_info || lead.sector || "")}</span>
        </div>
        <h3>${escapeHtml(lead.nombre || "")}</h3>
        <div class="call-meta">
          <span>📍 ${escapeHtml(lead.ciudad || "Antioquia")}</span>
          ${lead.contacto_nombre ? `<span>👤 Gerente: <strong>${escapeHtml(lead.contacto_nombre)}</strong></span>` : ""}
          <span>🏷️ ${escapeHtml(lead.sector || "")}</span>
        </div>
      </div>

      <div class="call-contact">
        <span class="call-phone">📞 ${escapeHtml(lead.telefono)}</span>
        ${lead.correo ? `<span class="muted">✉️ ${escapeHtml(lead.correo)}</span>` : ""}
        ${lead.notas ? `<span class="muted">📝 ${escapeHtml(lead.notas.slice(0, 80))}</span>` : ""}
      </div>

      <div class="call-actions">
        <a class="btn-link btn-success" href="${formatearTelHref(lead.telefono)}">📞 Llamar</a>
        <a class="btn-link btn-secondary" href="${formatearWaHref(lead)}" target="_blank" rel="noopener">💬 WA</a>
        <button class="btn-secondary btn-script">📋 Guión</button>
        <select class="call-status-select" aria-label="Resultado llamada">${optionsHtml}</select>
      </div>
    `;

    // Guardar resultado de llamada en 1 clic
    const selectEl = row.querySelector(".call-status-select");
    selectEl.addEventListener("change", async (e) => {
      const nuevoRes = e.target.value;
      const estadoCrm =
        nuevoRes === "Pidió cotización"
          ? "Cotizado"
          : nuevoRes === "Agendó muestras"
            ? "Muestra enviada"
            : nuevoRes === "Ganado"
              ? "Ganado"
              : nuevoRes === "No interesado"
                ? "Descartado"
                : nuevoRes === "Pendiente"
                  ? "Nuevo"
                  : "Contactado";

      await updateDoc(doc(db, "leads", lead.id), {
        resultado_llamada: nuevoRes,
        estado: estadoCrm,
      });
    });

    // Abrir modal con guión y notas
    row.querySelector(".btn-script").addEventListener("click", () => abrirGuion(lead));

    callList.appendChild(row);
  }
}

function abrirGuion(lead) {
  selectedItem = lead;
  notesFeedback.textContent = "";
  const nivel = lead.potencial_nivel || "MEDIO";
  scriptBadge.className = `badge ${nivel === "ALTO" ? "badge-alto" : "badge-medio"}`;
  scriptBadge.textContent = `Potencial ${nivel} (${lead.potencial_score || 60} pts)`;
  scriptTitle.textContent = lead.nombre || "";
  scriptSub.textContent = `📞 ${lead.telefono} · ${lead.ciudad || "Antioquia"}${lead.contacto_nombre ? " · Gerente: " + lead.contacto_nombre : ""}`;
  scriptText.textContent =
    lead.guion_llamada ||
    `Hola, buen día. ¿Me comunico con ${lead.nombre}? Llamo de Distripako en Medellín, confeccionamos dotaciones y uniformes para su sector. ¿Con quién podríamos compartir nuestro catálogo y llevar muestras físicas sin compromiso?`;
  scriptNotes.value = lead.notas || "";
  scriptModal.classList.remove("hidden");
}

btnSaveNotes.addEventListener("click", async () => {
  if (!selectedItem) return;
  await updateDoc(doc(db, "leads", selectedItem.id), {
    notas: scriptNotes.value.trim(),
  });
  notesFeedback.textContent = "✓ Nota guardada";
});

scriptClose.addEventListener("click", () => scriptModal.classList.add("hidden"));
scriptModal.addEventListener("click", (e) => {
  if (e.target === scriptModal) scriptModal.classList.add("hidden");
});

potencialTabs.addEventListener("click", (e) => {
  const btn = e.target.closest(".tab");
  if (!btn) return;
  document.querySelectorAll("#potencial-tabs .tab").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  activeFilter = btn.dataset.pot;
  renderizar();
});

callSearch.addEventListener("input", renderizar);
callResultFilter.addEventListener("change", renderizar);

// Exportar la lista actual a CSV (compatible con Excel)
btnExportCsv.addEventListener("click", () => {
  const lista = obtenerFiltrados();
  const headers = ["Potencial", "Puntaje", "Empresa", "Tamano/Capacidad", "Gerente", "Telefono", "Correo", "Ciudad", "Sector", "Resultado", "Notas"];
  const filas = lista.map((l) => [
    l.potencial_nivel || "MEDIO",
    l.potencial_score || 60,
    l.nombre || "",
    l.capacidad_info || "",
    l.contacto_nombre || "",
    l.telefono || "",
    l.correo || "",
    l.ciudad || "",
    l.sector || "",
    l.resultado_llamada || "Pendiente",
    l.notas || "",
  ]);

  const csv = [headers, ...filas]
    .map((r) => r.map((v) => `"${String(v).replaceAll('"', '""')}"`).join(","))
    .join("\n");

  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `lista_llamadas_distripako_${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  URL.revokeObjectURL(url);
});
