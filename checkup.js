(function () {
  "use strict";
  const { money, percent, el } = window.App;
  const PRICE = 10;
  const form = document.getElementById("profile");
  const results = document.getElementById("results");
  const unlock = document.getElementById("unlock");
  const advice = document.getElementById("advice");
  let loaded = null;
  let current = null;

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

  const YES_NO = [[1, "Yes"], [2, "No"], [3, "Not sure"]];

  function options(name, list, selected) {
    const select = form.elements[name];
    select.replaceChildren(...list.map(([value, label]) => el("option", { value }, label)));
    if (selected !== undefined && list.some(([value]) => value === selected)) select.value = selected;
  }

  function fill(spec) {
    const d = spec.defaults;
    const colors = [[0, "None"], ...spec.colors];
    options("Type", [[1, "Dog"], [2, "Cat"]], d.Type);
    options("Breed1", spec.breeds[String(d.Type)], d.Breed1);
    options("Breed2", [[0, "None"], ...spec.breeds[String(d.Type)]], d.Breed2);
    options("Gender", [[1, "Male"], [2, "Female"], [3, "Mixed group"]], d.Gender);
    options("Color1", spec.colors, d.Color1);
    options("Color2", colors, d.Color2);
    options("Color3", colors, d.Color3);
    options("MaturitySize", [[0, "Not specified"], [1, "Small"], [2, "Medium"], [3, "Large"], [4, "Extra large"]], d.MaturitySize);
    options("FurLength", [[0, "Not specified"], [1, "Short"], [2, "Medium"], [3, "Long"]], d.FurLength);
    for (const name of ["Vaccinated", "Dewormed", "Sterilized"]) options(name, YES_NO, d[name]);
    options("Health", [[0, "Not specified"], [1, "Healthy"], [2, "Minor injury"], [3, "Serious injury"]], d.Health);
    options("State", spec.states, d.State);
  }

  function reset() {
    current = null;
    results.hidden = true;
    advice.replaceChildren();
  }

  form.elements.Type.addEventListener("change", () => {
    const list = loaded.spec.breeds[form.elements.Type.value];
    options("Breed1", list, loaded.spec.mixed_breed_code);
    options("Breed2", [[0, "None"], ...list], 0);
  });
  form.addEventListener("input", reset);

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!loaded) return;
    reset();
    const input = Object.fromEntries(new FormData(form));
    const { profile, notes } = Advisor.sanitize(input, loaded.spec);
    const result = Scorer.score(loaded.model, loaded.spec, profile);
    current = profile;
    document.getElementById("chance").textContent = percent(result.chance100);
    document.getElementById("days").textContent = Math.round(result.days);
    document.getElementById("notes").replaceChildren(...notes.map((n) => el("li", {}, n)));
    unlock.hidden = false;
    results.hidden = false;
    results.focus();
  });

  unlock.addEventListener("click", async () => {
    const profile = current;
    const paid = await checkout({ title: "Unlock the Check-up", amount: PRICE, fixed: true });
    if (paid === null || profile === null || profile !== current) return;
    unlock.hidden = true;
    const top = Advisor.suggest(loaded.model, loaded.spec, profile);
    const heading = el("h3", { tabindex: "-1" }, top.length ? "Changes that lower the predicted wait" : "No suggestions");
    const body = top.length
      ? el("ol", {}, ...top.map((s) => el("li", {},
        el("strong", {}, s.text), " ",
        `About ${Math.round(s.daysSaved) || "half a"} day(s) shorter; chance of waiting 100+ days ` +
        `${percent(s.chance100Before)} → ${percent(s.chance100After)}.`)))
      : el("p", {}, "None of the changes we test lowers the predicted wait by half a day or more for this profile.");
    advice.replaceChildren(heading, body,
      el("p", { class: "meta" }, `Each change is scored on its own, so the savings do not add up. They are patterns ` +
        `in past listings, not proof that the change causes faster adoption. Your simulated ${money(PRICE)} went to the waiting pets.`));
    heading.focus();
  });

  (async function () {
    try {
      loaded = await App.loadModel("model");
      fill(loaded.spec);
      form.querySelector("button[type=submit]").disabled = false;
    } catch (error) {
      console.error(error);
      App.showError("The model could not be loaded, so no prediction is possible. Serve this folder with a " +
        "local web server (see the README) and make sure pipeline/train.py has been run.");
    }
    document.getElementById("loading").hidden = true;
  })();
})();
