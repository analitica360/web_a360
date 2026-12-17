// frontend/js/portafolio.js
function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str || "";
  return div.innerHTML;
}

async function cargarPortafolio() {
  const contenedor = document.getElementById("listaProyectos");
  try {
    const res = await fetch(`${API_BASE_URL}/api/proyectos`);
    const proyectos = await res.json();
    if (!Array.isArray(proyectos) || proyectos.length === 0) {
      contenedor.innerHTML = "<p>Aún no hay proyectos publicados.</p>";
      return;
    }
    contenedor.innerHTML = proyectos.map((p) => `
      <article class="card">
        <span class="tag">${escapeHtml(p.categoria)}</span>
        <h3>${escapeHtml(p.titulo)}</h3>
        <p style="margin-bottom:18px;">${escapeHtml(p.descripcion)}</p>
        <a href="${escapeHtml(p.sitio_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-outline">Visitar sitio</a>
      </article>
    `).join("");
  } catch (e) {
        contenedor.innerHTML = `<p>ERROR: ${escapeHtml(e.message)} | URL: ${escapeHtml(String(API_BASE_URL))}</p>`;
  }
}

cargarPortafolio();
