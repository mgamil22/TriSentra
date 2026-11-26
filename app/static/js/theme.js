const root = document.documentElement;
const themeKey = "trisentra-theme";

try {
  const saved = localStorage.getItem(themeKey);
  if (saved === "light" || saved === "dark") root.dataset.theme = saved;
} catch {
  // The theme remains usable when browser storage is unavailable.
}

document.addEventListener("DOMContentLoaded", () => {
  const switcher = document.querySelector(".theme-switch");
  const options = switcher.querySelectorAll("[data-set-theme]");

  function applyTheme(theme) {
    root.dataset.theme = theme;
    for (const option of options) {
      option.setAttribute("aria-pressed", String(option.dataset.setTheme === theme));
    }
    document.dispatchEvent(new Event("trisentra-theme-change"));
  }

  applyTheme(root.dataset.theme);
  switcher.hidden = false;
  requestAnimationFrame(() => root.classList.add("theme-ready"));
  switcher.addEventListener("click", (event) => {
    const option = event.target.closest("[data-set-theme]");
    if (!option) return;
    const theme = option.dataset.setTheme;
    applyTheme(theme);
    try {
      localStorage.setItem(themeKey, theme);
    } catch {
      // The active theme still applies to this page.
    }
  });

  const sidebar = document.querySelector(".sidebar-toggle");
  const compact = matchMedia("(max-width: 860px)");
  const syncSidebar = () => {
    const expanded = root.dataset.sidebar ? root.dataset.sidebar === "expanded" : !compact.matches;
    sidebar.setAttribute("aria-expanded", String(expanded));
    sidebar.setAttribute("aria-label", expanded ? "Collapse sidebar" : "Expand sidebar");
    return expanded;
  };
  sidebar.hidden = false;
  syncSidebar();
  compact.addEventListener("change", () => {
    delete root.dataset.sidebar;
    syncSidebar();
  });
  sidebar.addEventListener("click", () => {
    root.dataset.sidebar = syncSidebar() ? "collapsed" : "expanded";
    syncSidebar();
  });
});
