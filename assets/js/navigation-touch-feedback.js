(function () {
  "use strict";

  // Use the actual input type, so tablet rotation does not change tap feedback.
  var selector = ".usa-header--extended .usa-nav__submenu a";
  var touchedLink = null;
  var touchedAt = 0;

  document.addEventListener("pointerdown", function (event) {
    touchedLink = event.pointerType === "touch" || event.pointerType === "pen"
      ? event.target.closest(selector) : null;
    touchedAt = Date.now();
  });

  document.addEventListener("pointercancel", function () {
    touchedLink = null;
  });

  document.addEventListener("click", function (event) {
    var link = event.target.closest(selector);
    if (!link || link !== touchedLink || Date.now() - touchedAt > 1500) return;
    touchedLink = null;
    if (event.defaultPrevented || event.button !== 0 || event.ctrlKey ||
        event.metaKey || event.shiftKey || event.altKey ||
        link.hasAttribute("download") ||
        (link.target && link.target !== "_self")) return;

    event.preventDefault();
    link.classList.add("is-touch-selected");
    window.setTimeout(function () {
      link.classList.remove("is-touch-selected");
      window.location.assign(link.href);
    }, 120);
  });
}());
