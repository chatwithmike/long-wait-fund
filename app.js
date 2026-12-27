// Small helpers shared by every page.
(function () {
  "use strict";
  const money = (value) => "RM" + value.toFixed(2);
  const percent = (value) => Math.round(value * 100) + "%";

  function el(tag, attributes, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attributes || {})) node.setAttribute(key, value);
    node.append(...children); // strings are added as text, never as HTML
    return node;
  }

  async function getJson(path) {
    const response = await fetch(path);
    if (!response.ok) throw new Error(`${path}: ${response.status}`);
    return response.json();
  }

  function showError(message) {
    const box = document.getElementById("error");
    box.textContent = message;
    box.hidden = false;
  }

  window.App = { money, percent, el, getJson, showError };
})();
