// Site behaviour: scroll reveal and reading progress.
// No third-party libraries; respects prefers-reduced-motion.
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 1. Scroll reveal for elements marked with data-aos (replaces AOS).
  var items = document.querySelectorAll("[data-aos]");
  if (!reduceMotion && "IntersectionObserver" in window && items.length) {
    document.documentElement.classList.add("js-reveal");
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          var el = entry.target;
          var delay = parseInt(el.getAttribute("data-aos-delay") || "0", 10);
          if (delay) el.style.transitionDelay = Math.min(delay, 600) + "ms";
          el.classList.add("is-visible");
          observer.unobserve(el);
        });
      },
      { rootMargin: "0px 0px -50px 0px" }
    );
    items.forEach(function (el) {
      observer.observe(el);
    });
  }

  // 2. Reading progress bar, updated at most once per frame.
  var bar = document.getElementById("progress-bar");
  if (bar) {
    var ticking = false;
    var update = function () {
      var doc = document.documentElement;
      var max = doc.scrollHeight - doc.clientHeight;
      var ratio = max > 0 ? doc.scrollTop / max : 0;
      bar.style.transform = "scaleX(" + ratio + ")";
      ticking = false;
    };
    window.addEventListener(
      "scroll",
      function () {
        if (!ticking) {
          ticking = true;
          window.requestAnimationFrame(update);
        }
      },
      { passive: true }
    );
    update();
  }
})();
