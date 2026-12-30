// The examples index filters its cards while you type (the same rule as the server: every word of the search must occur).
// Without JavaScript the form is a plain GET and the server marks the excluded cards `hidden`.
(function () {
  var form = document.getElementById("gallery-form");
  var count = document.getElementById("gallery-count");
  if (!form || !count) return;
  var cards = [].slice.call(document.querySelectorAll(".gallery-card"));
  var groups = [].slice.call(document.querySelectorAll(".gallery-group"));
  var empty = document.getElementById("gallery-empty");
  function apply() {
    var f = form.elements;
    var words = f.q.value.toLowerCase().split(/\s+/).filter(Boolean);
    var shown = 0;
    cards.forEach(function (c) {
      var d = c.dataset;
      var ok = words.every(function (w) { return d.search.indexOf(w) >= 0; }) &&
        (!f.group.value || d.group === f.group.value) &&
        (!f.difficulty.value || d.difficulty === f.difficulty.value) &&
        (!f.domain.value || d.domains.indexOf("|" + f.domain.value + "|") >= 0) &&
        (!f.runs.checked || d.runs === "1");
      c.hidden = !ok;
      if (ok) shown++;
    });
    groups.forEach(function (g) { g.hidden = !g.querySelector(".gallery-card:not([hidden])"); });
    // the sentence comes from the page (it is translated there): {shown} of {total}
    var template = count.getAttribute("data-template") || "Showing {shown} of {total} examples";
    count.textContent = template.replace("{shown}", shown).replace("{total}", cards.length);
    if (empty) empty.hidden = shown > 0;
  }
  form.addEventListener("input", apply);
  form.addEventListener("submit", function (e) { e.preventDefault(); apply(); });
  apply();
})();
