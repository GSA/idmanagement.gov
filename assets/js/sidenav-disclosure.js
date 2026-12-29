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

  var sections = [];
  document.querySelectorAll(".site-sidenav-process a").forEach(function (link) {
      var destination = new URL(link.href, window.location.href);
      var samePage = destination.origin === window.location.origin &&
        destination.pathname === window.location.pathname &&
        destination.search === window.location.search;
      if (!samePage || !destination.hash) return;
      var target;
      try {
        target = document.getElementById(decodeURIComponent(destination.hash.slice(1)));
      } catch (error) {
        return;
      }
      if (target) sections.push({ link: link, target: target });
  });

  function selectSection(active) {
    sections.forEach(function (section) {
      var selected = section === active;
      section.link.parentElement.classList.toggle("is-selected-section", selected);
      if (selected) {
        section.link.setAttribute("aria-current", "location");
      } else {
        section.link.removeAttribute("aria-current");
      }
    });
  }

  var contentContainer = document.getElementById("main-content");
  var stickySidenav = document.querySelector(".usa-sticky-sidenav");

  function updateFromScroll() {
    // Use the content area's visible top, below the sticky navigation stack.
    var contentTop = contentContainer ? contentContainer.getBoundingClientRect().top : 0;
    var stickyTop = 0;
    if (stickySidenav) {
      var sidenavStyle = window.getComputedStyle(stickySidenav);
      if (sidenavStyle.position === "sticky" || sidenavStyle.position === "-webkit-sticky") {
        stickyTop = parseFloat(sidenavStyle.top) || 0;
      }
    }
    var activationOffset = Math.max(0, contentTop, stickyTop) + 20;
    var active = null;
    var nearestTop = -Infinity;
    sections.forEach(function (section) {
      if (!section.target.getClientRects().length) return;
      var top = section.target.getBoundingClientRect().top;
      if (top <= activationOffset && top >= nearestTop) {
        active = section;
        nearestTop = top;
      }
    });
    selectSection(active);
  }

  function updateFromHash() {
    var active = sections.find(function (section) {
      return new URL(section.link.href, window.location.href).hash === window.location.hash;
    });
    if (active) selectSection(active);
    else updateFromScroll();
  }

  var scheduled = false;
  function scheduleUpdate() {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(function () {
      scheduled = false;
      updateFromScroll();
    });
  }

  if (sections.length) {
    updateFromHash();
    window.addEventListener("scroll", scheduleUpdate, { passive: true });
    window.addEventListener("resize", scheduleUpdate);
    window.addEventListener("hashchange", updateFromHash);
    window.addEventListener("pageshow", updateFromHash);
    window.addEventListener("load", updateFromHash);
  }
}());
