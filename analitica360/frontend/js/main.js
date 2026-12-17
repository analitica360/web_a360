// Menú móvil
const menuBtn = document.getElementById("menuBtn");
const mobileMenu = document.getElementById("mobileMenu");
if (menuBtn && mobileMenu) {
  menuBtn.addEventListener("click", () => mobileMenu.classList.toggle("open"));
}

// Control de la animación inicial (se muestra una vez por sesión para no estorbar)
const overlay = document.getElementById("introOverlay");
const skipBtn = document.getElementById("skipIntro");

function cerrarIntro() {
  if (!overlay) return;
  overlay.classList.add("hidden");
  sessionStorage.setItem("a360_intro_vista", "1");
}

if (overlay) {
  if (sessionStorage.getItem("a360_intro_vista") === "1") {
    overlay.style.display = "none";
  } else {
    setTimeout(cerrarIntro, 1900);
    if (skipBtn) skipBtn.addEventListener("click", cerrarIntro);
    window.addEventListener("wheel", cerrarIntro, { once: true });
    window.addEventListener("touchmove", cerrarIntro, { once: true });
  }
}
