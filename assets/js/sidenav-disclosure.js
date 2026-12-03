(function () {
  "use strict";
  document.querySelectorAll(".site-sidenav-toggle").forEach(function (button) {
    var content = document.getElementById(button.getAttribute("aria-controls"));
    if (!content) return;
    button.addEventListener("click", function () {
      var expanded = button.getAttribute("aria-expanded") === "true";
      button.setAttribute("aria-expanded", String(!expanded));
      content.hidden = expanded;
    });
  });

  function updateSelectedSection() {
    document.querySelectorAll(".site-sidenav-process a").forEach(function (link) {
      var destination = new URL(link.href, window.location.href);
      var samePage = destination.origin === window.location.origin &&
        destination.pathname === window.location.pathname &&
        destination.search === window.location.search;
      var selected = samePage && destination.hash === window.location.hash &&
        destination.hash !== "";
      link.parentElement.classList.toggle("is-selected-section", selected);
      if (selected) {
        link.setAttribute("aria-current", "location");
      } else {
        link.removeAttribute("aria-current");
      }
    });
  }
  updateSelectedSection();
  window.addEventListener("hashchange", updateSelectedSection);
  window.addEventListener("pageshow", updateSelectedSection);
}());
