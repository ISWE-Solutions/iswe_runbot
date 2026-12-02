/* Manuals page: mark the searched words in the results, and draw ```mermaid diagrams (the
   library loads only when the page has one; a diagram that cannot be drawn keeps its source). */
(function () {
  "use strict";
  var MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs";

  function highlight(root, words) {
    if (!root || !words.length) return;
    var re = new RegExp("(" + words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("|") + ")", "gi");
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        return n.parentNode.closest("pre, code, mark, script") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      }
    });
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(function (n) {
      if (!re.test(n.nodeValue)) return;
      re.lastIndex = 0;
      var span = document.createElement("span");
      span.innerHTML = n.nodeValue.replace(/[&<>]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]; })
        .replace(re, "<mark>$1</mark>");
      n.parentNode.replaceChild(span, n);
    });
  }

  var results = document.querySelector(".manual-results");
  if (results) {
    highlight(results, (results.dataset.words || "").split(/\s+/).filter(function (w) { return w.length > 1; }));
  }

  if (document.querySelector("pre.mermaid")) {
    import(MERMAID).then(function (m) {
      m.default.initialize({ startOnLoad: false, securityLevel: "strict", theme: "neutral" });
      return m.default.run({ querySelector: "pre.mermaid" });
    }).catch(function () { /* the source stays visible */ });
  }
})();
