// Register page: water-level gauge fills as the password gets stronger; match indicator.
(function () {
  var pw = document.getElementById("password"), cf = document.getElementById("confirm");
  var fill = document.getElementById("gauge-fill"), label = document.getElementById("gauge-label");
  var match = document.getElementById("match-label");
  if (!pw || !fill) return;
  var names = ["Empty", "Seedling", "Sprout", "Growing", "Full harvest"];
  function score(v) {
    var s = 0;
    if (v.length >= 8) s++;
    if (v.length >= 12) s++;
    if (/[A-Z]/.test(v) && /[a-z]/.test(v)) s++;
    if (/\d/.test(v) && /[^A-Za-z0-9]/.test(v)) s++;
    return v.length ? Math.max(s, 1) : 0;
  }
  function update() {
    var s = score(pw.value);
    fill.style.width = (s * 25) + "%";
    fill.dataset.level = s;
    label.textContent = "Water level: " + names[s] + (pw.value.length && pw.value.length < 8 ? " (needs 8+ characters)" : "");
    if (cf && cf.value) {
      var ok = cf.value === pw.value;
      match.textContent = ok ? "Passwords match" : "Passwords do not match yet";
      match.className = "gauge-label " + (ok ? "ok" : "bad");
    } else if (match) { match.textContent = ""; }
  }
  pw.addEventListener("input", update);
  if (cf) cf.addEventListener("input", update);
  update();
})();
