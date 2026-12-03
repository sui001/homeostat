// Version corner tag for the Pages site. GitHub Pages fills version.json at build time (the commit it built and when),
// this shows it in the bottom-right corner, and every minute checks again: if a newer build has landed under an open
// page, it says so. Add to a page with <script src="version.js"></script> (path relative to the repo root).
(function () {
  var src = document.currentScript && document.currentScript.src;
  var url = src ? new URL("version.json", src).href : "version.json";
  var tag = document.createElement("div");
  tag.id = "pages-version";
  tag.style.cssText = "position:fixed;right:8px;bottom:6px;font:11px/1.3 ui-monospace,Menlo,Consolas,monospace;" +
    "color:#888;background:rgba(255,255,255,.85);padding:2px 6px;border-radius:3px;z-index:9999";
  tag.textContent = "version …";
  function fmt(v) {
    var d = new Date(v.built), when = isNaN(d) ? "" : " · built " + d.toLocaleString([], { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
    return "version " + (v.commit || "unknown") + when;
  }
  var seen = null;
  function check() {
    fetch(url + "?t=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (v) {
      var key = v.commit + "/" + v.built;
      if (seen === null) { seen = key; tag.textContent = fmt(v); tag.title = "Commit GitHub Pages built this page from"; }
      else if (key !== seen) { tag.textContent = "updated to " + v.commit + ", reload this page"; tag.style.color = "#b00"; }
    }).catch(function () { if (seen === null) tag.textContent = "version unknown (no version.json)"; });
  }
  function start() { document.body.appendChild(tag); check(); setInterval(check, 60000); }
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
