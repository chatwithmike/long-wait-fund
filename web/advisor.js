// Input cleaning and "what could shorten the wait" search. No DOM access.
(function (root) {
  "use strict";
  const Scorer = typeof require === "function" ? require("./scorer.js") : root.Scorer;

  const LABELS = {
    Age: "Age", Quantity: "Number of animals", Fee: "Adoption fee",
    PhotoAmt: "Number of photos", VideoAmt: "Number of videos",
  };
  const MIN_DAYS_SAVED = 0.5;

  // Turns raw form values into a safe profile and says what had to be changed.
  function sanitize(input, spec) {
    const profile = Object.assign({}, spec.defaults);
    const notes = [];
    for (const key of Object.keys(spec.defaults)) {
      const raw = input[key];
      if (key === "Name" || key === "Description") {
        profile[key] = Scorer.cleanText(raw);
        continue;
      }
      const empty = raw === undefined || raw === null || String(raw).trim() === "";
      const value = Number(raw);
      if (empty || !Number.isFinite(value)) {
        if (LABELS[key]) notes.push(`${LABELS[key]} was empty, so we assumed ${spec.defaults[key]}.`);
        continue;
      }
      profile[key] = Math.round(value);
      const limit = spec.limits[key];
      if (limit) {
        const clamped = Math.min(limit[1], Math.max(limit[0], profile[key]));
        if (clamped !== profile[key]) notes.push(`${LABELS[key]} was out of range, so we used ${clamped}.`);
        profile[key] = clamped;
      }
    }
    const max = spec.limits.description_length;
    const characters = Array.from(profile.Description);
    if (characters.length > max) {
      profile.Description = characters.slice(0, max).join("");
      notes.push(`Description was cut to ${max} characters.`);
    }
    if (!profile.Description) notes.push("No description yet.");
    return { profile, notes };
  }

  // Only things the lister can really do. Facts about the animal are never changed.
  function candidates(profile, spec, x) {
    const at = (name) => spec.features.indexOf(name);
    const list = [];
    const add = (family, text, changes) => list.push({ family, text, changes });

    const photos = profile.PhotoAmt;
    for (const n of new Set([photos + 1, photos + 2, photos + 3, 5, 8])) {
      if (n > photos && n <= 10) add("photos", `Add clear photos: go from ${photos} to ${n}.`, { PhotoAmt: n });
    }
    const length = x[at("description_length")];
    for (const n of [200, 400, 700, 1000]) {
      if (n > length) {
        add("description", `Write a fuller description: about ${n} characters (now ${length}).`, {
          description_length: n,
          description_words: Math.max(x[at("description_words")], Math.round(n / 5.5)),
        });
      }
    }
    if (profile.Vaccinated !== 1) {
      add("vaccinated", "Get the pet vaccinated if it is not already, then list it as vaccinated.", { Vaccinated: 1 });
    }
    if (profile.Dewormed !== 1) {
      add("dewormed", "Deworm the pet if not already done, then list it as dewormed.", { Dewormed: 1 });
    }
    if (profile.Fee > 0) {
      for (const fee of new Set([0, Math.round(profile.Fee / 2)])) {
        if (fee < profile.Fee) {
          add("fee", fee === 0 ? "Waive the adoption fee." : `Lower the adoption fee to ${fee}.`, { Fee: fee });
        }
      }
    }
    return list;
  }

  function suggest(model, spec, profile, limit = 3) {
    const x = Scorer.featurize(profile, spec);
    const base = Scorer.scoreFeatures(model, spec, x);
    const best = new Map();
    for (const candidate of candidates(profile, spec, x)) {
      const changed = x.slice();
      for (const [name, value] of Object.entries(candidate.changes)) changed[spec.features.indexOf(name)] = value;
      const result = Scorer.scoreFeatures(model, spec, changed);
      const saved = base.days - result.days;
      const current = best.get(candidate.family);
      // Never offer a change that shortens the average but raises the 100+ day risk.
      if (saved >= MIN_DAYS_SAVED && result.chance100 <= base.chance100 && (!current || saved > current.daysSaved)) {
        best.set(candidate.family, Object.assign({
          daysSaved: saved, chance100Before: base.chance100, chance100After: result.chance100,
        }, candidate));
      }
    }
    return [...best.values()].sort((a, b) => b.daysSaved - a.daysSaved).slice(0, limit);
  }

  const FACTS = [
    ["age", ["Age"]], ["breed", ["Breed1", "Breed2"]], ["size", ["MaturitySize"]],
    ["coat", ["Color1", "Color2", "Color3", "FurLength"]], ["sex", ["Gender"]],
    ["number of animals", ["Quantity"]], ["health", ["Health"]], ["location", ["State"]],
  ];

  // Facts that lengthen the predicted wait most, each swapped alone for a typical listing's value.
  function reasons(model, spec, profile, limit = 2) {
    const days = Scorer.score(model, spec, profile).days;
    return FACTS.map(([fact, keys]) => {
      const typical = Object.assign({}, profile);
      for (const key of keys) typical[key] = spec.defaults[key];
      return { fact, days: days - Scorer.score(model, spec, typical).days };
    }).filter((r) => r.days >= 1).sort((a, b) => b.days - a.days).slice(0, limit);
  }

  const api = { sanitize, candidates, suggest, reasons };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Advisor = api;
})(typeof self !== "undefined" ? self : this);
