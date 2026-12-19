// Builds the table of contents for a blog post from its h2/h3 headings.
(function () {
  "use strict";
  var toc = document.getElementById("toc");
  if (!toc) return;
  var headings = document.querySelectorAll(".post-content h2, .post-content h3");
  toc.textContent = "";
  if (!headings.length) {
    var p = document.createElement("p");
    p.className = "text-muted small mb-0";
    p.textContent = "No sections found.";
    toc.appendChild(p);
    return;
  }
  var ul = document.createElement("ul");
  ul.className = "list-unstyled mb-0";
  headings.forEach(function (heading, index) {
    var id = "section-" + index;
    heading.id = id;
    var li = document.createElement("li");
    li.className = "mb-2 " + (heading.tagName === "H3" ? "ms-3" : "fw-semibold");
    var a = document.createElement("a");
    a.href = "#" + id;
    a.className = "text-decoration-none";
    a.textContent = heading.textContent;
    li.appendChild(a);
    ul.appendChild(li);
  });
  toc.appendChild(ul);
})();
