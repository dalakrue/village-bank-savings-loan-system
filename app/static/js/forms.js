/* Village Bank — live previews on forms (Phase 3).
   New loan: shows the estimated monthly payment as the staff
   member types (same reducing-balance formula as the server;
   the server always recalculates it exactly — this is only a
   preview). Account page: shows the 90-day interest preview.
   Both use plain numbers; money is Decimal on the server. */
(function () {
  function monthlyPayment(principal, rate, months) {
    var r = rate / 1200;
    if (r === 0) { return principal / months; }
    var f = Math.pow(1 + r, months);
    return principal * r * f / (f - 1);
  }
  function fmt(n) {
    return n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " Ks";
  }

  // New loan form: #principal, #rate_percent, #months, #payment-preview
  var principal = document.getElementById("principal");
  var rate = document.getElementById("rate_percent");
  var months = document.getElementById("months");
  var preview = document.getElementById("payment-preview");
  if (principal && rate && months && preview) {
    var update = function () {
      var p = parseFloat(principal.value), r = parseFloat(rate.value),
          n = parseInt(months.value, 10);
      if (p > 0 && n > 0 && !isNaN(r) && r >= 0) {
        preview.textContent = "Estimated monthly payment: " + fmt(monthlyPayment(p, r, n));
      } else {
        preview.textContent = "";
      }
    };
    [principal, rate, months].forEach(function (el) {
      el.addEventListener("input", update);
    });
    update();
  }

  // Account page: #interest-days, #interest-preview, data-balance/rate
  var days = document.getElementById("interest-days");
  var interestPreview = document.getElementById("interest-preview");
  if (days && interestPreview) {
    var balance = parseFloat(interestPreview.getAttribute("data-balance") || "0");
    var accRate = parseFloat(interestPreview.getAttribute("data-rate") || "0");
    days.addEventListener("input", function () {
      var d = parseInt(days.value, 10);
      if (d >= 0 && !isNaN(d)) {
        interestPreview.textContent = "Interest for " + d + " days: " +
          fmt(balance * accRate * d / 36500);
      } else {
        interestPreview.textContent = "";
      }
    });
  }
})();
