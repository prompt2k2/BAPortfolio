// Theme toggle: cycles System -> Light -> Dark and remembers the choice.
// The initial theme is applied by a tiny inline script in <head> so there is
// no flash of the wrong theme; this file wires up the button and follows
// system changes while "System" is selected.
(function () {
  "use strict";
  var KEY = "theme";
  var ORDER = ["system", "light", "dark"];
  var LABELS = { system: "System", light: "Light", dark: "Dark" };
  var ICONS = { system: "fa-circle-half-stroke", light: "fa-sun", dark: "fa-moon" };
  var media = window.matchMedia("(prefers-color-scheme: dark)");
  var root = document.documentElement;

  function stored() {
    try { return localStorage.getItem(KEY) || "system"; } catch (e) { return "system"; }
  }

  function apply(pref) {
    var dark = pref === "dark" || (pref === "system" && media.matches);
    var mode = dark ? "dark" : "light";
    root.setAttribute("data-theme", mode);
    root.setAttribute("data-bs-theme", mode);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", dark ? "#071422" : "#0b1f33");
  }

  function render(button, pref) {
    var icon = button.querySelector("i");
    var label = button.querySelector(".theme-label");
    if (icon) icon.className = "fas " + ICONS[pref];
    if (label) label.textContent = LABELS[pref];
    var next = ORDER[(ORDER.indexOf(pref) + 1) % ORDER.length];
    button.setAttribute("aria-label", "Theme: " + LABELS[pref] + ". Switch to " + LABELS[next] + ".");
  }

  var pref = stored();
  apply(pref);

  var button = document.getElementById("theme-toggle");
  if (button) {
    render(button, pref);
    button.addEventListener("click", function () {
      pref = ORDER[(ORDER.indexOf(pref) + 1) % ORDER.length];
      try { localStorage.setItem(KEY, pref); } catch (e) {}
      apply(pref);
      render(button, pref);
    });
  }

  var onSystemChange = function () { if (pref === "system") apply(pref); };
  if (media.addEventListener) media.addEventListener("change", onSystemChange);
  else if (media.addListener) media.addListener(onSystemChange);
})();
