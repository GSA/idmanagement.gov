(function () {
  "use strict";
  var button = document.querySelector(".site-breadcrumb-copy");
  if (!button || !navigator.clipboard || !navigator.clipboard.writeText) return;
  var status = document.querySelector("[data-breadcrumb-copy-status]");
  button.hidden = false;
  button.addEventListener("click", async function () {
    try {
      await navigator.clipboard.writeText(window.location.href);
      status.textContent = "Page link copied to clipboard.";
      button.setAttribute("aria-label", "Page link copied. Copy again");
    } catch (error) {
      status.textContent = "Could not copy the page link. Copy it from your browser address bar.";
    }
  });
}());
