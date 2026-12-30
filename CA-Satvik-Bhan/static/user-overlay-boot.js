/** Classic script: shows cloud toolbar on file:// when ES modules cannot load. */
(function () {
  if (location.protocol !== "file:") return;

  function mount() {
    if (document.querySelector(".user-overlay-bar")) return;
    var tb = document.querySelector(".toolbar");
  var bar =
      '<div class="user-overlay-bar" id="uo-file-fallback">' +
      '<span class="uo-label">Cloud</span>' +
      '<span class="uo-label" style="text-transform:none;color:#993c1d;">Open via GitHub Pages or <code>python3 -m http.server</code> (file:// blocks cloud toolbar)</span>' +
      '<button type="button" disabled>+ Text</button>' +
      '<button type="button" disabled>+ Quiz</button>' +
      "</div>";
    if (tb) tb.insertAdjacentHTML("beforeend", bar);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
})();