// Hides links to placeholder pages (listed in window.NB_DRAFTS by hooks/drafts.py).
// Typing the toggle code on the page, or into the search box, shows or hides them; the choice
// is remembered in this browser. Only the code's SHA-256 hash is stored here.
(function () {
  var HASH = "451ebc4416e83bf1ad1133f2ae50f32a246618929d2f877c02fcf57863a84e02";
  var LEN = 6;
  var root = document.documentElement;
  var drafts = new Set(window.NB_DRAFTS || []);

  function path(a) {
    try { return new URL(a.getAttribute("href"), location.href).pathname; } catch (e) { return null; }
  }

  function mark() {
    if (!drafts.size) return;
    var links = document.querySelectorAll(".md-sidebar--primary a, .md-content a, .md-footer a");
    links.forEach(function (a) {
      if (drafts.has(path(a))) a.classList.add("nb-draft-link");
    });
    // A list item whose every link is a placeholder is hidden (deepest first, so
    // sections empty out from the inside).
    var items = Array.prototype.slice.call(
      document.querySelectorAll(".md-sidebar--primary li, .md-content li")).reverse();
    items.forEach(function (li) {
      var as = li.querySelectorAll("a");
      if (as.length && Array.prototype.every.call(as, function (a) { return a.classList.contains("nb-draft-link"); }))
        li.classList.add("nb-draft");
    });
    document.querySelectorAll(".md-footer a.nb-draft-link, .md-sidebar--primary a.nb-draft-link")
      .forEach(function (a) { a.classList.add("nb-draft"); });
    // A page heading (e.g. "Relativity" on the Physics page) is hidden when everything under
    // it, up to the next heading of the same level, is hidden; so is its "On this page" entry.
    var hidden = function (el) {
      return el.classList.contains("nb-draft") ||
        (/^(UL|OL)$/.test(el.tagName) && el.children.length > 0 &&
         Array.prototype.every.call(el.children, function (li) { return li.classList.contains("nb-draft"); }));
    };
    ["H4", "H3", "H2"].forEach(function (tag) {
      document.querySelectorAll(".md-content " + tag).forEach(function (h) {
        var level = +tag[1], body = [];
        for (var n = h.nextElementSibling; n; n = n.nextElementSibling) {
          if (/^H[1-6]$/.test(n.tagName) && +n.tagName[1] <= level) break;
          body.push(n);
        }
        if (!body.length || !body.some(function (el) { return el.querySelector("a.nb-draft-link") || el.classList.contains("nb-draft"); })) return;
        if (!body.every(hidden)) return;
        h.classList.add("nb-draft");
        body.forEach(function (el) { el.classList.add("nb-draft"); });
        if (h.id) {
          var toc = document.querySelector('.md-sidebar--secondary a[href="#' + h.id + '"]');
          if (toc && toc.parentElement) toc.parentElement.classList.add("nb-draft");
        }
      });
    });
    // The "Course Notes" title is hidden when nothing below it is left.
    document.querySelectorAll(".nb-group-title").forEach(function (t) {
      var n = t.nextElementSibling, any = false;
      for (; n; n = n.nextElementSibling) {
        if (!n.classList.contains("nb-draft") && n.querySelector("a") && !n.matches(":last-child")) { any = true; break; }
      }
      if (!any) t.classList.add("nb-draft");
    });
  }

  function toast(text) {
    var t = document.createElement("div");
    t.className = "nb-toast";
    t.textContent = text;
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 1800);
  }

  async function sha256(s) {
    var buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
    return Array.from(new Uint8Array(buf), function (b) { return b.toString(16).padStart(2, "0"); }).join("");
  }

  function toggle() {
    var show = root.getAttribute("data-nb-drafts") !== "shown";
    if (show) root.setAttribute("data-nb-drafts", "shown"); else root.removeAttribute("data-nb-drafts");
    try { localStorage.setItem("nb-show-drafts", show ? "1" : "0"); } catch (err) {}
    toast(show ? "Placeholder pages shown" : "Placeholder pages hidden");
  }

  async function isCode(s) {
    return s.length === LEN && !!(window.crypto && crypto.subtle) && (await sha256(s)) === HASH;
  }

  // 1) Typed anywhere on the page (keyboard, not inside a text field).
  var typed = "";
  document.addEventListener("keydown", async function (e) {
    var el = e.target;
    if (e.ctrlKey || e.metaKey || e.altKey || !e.key || e.key.length !== 1) return;
    if (el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName))) return;
    typed = (typed + e.key.toLowerCase()).slice(-LEN);
    if (!(await isCode(typed))) return;
    typed = "";
    toggle();
  });

  // 2) Typed into the search box (works on phones, which have no keyboard otherwise).
  document.addEventListener("input", async function (e) {
    var el = e.target;
    if (!el || !el.matches || !el.matches("input.md-search__input")) return;
    var value = el.value.trim().toLowerCase();
    if (!(await isCode(value))) return;
    el.value = "";
    el.dispatchEvent(new Event("input", { bubbles: true }));  // clear the search results
    el.blur();
    var reset = document.querySelector("[data-md-toggle=search]");
    if (reset) reset.checked = false;                          // close the search overlay
    toggle();
  });

  mark();
})();
