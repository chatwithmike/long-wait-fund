"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const web = path.join(__dirname, "..");

for (const [page, script] of [["index.html", "feed.js"], ["checkup.html", "checkup.js"]]) {
  test(`${page} has its banner, local files only and every id the scripts use`, () => {
    const html = fs.readFileSync(path.join(web, page), "utf8");
    assert.match(html, /Demo: simulated payments, sample data/);
    assert.doesNotMatch(html, /(src|href)="(https?:)?\/\//);
    const scripts = [...html.matchAll(/<script src="([^"]+)"/g)].map((m) => m[1]);
    assert.ok(scripts.includes(script));
    for (const file of scripts) {
      const code = fs.readFileSync(path.join(web, file), "utf8"); // throws if missing
      assert.doesNotMatch(code, /https?:\/\/|innerHTML/);
      for (const [, id] of code.matchAll(/getElementById\("([^"]+)"\)/g)) {
        assert.ok(html.includes(`id="${id}"`), `${file} needs #${id}`);
      }
    }
  });
}
