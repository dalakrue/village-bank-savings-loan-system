/* Village Bank — live table search (Phase 3).
   Filters the rows of any table with [data-live-search] as the
   staff member types, without a page reload. The server search
   (Dashboard ?q=) still works for the full list — this only
   narrows the rows already on the page. */
(function () {
  document.querySelectorAll("[data-live-search]").forEach(function (input) {
    var table = document.getElementById(input.getAttribute("data-live-search"));
    if (!table) { return; }
    var timer = null;
    input.addEventListener("input", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        var q = input.value.trim().toLowerCase();
        table.querySelectorAll("tbody tr").forEach(function (row) {
          row.style.display = (!q || row.textContent.toLowerCase().indexOf(q) !== -1) ? "" : "none";
        });
      }, 150);
    });
  });
})();
