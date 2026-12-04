(function () {
  "use strict";

  var menus = document.querySelectorAll(".usa-header--extended .usa-nav__submenu");
  menus.forEach(function (menu) {
    // Keep the hint outside the scrolling list so it stays at the visible bottom.
    var hint = document.createElement("span");
    hint.className = "site-nav-scroll-hint";
    var label = document.createElement("span");
    label.textContent = "Scroll for more items";
    var arrow = document.createElement("span");
    arrow.className = "site-nav-scroll-arrow";
    hint.appendChild(label);
    hint.appendChild(arrow);
    hint.setAttribute("aria-hidden", "true");
    hint.hidden = true;
    menu.insertAdjacentElement("afterend", hint);

    function update() {
      if (window.matchMedia("(min-width: 64em)").matches && menu.getClientRects().length) {
        // The header height changes with zoom, font size, and viewport width.
        // Keep the menu and its hint inside the actual visible viewport.
        var available = window.innerHeight - menu.getBoundingClientRect().top - 16;
        menu.style.maxHeight = Math.max(44, available) + "px";
      } else {
        menu.style.removeProperty("max-height");
      }
      var canScroll = /auto|scroll/.test(window.getComputedStyle(menu).overflowY);
      var extraPadding = menu.classList.contains("has-scroll-footer") ? 40 : 0;
      menu.classList.toggle("has-scroll-footer", canScroll &&
        menu.scrollHeight - extraPadding > menu.clientHeight + 1);
      var moreBelow = menu.scrollHeight - menu.clientHeight - menu.scrollTop > 1;
      hint.hidden = !menu.getClientRects().length || !canScroll || !moreBelow;
      if (hint.hidden) return;
      hint.style.left = menu.offsetLeft + "px";
      hint.style.top = (menu.offsetTop + menu.clientHeight - 40) + "px";
      hint.style.width = menu.offsetWidth + "px";
    }

    menu.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    window.addEventListener("scroll", update, { passive: true });
    new MutationObserver(function (records) {
      if (records.some(function (record) { return record.target !== hint; })) update();
    }).observe(menu.parentElement, {
      attributes: true,
      subtree: true,
      attributeFilter: ["hidden", "aria-expanded"]
    });
    if (window.ResizeObserver) new ResizeObserver(update).observe(menu);
    if (document.fonts) document.fonts.ready.then(update);
    update();
  });
}());
