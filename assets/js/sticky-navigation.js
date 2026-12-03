(function () {
  "use strict";
  var header = document.querySelector(".usa-header--extended");
  if (!header) return;
  var navbar = header.querySelector(".usa-navbar");
  var navigation = header.querySelector(".usa-nav");
  var breadcrumbs = document.querySelector(".site-breadcrumb-band");
  function measure() {
    document.documentElement.style.setProperty("--site-navbar-height", navbar.getBoundingClientRect().height + "px");
    document.documentElement.style.setProperty("--site-main-menu-height", navigation.getBoundingClientRect().height + "px");
    document.documentElement.style.setProperty("--site-sticky-stack-height",
      (navigation.getBoundingClientRect().height + (breadcrumbs ? breadcrumbs.getBoundingClientRect().height : 0)) + "px");
  }
  measure();
  if (window.ResizeObserver) {
    var observer = new ResizeObserver(measure);
    observer.observe(navbar);
    observer.observe(navigation);
    if (breadcrumbs) observer.observe(breadcrumbs);
  } else {
    window.addEventListener("resize", measure);
  }
}());
