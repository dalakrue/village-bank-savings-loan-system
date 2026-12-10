/* Village Bank — shared behaviour (Phase 3).
   Sidebar toggle on phones, flash messages that fade away,
   and a confirm step before closing an account. No library. */
(function () {
  var menuBtn = document.getElementById("menu-btn");
  var sidebar = document.getElementById("sidebar");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", function () {
      sidebar.classList.toggle("closed");
    });
  }

  // Flash messages fade out after 8 seconds.
  window.setTimeout(function () {
    document.querySelectorAll(".flash li").forEach(function (item) {
      item.style.transition = "opacity 1s";
      item.style.opacity = "0";
    });
  }, 8000);

  // Closing an account cannot be undone by accident.
  document.querySelectorAll("[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });
})();
