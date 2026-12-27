// Shared by both pages: file loading, the simulated gift ledger and the checkout dialog.
(function () {
  "use strict";
  const KEY = "longwait.gifts.v1";
  let memory = [];

  const money = (value) => "$" + value.toFixed(2);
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

  // Real files win; otherwise the PLACEHOLDER set. Never mixes the two.
  // name: "model" (all listing facts) or "feed_model" (only facts a lister cannot worsen).
  async function loadModel(name) {
    let failure;
    for (const suffix of ["", "_PLACEHOLDER"]) {
      try {
        const [model, spec] = await Promise.all([
          getJson(`model/${name}${suffix}.json`), getJson(`model/feature_spec${suffix}.json`),
        ]);
        if (!Array.isArray(model.trees) || !model.features.every((f) => spec.features.includes(f))) {
          throw new Error("model and feature spec do not match");
        }
        if (model.placeholder) document.getElementById("placeholder-warning").hidden = false;
        return { model, spec, suffix };
      } catch (error) {
        failure = error;
      }
    }
    throw failure;
  }

  function showError(message) {
    const box = document.getElementById("error");
    box.textContent = message;
    box.hidden = false;
  }

  function gifts() {
    try {
      const stored = JSON.parse(localStorage.getItem(KEY) || "[]");
      return Array.isArray(stored) ? stored.filter((g) => g && Number.isFinite(g.amount)) : [];
    } catch (error) {
      return memory;
    }
  }

  function save(list) {
    memory = list;
    try {
      localStorage.setItem(KEY, JSON.stringify(list));
    } catch (error) {
      showError("This browser will not store data, so the simulated gifts last only until you leave the page.");
    }
  }

  const record = (gift) => save(gifts().concat(Object.assign({ at: new Date().toISOString() }, gift)));

  // Resolves with the amount on confirmation, or null if closed.
  function checkout({ title, amount, max, fixed }) {
    const dialog = document.getElementById("checkout");
    const input = dialog.querySelector("input");
    dialog.querySelector("h2").textContent = title;
    input.min = Math.min(1, amount).toFixed(2);
    input.max = (max || amount).toFixed(2);
    input.value = amount.toFixed(2);
    input.readOnly = Boolean(fixed);
    dialog.returnValue = "";
    dialog.showModal();
    return new Promise((resolve) => {
      dialog.addEventListener("close", () => {
        resolve(dialog.returnValue === "pay" ? Number(input.value) : null);
      }, { once: true });
    });
  }

  window.App = { money, percent, el, getJson, loadModel, showError, gifts, save, record, checkout };
})();
