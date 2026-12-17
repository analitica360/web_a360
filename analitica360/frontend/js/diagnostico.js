// frontend/js/diagnostico.js
function irPaso(num) {
  if (num === 2 && !document.getElementById("tipo_proyecto").value) {
    mostrarMensaje("Selecciona el tipo de página que necesitas para continuar.", "err");
    return;
  }
  limpiarMensaje();
  document.querySelectorAll(".step").forEach((s) => s.classList.remove("active"));
  document.querySelector(`.step[data-step="${num}"]`).classList.add("active");
  document.getElementById("progressFill").style.width = `${num * 33.33}%`;
}

function mostrarMensaje(texto, tipo) {
  const box = document.getElementById("mensajeForm");
  box.innerHTML = `<div class="alert ${tipo === "ok" ? "alert-ok" : "alert-err"}">${texto}</div>`;
}

function limpiarMensaje() {
  document.getElementById("mensajeForm").innerHTML = "";
}

document.getElementById("encuestaForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  limpiarMensaje();
  const btn = document.getElementById("btnEnviar");
  btn.disabled = true;
  btn.textContent = "Enviando...";

  const payload = {
    website_confirm: e.target.website_confirm.value,
    tipo_proyecto: document.getElementById("tipo_proyecto").value,
    requiere_whatsapp: document.getElementById("requiere_whatsapp").checked,
    requiere_pagos: document.getElementById("requiere_pagos").checked,
    tiene_dominio_logo: document.getElementById("tiene_dominio_logo").value,
    secciones_estimadas: document.getElementById("secciones_estimadas").value,
    plazo_deseado: document.getElementById("plazo_deseado").value,
    presupuesto_aprox: document.getElementById("presupuesto_aprox").value,
    nombre_cliente: document.getElementById("nombre_cliente").value,
    negocio: document.getElementById("negocio").value,
    telefono_whatsapp: document.getElementById("telefono_whatsapp").value,
    correo: document.getElementById("correo").value,
    notas_adicionales: document.getElementById("notas_adicionales").value,
  };

  try {
    const res = await fetch(`${API_BASE_URL}/api/encuestas`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      mostrarMensaje(data.error || "Revisa los datos ingresados.", "err");
    } else {
      e.target.reset();
      irPaso(1);
      mostrarMensaje(data.mensaje || "¡Diagnóstico enviado con éxito!", "ok");
    }
  } catch (err) {
    mostrarMensaje("Error de conexión con el servidor. Intenta de nuevo.", "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "Enviar diagnóstico";
  }
});
