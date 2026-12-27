// Loads a model with its feature list.
(function () {
  "use strict";
  const { getJson } = window.App;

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

  window.App.loadModel = loadModel;
})();
