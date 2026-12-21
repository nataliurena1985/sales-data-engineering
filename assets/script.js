(function () {
  "use strict";

  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Iluminación sutil siguiendo el cursor (hero + tarjetas)
  function bindGlow(selector) {
    var nodes = document.querySelectorAll(selector);
    Array.prototype.forEach.call(nodes, function (node) {
      node.addEventListener("pointermove", function (event) {
        if (reduceMotion) return;
        var rect = node.getBoundingClientRect();
        node.style.setProperty("--mx", (event.clientX - rect.left) + "px");
        node.style.setProperty("--my", (event.clientY - rect.top) + "px");
      });
      node.addEventListener("pointerleave", function () {
        node.style.removeProperty("--mx");
        node.style.removeProperty("--my");
      });
    });
  }

  bindGlow(".sd-hero");
  bindGlow(".sd-schema-card");
  bindGlow(".sd-color-btn");

  // Selector de esquema (Batch / Streaming / Medallion)
  var cards = document.querySelectorAll(".sd-schema-card");
  var output = document.getElementById("sd-schema-output");

  Array.prototype.forEach.call(cards, function (card) {
    card.addEventListener("click", function () {
      Array.prototype.forEach.call(cards, function (c) {
        c.classList.remove("active");
      });
      card.classList.add("active");
      if (output) {
        output.textContent = card.getAttribute("data-detail") || "";
      }
    });
    card.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        card.click();
      }
    });
  });

  // Selector de paleta de colores
  var colorButtons = document.querySelectorAll(".sd-color-btn");
  var root = document.documentElement;

  function setPalette(button) {
    Array.prototype.forEach.call(colorButtons, function (b) {
      b.classList.remove("active");
    });
    button.classList.add("active");

    root.style.setProperty("--sd-accent", button.getAttribute("data-accent"));
    root.style.setProperty("--sd-accent-2", button.getAttribute("data-accent-2"));
    root.style.setProperty("--sd-accent-rgb", button.getAttribute("data-rgb"));
    root.style.setProperty("--sd-accent2-rgb", button.getAttribute("data-rgb-2"));
  }

  Array.prototype.forEach.call(colorButtons, function (button) {
    button.addEventListener("click", function () {
      setPalette(button);
    });
  });

  // Revelado suave al cargar, solo si el usuario no pidió movimiento reducido
  if (!reduceMotion && "IntersectionObserver" in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.style.opacity = "1";
          entry.target.style.transform = "translateY(0)";
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });

    Array.prototype.forEach.call(document.querySelectorAll(".sd-hero, .sd-schema-card"), function (node, index) {
      node.style.opacity = "0";
      node.style.transform = "translateY(10px)";
      node.style.transitionDelay = (index * 45) + "ms";
      observer.observe(node);
    });
  }
})();
