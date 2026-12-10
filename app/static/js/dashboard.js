/* Village Bank — dashboard chart (Phase 3).
   Deposits vs withdrawals for the last 6 months, drawn on a
   plain canvas — no chart library, no internet needed. The
   data comes from a data-series attribute on the canvas, put
   there by the dashboard template (real repository data). */
(function () {
  var canvas = document.getElementById("monthly-chart");
  if (!canvas || !canvas.getContext) { return; }
  var series;
  try {
    series = JSON.parse(canvas.getAttribute("data-series") || "[]");
  } catch (e) { return; }
  if (!series.length) { return; }
  var ctx = canvas.getContext("2d");
  var width = canvas.width = canvas.offsetWidth || 600;
  var height = canvas.height = 220;
  var max = 1;
  series.forEach(function (row) {
    max = Math.max(max, row.deposits, row.withdrawals);
  });
  var padLeft = 8, padBottom = 26, padTop = 12;
  var plotH = height - padTop - padBottom;
  var groupW = width / series.length;
  var barW = Math.min(26, (groupW - 24) / 2);
  ctx.font = "12px sans-serif";
  ctx.textAlign = "center";
  series.forEach(function (row, i) {
    var x = i * groupW + groupW / 2;
    var depH = (row.deposits / max) * plotH;
    var wdH = (row.withdrawals / max) * plotH;
    ctx.fillStyle = "#1a7f5e";
    ctx.fillRect(x - barW - 2, height - padBottom - depH, barW, depH);
    ctx.fillStyle = "#c9a227";
    ctx.fillRect(x + 2, height - padBottom - wdH, barW, wdH);
    ctx.fillStyle = "#5d6b64";
    ctx.fillText(row.label, x, height - 8);
  });
})();
