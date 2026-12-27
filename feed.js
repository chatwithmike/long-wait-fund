(function () {
  "use strict";
  const { money, percent, el } = window.App;
  const feed = document.getElementById("feed");
  const costInput = document.getElementById("daily-cost");
  let ranked = [];
  let dailyCost = 0.7;

  const cents = (value) => Math.round(value * 100) / 100;
  const careCost = (item) => cents(item.result.days * dailyCost * Math.max(1, item.animal.Quantity));
  const givenTo = (item) => cents(App.gifts().filter((g) => g.animal === item.key).reduce((s, g) => s + g.amount, 0));
  const stillNeeded = (item) => Math.max(0, cents(careCost(item) - givenTo(item)));

  function age(months) {
    if (months < 24) return `${months} month${months === 1 ? "" : "s"}`;
    return `${Math.floor(months / 12)} years`;
  }

  function card(item) {
    const { animal, result } = item;
    const name = animal.Name || "Not yet named";
    const kind = animal.Type === 1 ? "Dog" : "Cat";
    const group = animal.Quantity > 1 ? `, group of ${animal.Quantity}` : "";
    const cost = careCost(item);
    const given = givenTo(item);
    const needed = stillNeeded(item);
    const button = el("button", { type: "button" }, needed ? `Sponsor ${name}` : "Fully funded");
    button.disabled = !needed;
    const why = item.reasons.length
      ? "Main reasons, against a typical listing: " +
        item.reasons.map((r) => `${r.fact} (+${Math.round(r.days)} day${Math.round(r.days) === 1 ? "" : "s"})`).join(", ")
      : "No single fact stands out against a typical listing.";
    button.addEventListener("click", async () => {
      const amount = await App.checkout({ title: `Sponsor ${name}`, amount: needed });
      if (amount === null) return;
      // Another tab may have given since the dialog opened, so the cap is checked again here.
      const accepted = Math.min(amount, stillNeeded(item));
      if (!accepted) { render(); return; }
      App.record({ animal: item.key, amount: accepted });
      render();
      document.getElementById("announce").textContent = `Simulated gift of ${money(accepted)} for ${name} recorded.`;
    });
    return el("li", { class: "card" },
      el("h2", {}, name),
      el("p", { class: "meta" }, `${kind}, ${age(animal.Age)}${group}`),
      el("p", { class: "big" }, percent(result.chance100)),
      el("p", {}, "predicted chance of waiting 100+ days"),
      el("p", {}, `About ${Math.round(result.days)} days in care expected`),
      el("p", { class: "meta" }, why),
      el("p", { class: "cost" }, `Estimated care cost: ${money(cost)}`),
      el("p", { class: "meta" }, given
        ? `${money(given)} sponsored in this browser (simulated), ${money(needed)} still needed` : "No gifts yet"),
      button);
  }

  function render() {
    // Funded animals drop below the rest; the sort is stable, so the predicted order holds within each part.
    const funded = (item) => Number(stillNeeded(item) === 0);
    feed.replaceChildren(...ranked.slice().sort((a, b) => funded(a) - funded(b)).map(card));
    const total = App.gifts().reduce((s, g) => s + g.amount, 0);
    document.getElementById("total").textContent = money(total);
  }

  costInput.addEventListener("change", () => {
    const value = Number(costInput.value);
    if (costInput.value.trim() !== "" && Number.isFinite(value) && value >= 0 && value <= 100) dailyCost = value;
    costInput.value = dailyCost.toFixed(2);
    render();
  });
  document.getElementById("reset").addEventListener("click", () => { App.save([]); render(); });

  (async function () {
    try {
      const { model, spec, suffix } = await App.loadModel("feed_model");
      const demo = await App.getJson(`demo/animals${suffix}.json`);
      dailyCost = spec.daily_cost_usd;
      costInput.value = dailyCost.toFixed(2);
      ranked = demo.animals
        .map((animal) => ({ animal, key: animal.id + suffix, result: Scorer.score(model, spec, animal), reasons: Advisor.reasons(model, spec, animal) }))
        .sort((a, b) => b.result.days - a.result.days);
      render();
    } catch (error) {
      console.error(error);
      App.showError("The model or demo data could not be loaded. Serve this folder with a local web server " +
        "(see the README) and make sure pipeline/train.py has been run.");
    }
    document.getElementById("loading").hidden = true;
  })();
})();
