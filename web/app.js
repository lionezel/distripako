import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.1/firebase-app.js";
import {
  getAuth,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signOut,
} from "https://www.gstatic.com/firebasejs/11.0.1/firebase-auth.js";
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

import { firebaseConfig, isFirebaseConfigured } from "./firebase-config.js";

// Estado global de la app
let app = null;
let auth = null;
let db = null;
let demoMode = false;
let allLeads = [];
let activeType = "todos";
let selectedLead = null;

// Elementos del DOM
const loginScreen = document.getElementById("login-screen");
const appScreen = document.getElementById("app-screen");
const configWarning = document.getElementById("config-warning");
const loginForm = document.getElementById("login-form");
const loginError = document.getElementById("login-error");
const btnDemoMode = document.getElementById("btn-demo-mode");
const btnLogout = document.getElementById("btn-logout");
const userEmailBadge = document.getElementById("user-email-badge");
const botStatus = document.getElementById("bot-status");

const leadsGrid = document.getElementById("leads-grid");
const emptyState = document.getElementById("empty-state");
const searchInput = document.getElementById("search-input");
const statusFilter = document.getElementById("status-filter");
const sourceTabs = document.getElementById("source-tabs");

const modal = document.getElementById("lead-modal");
const modalClose = document.getElementById("modal-close");
const modalBadge = document.getElementById("modal-badge");
const modalTitle = document.getElementById("modal-title");
const modalSubtitle = document.getElementById("modal-subtitle");
const modalMeta = document.getElementById("modal-meta");
const modalActions = document.getElementById("modal-actions");
const modalStatus = document.getElementById("modal-status");
const modalNotes = document.getElementById("modal-notes");
const modalEmailBody = document.getElementById("modal-email-body");
const modalWaBody = document.getElementById("modal-wa-body");
const btnSaveCrm = document.getElementById("btn-save-crm");
const saveFeedback = document.getElementById("save-feedback");
const btnCopyEmail = document.getElementById("btn-copy-email");
const btnCopyWa = document.getElementById("btn-copy-wa");

const TIPO_LABELS = {
  secop: "SECOP II",
  para_llamar: "📞 Para Llamar",
  gran_empresa: "Gran Empresa",
  negocio_local: "Local Medellín",
  noticia_expansion: "Radar Noticias",
};

const DEMO_LEADS = [
  {
    id: "demo_1",
    tipo: "secop",
    fuente: "SECOP II (Licitación Pública)",
    nombre: "ESE HOSPITAL SAN VICENTE DE ANTIOQUIA",
    subtitulo: "Suministro de dotación de vestuario y calzado para personal asistencial",
    ciudad: "Medellín",
    sector: "Sector Público (Mínima cuantía)",
    presupuesto_cop: 48500000,
    estado: "Nuevo",
    notas: "",
    fecha_publicacion: "2026-12-12",
    url_externa: "https://community.secop.gov.co/",
    asunto_correo: "Participación licitación dotaciones",
    cuerpo_correo: "Proceso abierto en SECOP II por $48.500.000 COP.",
    mensaje_whatsapp: "Licitación SECOP II: ESE Hospital San Vicente ($48.5M COP)",
  },
  {
    id: "demo_2",
    tipo: "gran_empresa",
    fuente: "SuperSociedades (Grandes Empresas)",
    nombre: "CONSTRUCTORA E INGENIERÍA DEL VALLE S.A.S.",
    subtitulo: "Industrial / Construcción · Itagüí",
    ciudad: "Itagüí",
    nit: "900123456",
    sector: "Industrial / Construcción / Manufactura",
    ingresos_billones_cop: 0.18,
    estado: "Nuevo",
    notas: "",
    correo: "compras@ejemplo-constructora.co",
    telefono: "+57 300 123 4567",
    link_linkedin: "https://www.linkedin.com/search/results/people/?keywords=compras+medellin",
    link_google: "https://www.google.com/search?q=constructora+itagui",
    asunto_correo: "Propuesta de dotación y uniformes | Distripako",
    cuerpo_correo: "Hola equipo de Compras, somos Distripako en Medellín...",
    mensaje_whatsapp: "Hola, les saluda Distripako (Medellín). Trabajamos dotación industrial y EPP...",
  },
  {
    id: "demo_3",
    tipo: "noticia_expansion",
    fuente: "Radar Noticias (Apertura Restaurante / Hotel)",
    nombre: "Grupo gastronómico inaugura dos nuevos restaurantes en El Poblado y Laureles",
    subtitulo: "Restaurantes / Hotelería · Medellín",
    ciudad: "Medellín",
    sector: "Restaurantes / Hotelería / Gastronomía",
    estado: "Contactado",
    notas: "Contactar gerente de operaciones para ofrecer filipinas y delantales.",
    fecha_publicacion: "2026-12-11",
    url_externa: "https://news.google.com/",
    asunto_correo: "Dotación para su nueva apertura en Medellín | Distripako",
    cuerpo_correo: "Felicitaciones por su nueva apertura en Medellín...",
    mensaje_whatsapp: "Hola, vimos su nueva apertura en Medellín. En Distripako hacemos filipinas y delantales bordados...",
  },
];

// Inicializar Firebase si está configurado
if (isFirebaseConfigured()) {
  app = initializeApp(firebaseConfig);
  auth = getAuth(app);
  db = getFirestore(app);

  onAuthStateChanged(auth, (user) => {
    if (user) {
      demoMode = false;
      mostrarApp(user.email);
      suscribirDatosTiempoReal();
    } else if (!demoMode) {
      loginScreen.classList.remove("hidden");
      appScreen.classList.add("hidden");
    }
  });
} else {
  configWarning.classList.remove("hidden");
}

loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  loginError.classList.add("hidden");
  if (!auth) {
    loginError.textContent = "Primero pega tus llaves de Firebase en web/firebase-config.js o usa Modo Demo.";
    loginError.classList.remove("hidden");
    return;
  }
  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  try {
    await signInWithEmailAndPassword(auth, email, password);
  } catch (err) {
    loginError.textContent = "Credenciales incorrectas o usuario no creado en Firebase Auth.";
    loginError.classList.remove("hidden");
  }
});

btnDemoMode.addEventListener("click", () => {
  demoMode = true;
  allLeads = [...DEMO_LEADS];
  mostrarApp("Modo Demo (sin Firebase)");
  botStatus.textContent = "Datos de ejemplo · Conecta Firebase para datos reales 24/7";
  renderizar();
});

btnLogout.addEventListener("click", async () => {
  if (demoMode) {
    demoMode = false;
    appScreen.classList.add("hidden");
    loginScreen.classList.remove("hidden");
    return;
  }
  if (auth) await signOut(auth);
});

function mostrarApp(email) {
  userEmailBadge.textContent = email || "";
  loginScreen.classList.add("hidden");
  appScreen.classList.remove("hidden");
}

function suscribirDatosTiempoReal() {
  const qLeads = query(collection(db, "leads"), orderBy("creado_en_iso", "desc"), limit(250));
  onSnapshot(qLeads, (snap) => {
    allLeads = snap.docs.map((d) => ({ id: d.id, ...d.data() }));
    renderizar();
  });

  const qRuns = query(collection(db, "corridas_bot"), orderBy("fecha_iso", "desc"), limit(1));
  onSnapshot(qRuns, (snap) => {
    if (!snap.empty) {
      const r = snap.docs[0].data();
      const fecha = r.fecha_iso ? new Date(r.fecha_iso).toLocaleString("es-CO") : "";
      botStatus.textContent = `Última búsqueda 24/7: ${fecha} (+${r.nuevos_guardados || 0} nuevos)`;
    }
  });
}

function formatCOP(valor) {
  if (!valor) return "";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(valor);
}

function renderizar() {
  // KPIs
  document.getElementById("kpi-total").textContent = allLeads.length;
  document.getElementById("kpi-nuevos").textContent = allLeads.filter((l) => (l.estado || "Nuevo") === "Nuevo").length;
  document.getElementById("kpi-secop").textContent = allLeads.filter((l) => l.tipo === "secop").length;
  document.getElementById("kpi-negociacion").textContent = allLeads.filter((l) =>
    ["Cotizado", "En negociación", "Ganado"].includes(l.estado)
  ).length;

  const termino = searchInput.value.trim().toLowerCase();
  const estFiltro = statusFilter.value;

  const filtrados = allLeads.filter((l) => {
    if (activeType !== "todos" && l.tipo !== activeType) return false;
    if (estFiltro !== "todos" && (l.estado || "Nuevo") !== estFiltro) return false;
    if (termino) {
      const texto = `${l.nombre || ""} ${l.subtitulo || ""} ${l.ciudad || ""} ${l.nit || ""} ${l.sector || ""} ${l.correo || ""}`.toLowerCase();
      if (!texto.includes(termino)) return false;
    }
    return true;
  });

  leadsGrid.innerHTML = "";
  if (filtrados.length === 0) {
    emptyState.classList.remove("hidden");
    return;
  }
  emptyState.classList.add("hidden");

  for (const lead of filtrados) {
    const card = document.createElement("article");
    card.className = "lead-card";

    const estado = lead.estado || "Nuevo";
    const tipoLabel = TIPO_LABELS[lead.tipo] || lead.fuente || "Lead";
    const metaExtra =
      lead.presupuesto_cop > 0
        ? `💰 ${formatCOP(lead.presupuesto_cop)}`
        : lead.ingresos_billones_cop > 0
          ? `🏢 $${lead.ingresos_billones_cop.toFixed(2)}B COP`
          : lead.correo
            ? `✉️ ${lead.correo}`
            : lead.telefono
              ? `📞 ${lead.telefono}`
              : `📍 ${lead.ciudad || "Antioquia"}`;

    card.innerHTML = `
      <div class="lead-top">
        <span class="badge badge-${lead.tipo || "negocio_local"}">${tipoLabel}</span>
        <span class="status-pill status-${estado.replace(/\s+/g, "")}">${estado}</span>
      </div>
      <div class="lead-title">${escapeHtml(lead.nombre || "Sin nombre")}</div>
      <div class="lead-sub">${escapeHtml(lead.subtitulo || lead.sector || "")}</div>
      <div class="lead-footer">
        <span>${escapeHtml(metaExtra)}</span>
        <span>${escapeHtml(lead.ciudad || "")}</span>
      </div>
    `;
    card.addEventListener("click", () => abrirModal(lead));
    leadsGrid.appendChild(card);
  }
}

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function abrirModal(lead) {
  selectedLead = lead;
  saveFeedback.textContent = "";

  modalBadge.className = `badge badge-${lead.tipo || "negocio_local"}`;
  modalBadge.textContent = TIPO_LABELS[lead.tipo] || lead.fuente || "Lead";
  modalTitle.textContent = lead.nombre || "";
  modalSubtitle.textContent = lead.subtitulo || lead.sector || "";

  const metaItems = [
    ["Ciudad", lead.ciudad || "Antioquia"],
    ["Sector", lead.sector || "-"],
    ["NIT", lead.nit || "-"],
    ["Correo", lead.correo || "No registrado"],
    ["Teléfono", lead.telefono || "No registrado"],
    [
      "Monto / Tamaño",
      lead.presupuesto_cop > 0
        ? formatCOP(lead.presupuesto_cop)
        : lead.ingresos_billones_cop > 0
          ? `$${lead.ingresos_billones_cop.toFixed(2)} Billones`
          : lead.fecha_publicacion || "-",
    ],
  ];
  modalMeta.innerHTML = metaItems
    .map(([k, v]) => `<div><span class="muted">${k}</span><div><strong>${escapeHtml(v)}</strong></div></div>`)
    .join("");

  // Botones de acción en 1 clic
  const acciones = [];
  const telLimpio = (lead.telefono || "").replace(/[^0-9]/g, "");
  const waText = encodeURIComponent(lead.mensaje_whatsapp || "");
  const waUrl = telLimpio
    ? `https://wa.me/${telLimpio.startsWith("57") ? telLimpio : "57" + telLimpio}?text=${waText}`
    : `https://wa.me/?text=${waText}`;
  acciones.push(`<a class="btn-link btn-success" href="${waUrl}" target="_blank" rel="noopener">Abrir WhatsApp</a>`);

  if (lead.correo) {
    const mailto = `mailto:${lead.correo}?subject=${encodeURIComponent(lead.asunto_correo || "")}&body=${encodeURIComponent(lead.cuerpo_correo || "")}`;
    acciones.push(`<a class="btn-link btn-primary" href="${mailto}">Enviar Correo</a>`);
  }
  if (lead.url_externa) {
    const labelUrl = lead.tipo === "secop" ? "Ver en SECOP II" : lead.tipo === "noticia_expansion" ? "Leer Noticia" : "Sitio Web";
    acciones.push(`<a class="btn-link btn-secondary" href="${lead.url_externa}" target="_blank" rel="noopener">${labelUrl}</a>`);
  }
  if (lead.link_linkedin) {
    acciones.push(`<a class="btn-link btn-secondary" href="${lead.link_linkedin}" target="_blank" rel="noopener">Buscar Compras (LinkedIn)</a>`);
  }
  if (lead.link_google) {
    acciones.push(`<a class="btn-link btn-secondary" href="${lead.link_google}" target="_blank" rel="noopener">Buscar en Google</a>`);
  }
  modalActions.innerHTML = acciones.join("");

  modalStatus.value = lead.estado || "Nuevo";
  modalNotes.value = lead.notas || "";
  modalEmailBody.textContent = `Asunto: ${lead.asunto_correo || ""}\n\n${lead.cuerpo_correo || ""}`;
  modalWaBody.textContent = lead.mensaje_whatsapp || "";

  modal.classList.remove("hidden");
}

btnSaveCrm.addEventListener("click", async () => {
  if (!selectedLead) return;
  const nuevoEstado = modalStatus.value;
  const nuevasNotas = modalNotes.value.trim();

  if (demoMode) {
    selectedLead.estado = nuevoEstado;
    selectedLead.notas = nuevasNotas;
    saveFeedback.textContent = "Guardado (Modo Demo)";
    renderizar();
    return;
  }

  try {
    await updateDoc(doc(db, "leads", selectedLead.id), {
      estado: nuevoEstado,
      notas: nuevasNotas,
    });
    saveFeedback.textContent = "✓ Guardado en Firebase";
  } catch (err) {
    saveFeedback.textContent = "Error al guardar";
  }
});

btnCopyEmail.addEventListener("click", () => {
  navigator.clipboard.writeText(modalEmailBody.textContent);
  btnCopyEmail.textContent = "¡Copiado!";
  setTimeout(() => (btnCopyEmail.textContent = "Copiar correo"), 1500);
});

btnCopyWa.addEventListener("click", () => {
  navigator.clipboard.writeText(modalWaBody.textContent);
  btnCopyWa.textContent = "¡Copiado!";
  setTimeout(() => (btnCopyWa.textContent = "Copiar mensaje"), 1500);
});

modalClose.addEventListener("click", () => modal.classList.add("hidden"));
modal.addEventListener("click", (e) => {
  if (e.target === modal) modal.classList.add("hidden");
});

sourceTabs.addEventListener("click", (e) => {
  const btn = e.target.closest(".tab");
  if (!btn) return;
  document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  activeType = btn.dataset.type;
  renderizar();
});

searchInput.addEventListener("input", renderizar);
statusFilter.addEventListener("change", renderizar);
