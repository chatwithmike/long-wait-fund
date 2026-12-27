(function () {
  "use strict";
  const { el, percent } = window.App;
  const { t } = window.I18n;
  const { rm, nameOf, describe, photo } = window.Shared;
  const list = document.getElementById("feed");
  const yours = document.getElementById("yours");
  const announce = document.getElementById("announce");
  let ranked = [];
  let spec = null;

  const update = (funds) => { const state = Shared.load(); state.funds = funds; Shared.store(state); };
  const find = (id) => ranked.find((p) => p.id === id);

  function say(text) { announce.textContent = text; }

  // Resolves with sen a month, or null.
  function checkout(pet, most) {
    const dialog = document.getElementById("checkout");
    dialog.querySelector("h2").textContent = t("checkout", { name: nameOf(pet) });
    const amounts = [1000, 1500, 3000].filter((a) => a <= most);
    if (!amounts.length) amounts.push(most);
    const chosen = amounts.includes(1500) ? 1500 : amounts[amounts.length - 1];
    dialog.querySelector(".choices").replaceChildren(...amounts.map((a) => {
      const input = el("input", { type: "radio", name: "monthly", value: a });
      input.checked = a === chosen;
      return el("label", {}, input, " " + rm(a));
    }));
    dialog.returnValue = "";
    dialog.showModal();
    return new Promise((resolve) => {
      dialog.addEventListener("close", () => {
        const picked = dialog.querySelector("input:checked");
        resolve(dialog.returnValue === "pay" && picked ? Number(picked.value) : null);
      }, { once: true });
    });
  }

  function card(pet, funds) {
    const needs = Funds.stillNeeds(funds, pet.id);
    const games = Funds.playsFor(funds, pet.id);
    const button = el("button", { type: "button" }, needs ? t("sponsor_name", { name: nameOf(pet) }) : t("funded"));
    button.disabled = !needs;
    button.addEventListener("click", async () => {
      const monthly = await checkout(pet, needs);
      if (monthly === null) return;
      // Reads the saved state again: another tab may have given while the dialog was open.
      const result = Funds.sponsor(Shared.load().funds, pet.id, monthly);
      update(result.state);
      render();
      if (result.amount) say(t("thanks", { name: nameOf(pet), amount: rm(result.amount) }));
    });
    const facts = pet.reasons.map((r) => t(({ "number of animals": "size" })[r.fact] || r.fact)).join(", ");
    return el("li", { class: "card", id: pet.id }, photo(pet, spec),
      el("h2", {}, pet.name || t("unnamed")), el("p", { class: "meta" }, describe(pet, spec)),
      el("p", { class: "chance" }, el("strong", {}, percent(pet.result.chance100)), " " + t("chance")),
      el("p", { class: "meta" }, facts ? t("why", { facts }) : t("why_none")),
      el("progress", { max: Funds.MONTHLY_NEED, value: Funds.monthlyFor(funds, pet.id), "aria-label": nameOf(pet) }),
      el("p", { class: "meta" }, t("need", { given: rm(Funds.monthlyFor(funds, pet.id)), need: rm(Funds.MONTHLY_NEED) })),
      ...(games ? [el("p", { class: "meta" }, t("from_games", { amount: rm(games) }))] : []), button);
  }

  function mine(s) {
    const pet = s.pet && find(s.pet);
    const helped = s.history.map((id) => find(id)).filter(Boolean).map(nameOf).join(", ");
    const stop = el("button", { type: "button", class: "secondary" }, t("stop"));
    stop.addEventListener("click", () => { update(Funds.cancel(Shared.load().funds, s.id)); render(); });
    const actions = [stop];
    if (pet) {
      const home = el("button", { type: "button" }, t("adopted_sim", { name: nameOf(pet) }));
      home.addEventListener("click", () => {
        const { state, moves } = Funds.adopt(Shared.load().funds, pet.id, ranked);
        update(state);
        render();
        const move = moves.find((m) => m.id === s.id);
        const to = move && move.to && find(move.to);
        say(to ? t("moved", { from: nameOf(pet), amount: rm(s.monthly), to: nameOf(to) }) : t("paused", { from: nameOf(pet) }));
      });
      actions.unshift(home);
    }
    return el("li", { class: "mine" }, ...(pet ? [photo(pet, spec)] : []), el("div", {},
      el("strong", {}, pet ? nameOf(pet) : t("paused_item")), " ", t("monthly", { amount: rm(s.monthly) }),
      ...(helped ? [el("p", { class: "meta" }, t("since", { names: helped }))] : []),
      el("div", { class: "actions" }, ...actions)));
  }

  function render() {
    const { funds } = Shared.load();
    const open = Funds.waiting(funds, ranked);
    const done = (p) => Number(Funds.stillNeeds(funds, p.id) === 0);
    list.replaceChildren(...open.slice().sort((a, b) => done(a) - done(b)).map((p) => card(p, funds)));
    yours.replaceChildren(...(funds.sponsorships.length
      ? [el("ul", { class: "plain" }, ...funds.sponsorships.map(mine))] : [el("p", { class: "meta" }, t("yours_none"))]));
  }

  document.getElementById("language").addEventListener("click", () => { I18n.toggle(); announce.textContent = ""; if (spec) render(); });
  document.getElementById("reset").addEventListener("click", () => {
    Shared.store({ funds: Funds.empty(), days: [] });
    announce.textContent = "";
    render();
  });

  (async function () {
    I18n.apply();
    try {
      const loaded = await App.loadModel("feed_model");
      spec = loaded.spec;
      ranked = Shared.rank((await App.getJson("demo/waiting.json")).pets, loaded.model, spec);
      render();
      const target = location.hash && document.getElementById(location.hash.slice(1));
      if (target) target.scrollIntoView({ block: "center" });
    } catch (error) {
      console.error(error);
      App.showError(t("load_error"));
    }
    document.getElementById("loading").hidden = true;
  })();
})();
