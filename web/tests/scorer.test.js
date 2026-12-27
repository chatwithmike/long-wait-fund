"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const Scorer = require("../scorer.js");
const Advisor = require("../advisor.js");

const web = path.join(__dirname, "..");
const read = (file) => JSON.parse(fs.readFileSync(path.join(web, file), "utf8"));
// Same choice as app.js: real files win, otherwise PLACEHOLDER.
const suffix = fs.existsSync(path.join(web, "model/model.json")) ? "" : "_PLACEHOLDER";
const model = read(`model/model${suffix}.json`);
const feedModel = read(`model/feed_model${suffix}.json`);
const spec = read(`model/feature_spec${suffix}.json`);
const fixture = read(`tests/fixtures/predictions${suffix}.json`);

test("browser features match Python features", () => {
  assert.ok(fixture.rows.length >= 200);
  for (const row of fixture.rows) assert.deepStrictEqual(Scorer.featurize(row.profile, spec), row.features);
});

test("browser probabilities match LightGBM to within 1e-6", () => {
  for (const row of fixture.rows) {
    const probs = Scorer.predictProba(model, row.features);
    probs.forEach((p, i) => assert.ok(Math.abs(p - row.probs[i]) < 1e-6, `${p} vs ${row.probs[i]}`));
  }
});

test("the feed model matches LightGBM and ignores a stripped listing", () => {
  for (const row of fixture.rows) {
    const result = Scorer.score(feedModel, spec, row.profile);
    result.probs.forEach((p, i) => assert.ok(Math.abs(p - row.feed_probs[i]) < 1e-6));
    const stripped = Object.assign({}, row.profile, {
      PhotoAmt: 0, VideoAmt: 0, Fee: 3000, Name: "", Description: "", Vaccinated: 2, Dewormed: 2, Sterilized: 2 });
    assert.deepStrictEqual(Scorer.score(feedModel, spec, stripped).probs, result.probs);
  }
});

test("reasons are sorted, limited and never lengthen a typical listing", () => {
  assert.deepStrictEqual(Advisor.reasons(feedModel, spec, spec.defaults), []);
  for (const row of fixture.rows) {
    const list = Advisor.reasons(feedModel, spec, row.profile);
    assert.ok(list.length <= 2);
    list.forEach((r, i) => assert.ok(r.days >= 1 && (i === 0 || r.days <= list[i - 1].days)));
  }
});

test("missing values follow the split's rule", () => {
  const stump = (defaultLeft, missing) => ({ num_class: 2, trees: [[0, -1, 5, 0, defaultLeft, missing], 0] });
  const first = (m, value) => Scorer.predictProba(m, [value])[0];
  assert.ok(first(stump(1, 2), NaN) > 0.9); // NaN goes the default way (left)
  assert.ok(first(stump(1, 1), 0) > 0.9); // zero counts as missing
  assert.strictEqual(first(stump(1, 0), NaN), 0.5); // NaN treated as 0, which is > -1
});

test("empty and absurd form values are made safe", () => {
  const blank = Advisor.sanitize({}, spec);
  assert.strictEqual(blank.profile.Description, "");
  assert.strictEqual(blank.profile.Age, spec.defaults.Age);
  const wild = Advisor.sanitize(
    { Age: "-5", Fee: "1e99", PhotoAmt: "lots", Quantity: "0", Description: "x".repeat(20000) }, spec);
  assert.strictEqual(wild.profile.Age, 0);
  assert.strictEqual(wild.profile.Fee, 3000);
  assert.strictEqual(wild.profile.Quantity, 1);
  assert.strictEqual(wild.profile.PhotoAmt, spec.defaults.PhotoAmt);
  assert.strictEqual(wild.profile.Description.length, 8000);
  assert.ok(wild.notes.length >= 4);
  const result = Scorer.score(model, spec, wild.profile);
  assert.ok(Number.isFinite(result.days) && result.chance100 >= 0 && result.chance100 <= 1);
});

test("suggestions only change what the lister controls", () => {
  const allowed = new Set(["PhotoAmt", "description_length", "description_words", "Vaccinated", "Dewormed", "Fee"]);
  let found = 0;
  for (const row of fixture.rows) {
    const x = Scorer.featurize(row.profile, spec);
    for (const c of Advisor.candidates(row.profile, spec, x)) {
      for (const key of Object.keys(c.changes)) assert.ok(allowed.has(key), key);
      if ("Fee" in c.changes) assert.ok(c.changes.Fee < row.profile.Fee);
      if ("PhotoAmt" in c.changes) assert.ok(c.changes.PhotoAmt > row.profile.PhotoAmt);
    }
    const top = Advisor.suggest(model, spec, row.profile);
    found += top.length;
    assert.ok(top.length <= 3);
    assert.strictEqual(new Set(top.map((s) => s.family)).size, top.length);
    top.forEach((s) => assert.ok(s.chance100After <= s.chance100Before));
    top.forEach((s, i) => assert.ok(s.daysSaved >= 0.5 && (i === 0 || s.daysSaved <= top[i - 1].daysSaved)));
  }
  assert.ok(found > 0);
});
