/* Loaded before Analytics, only on the static quote confirmation page. */
(function () {
  var confirmed = false;
  try {
    var key = "morgillo:quote-confirmation";
    var receipt = JSON.parse(sessionStorage.getItem(key) || "null");
    sessionStorage.removeItem(key);
    var age = receipt && Date.now() - receipt.confirmedAt;
    confirmed = !!receipt && typeof receipt.confirmedAt === "number" && age >= 0 && age < 300000;
  } catch { /* Storage unavailable: do not treat a direct visit as a quote. */ }
  if (confirmed) document.documentElement.dataset.quoteConfirmed = "true";
  else location.replace("/maquinaria/");
})();
