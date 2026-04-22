// API_BASE pointe vers le backend Flask (même IP que le serveur)
const API_BASE = `http://${window.location.hostname}:5000/api`;

// Navigation entre onglets
document.querySelectorAll(".nav-tab").forEach(tab => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".nav-tab").forEach(t => t.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(s => s.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(`tab-${tab.dataset.tab}`).classList.add("active");
    if (tab.dataset.tab === "history") loadHistory();
    if (tab.dataset.tab === "dashboard") loadDashboard();
  });
});

// Service Worker
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

// Utilitaires
function badgeClass(val) {
  if (!val) return "badge-no";
  const v = val.toLowerCase();
  if (v === "oui") return "badge-yes";
  if (v === "non") return "badge-no";
  return "badge-partial";
}

function formatDate(dt) {
  return new Date(dt).toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

window.API_BASE = API_BASE;
window.badgeClass = badgeClass;
window.formatDate = formatDate;
