"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { TEXT } = require("../i18n.js");
const Lessons = require("../lessons.js");
const Daily = require("../daily.js");

const web = path.join(__dirname, "..");
const read = (file) => fs.readFileSync(path.join(web, file), "utf8");

for (const page of ["index.html", "sponsor.html", "checkup.html", "numbers.html"]) {
  test(`${page} has its banner, local files only and every id and text its scripts use`, () => {
    const html = read(page);
    assert.match(html, /Demo: payments, sponsors and adoptions are simulated/);
    assert.doesNotMatch(html, /(src|href)="(https?:)?\/\//);
    const translated = html.includes('id="language"');
    for (const [, file] of html.matchAll(/<script src="([^"]+)"/g)) {
      const code = read(file); // throws if missing
      assert.doesNotMatch(code, /https?:\/\/|innerHTML/);
      for (const [, id] of code.matchAll(/getElementById\("([^"]+)"\)/g)) {
        if (id === "language" && file === "i18n.js") assert.ok(translated);
        else assert.ok(html.includes(`id="${id}"`), `${file} needs #${id}`);
      }
      for (const [, key] of code.matchAll(/\bt\("(\w+)"[,)]/g)) assert.ok(key in TEXT.en, `${file}: no text "${key}"`);
    }
    for (const [, key] of html.matchAll(/data-t="(\w+)"/g)) assert.ok(key in TEXT.en, key);
  });
}

test("both languages have the same texts with the same blanks", () => {
  const blanks = (s) => (s.match(/\{\w+\}/g) || []).sort().join();
  assert.deepEqual(Object.keys(TEXT.ms).sort(), Object.keys(TEXT.en).sort());
  for (const key of Object.keys(TEXT.en)) assert.equal(blanks(TEXT.ms[key]), blanks(TEXT.en[key]), key);
  assert.deepEqual(Object.keys(Lessons.WORDS.ms), Object.keys(Lessons.WORDS.en));
});

const noDemo = !fs.existsSync(path.join(web, "demo/rounds.json")) && "web/demo is not in this copy (see README)";
test("demo pets are complete, hold no IDs or descriptions, and have their photos", { skip: noDemo }, () => {
  const { rounds } = JSON.parse(read("demo/rounds.json"));
  const { pets } = JSON.parse(read("demo/waiting.json"));
  const lessons = JSON.parse(read("demo/lessons.json"));
  assert.ok(rounds.length >= Daily.PER_DAY * 10 && pets.length >= 12);
  const everyone = [...rounds.flatMap((r) => r.pets), ...pets];
  assert.equal(new Set(everyone.map((p) => p.photo)).size, everyone.length);
  for (const pet of everyone) {
    assert.ok(fs.existsSync(path.join(web, "demo/photos", pet.photo)), pet.photo);
    for (const key of ["PetID", "RescuerID", "Description"]) assert.ok(!(key in pet), key);
    assert.doesNotMatch(pet.name, /\d/);
  }
  for (const r of rounds) {
    assert.equal(r.pets[0].Type, r.pets[1].Type);
    assert.equal(r.speeds[r.waited], 4);
    assert.ok(r.speeds[1 - r.waited] <= 2 && (r.ai === 0 || r.ai === 1));
    assert.ok(r.why.every((f) => f in TEXT.en));
  }
  for (const words of Object.values(Lessons.WORDS)) for (const key of Object.keys(words)) assert.doesNotMatch(words[key](lessons[key]), /NaN|undefined/);
});
