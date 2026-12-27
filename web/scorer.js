// Evaluates the exported tree model. Mirrors pipeline/features.py and pipeline/export.py.
(function (root) {
  "use strict";
  const SPACE = /^[ \t\n\r\f\v]+|[ \t\n\r\f\v]+$/g;
  const NO_NAME = /no[ \t-]?name|unnamed|not (yet )?named|^none$/i;

  const cleanText = (value) => (typeof value === "string" ? value.replace(SPACE, "") : "");
  const wordCount = (text) => text.split(/[ \t\n\r\f\v]+/).filter(Boolean).length;

  function featurize(profile, spec, features = spec.features) {
    const name = cleanText(profile.Name);
    const description = cleanText(profile.Description);
    const number = (key) => {
      const value = Number(profile[key]);
      return Number.isFinite(value) ? value : 0;
    };
    const derived = {
      is_mixed: number("Breed1") === spec.mixed_breed_code || number("Breed2") !== 0 ? 1 : 0,
      has_name: name && !NO_NAME.test(name) ? 1 : 0,
      description_length: Array.from(description).length,
      description_words: wordCount(description),
    };
    return features.map((f) => (f in derived ? derived[f] : number(f)));
  }

  function leaf(node, x) {
    while (Array.isArray(node)) {
      const [feature, threshold, left, right, defaultLeft, missing] = node;
      let value = x[feature];
      if (Number.isNaN(value) && missing !== 2) value = 0;
      if ((missing === 1 && Math.abs(value) <= 1e-35) || (missing === 2 && Number.isNaN(value))) {
        node = defaultLeft ? left : right;
      } else {
        node = value <= threshold ? left : right;
      }
    }
    return node;
  }

  function predictProba(model, x) {
    const raw = new Array(model.num_class).fill(0);
    model.trees.forEach((tree, i) => { raw[i % model.num_class] += leaf(tree, x); });
    const top = Math.max(...raw);
    const exp = raw.map((v) => Math.exp(v - top));
    const total = exp.reduce((a, b) => a + b, 0);
    return exp.map((v) => v / total);
  }

  function scoreFeatures(model, spec, x) {
    const probs = predictProba(model, x);
    return {
      probs,
      chance100: probs[4],
      days: probs.reduce((sum, p, i) => sum + p * spec.class_days[i], 0),
    };
  }

  const score = (model, spec, profile) => scoreFeatures(model, spec, featurize(profile, spec, model.features));

  // Most likely to wait 100+ days first: the same score the published accuracy figures use.
  const byChance = (a, b) => b.result.chance100 - a.result.chance100 || (a.id < b.id ? -1 : 1);

  const api = { byChance, cleanText, wordCount, featurize, predictProba, scoreFeatures, score };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Scorer = api;
})(typeof self !== "undefined" ? self : this);
