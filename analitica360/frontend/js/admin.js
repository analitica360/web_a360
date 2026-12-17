// frontend/js/admin.js
const tokenKey = "a360_admin_token";

function getToken() { return localStorage.getItem(tokenKey); }

function mostrarPanel(activo) {
  document.getElementById("loginView").style.display = activo ? "none" : "block";
  document.getElementById("panelView").style.display = activo ? "block" : "none";
  document.getElementById("btnLogout").style.display = activo ? "inline-block" : "none";
  if (activo) { cargarEncuestas(); cargarProyectosAdmin(); }
}

document.getElementById("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: document.getElementById("adminEmail").value,
      password: document.getElementById("adminPassword").value,
    }),
  });
  const data = await res.json();
  if (!res.ok) {
    document.getElementById("loginMsg").innerHTML = `<div class="alert alert-err">${data.error}</div>`;
    return;
  }
  localStorage.setItem(tokenKey, data.token);
  mostrarPanel(true);
});

document.getElementById("btnLogout").addEventListener("click", () => {
  localStorage.removeItem(tokenKey);
  mostrarPanel(false);
});

async function cargarEncuestas() {
  const res = await fetch(`${API_BASE_URL}/api/admin/encuestas`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  if (res.status === 401) { localStorage.removeItem(tokenKey); mostrarPanel(false); return; }
  const lista = await res.json();
  const box = document.getElementById("listaEncuestas");
  if (!lista.length) { box.innerHTML = "<p>Aún no hay encuestas.</p>"; return; }
  box.innerHTML = lista.map((e) => `
    <div class="card">
      <span class="tag">${e.estado}</span>
      <h3>${e.nombre_cliente} ${e.negocio ? `(${e.negocio})` : ""}</h3>
      <p><strong>WhatsApp:</strong> ${e.telefono_whatsapp} | <strong>Tipo:</strong> ${e.tipo_proyecto}</p>
      <p><strong>Pagos:</strong> ${e.requiere_pagos ? "Sí" : "No"} | <strong>Redirigir WA:</strong> ${e.requiere_whatsapp ? "Sí" : "No"}</p>
      <p><strong>Plazo:</strong> ${e.plazo_deseado || "-"} | <strong>Presupuesto:</strong> ${e.presupuesto_aprox || "-"}</p>
      <div style="margin-top:12px;">
        <select onchange="cambiarEstado(${e.id}, this.value)">
          ${["nuevo", "contactado", "cotizado", "cerrado", "descartado"].map((s) =>
            `<option value="${s}" ${s === e.estado ? "selected" : ""}>${s}</option>`
          ).join("")}
        </select>
      </div>
    </div>
  `).join("");
}

async function cambiarEstado(id, estado) {
  await fetch(`${API_BASE_URL}/api/admin/encuestas/${id}/estado`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken()}` },
    body: JSON.stringify({ estado }),
  });
  cargarEncuestas();
}

document.getElementById("proyectoForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const res = await fetch(`${API_BASE_URL}/api/admin/proyectos`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken()}` },
    body: JSON.stringify({
      titulo: document.getElementById("pTitulo").value,
      categoria: document.getElementById("pCategoria").value,
      sitio_url: document.getElementById("pUrl").value,
      descripcion: document.getElementById("pDesc").value,
    }),
  });
  const data = await res.json();
  document.getElementById("proyMsg").innerHTML = res.ok
    ? `<div class="alert alert-ok">Proyecto agregado.</div>`
    : `<div class="alert alert-err">${data.error}</div>`;
  if (res.ok) { e.target.reset(); cargarProyectosAdmin(); }
});

async function cargarProyectosAdmin() {
  const res = await fetch(`${API_BASE_URL}/api/proyectos`);
  const lista = await res.json();
  document.getElementById("adminProyectos").innerHTML = lista.map((p) => `
    <div class="card">
      <span class="tag">${p.categoria}</span>
      <h3>${p.titulo}</h3>
      <p>${p.sitio_url}</p>
      <button class="btn btn-outline" style="margin-top:12px;" onclick="eliminarProyecto(${p.id})">Eliminar</button>
    </div>
  `).join("");
}

async function eliminarProyecto(id) {
  if (!confirm("¿Eliminar este proyecto?")) return;
  await fetch(`${API_BASE_URL}/api/admin/proyectos/${id}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  cargarProyectosAdmin();
}

mostrarPanel(Boolean(getToken()));
