// Shared by the game and the sponsor page: saved demo state, pet descriptions and ranking.
(function () {
  "use strict";
  const { el } = window.App;
  const { t } = window.I18n;
  const KEY = "overlooked.v1";
  let memory = null;

  function load() {
    let saved = memory;
    try { saved = JSON.parse(localStorage.getItem(KEY) || "null") || memory; } catch (error) { /* use memory */ }
    const value = saved && typeof saved === "object" ? saved : {};
    return {
      funds: Funds.clean(value.funds),
      days: Array.isArray(value.days) ? value.days.filter(Daily.validDay) : [],
    };
  }
  function store(state) {
    memory = state;
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (error) { /* lasts for this page only */ }
  }

  const rm = (sen) => "RM" + (sen % 100 ? (sen / 100).toFixed(2) : String(sen / 100));
  const nameOf = (pet) => pet.name || t("them");
  function age(months) {
    if (months < 24) return t(months === 1 ? "month" : "months", { n: months });
    return t("years", { n: Math.floor(months / 12) });
  }
  function describe(pet, spec) {
    const label = (list, code) => (list.find(([c]) => c === code) || [0, ""])[1];
    const breed = label(spec.breeds[String(pet.Type)], pet.Breed1);
    return [t(pet.Type === 1 ? "dog" : "cat"), breed, t(pet.Gender === 1 ? "male" : "female"), age(pet.Age)].filter(Boolean).join(", ");
  }
  function photo(pet, spec) {
    return el("img", { src: "demo/photos/" + pet.photo, alt: describe(pet, spec), width: 480, height: 480, decoding: "async" });
  }

  // Ranks the pets waiting now with the cheat-resistant model, scored live in this browser.
  function rank(pets, model, spec) {
    return pets.map((pet) => Object.assign({}, pet, {
      result: Scorer.score(model, spec, pet), reasons: Advisor.reasons(model, spec, pet),
    })).sort(Scorer.byChance);
  }

  window.Shared = { load, store, rm, nameOf, describe, photo, rank };
})();
