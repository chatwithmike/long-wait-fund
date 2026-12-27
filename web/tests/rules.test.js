"use strict";
const test = require("node:test");
const assert = require("node:assert");
const Daily = require("../daily.js");
const Funds = require("../funds.js");
const Income = require("../income.js");

test("every pair is used once before any repeats, and a day is always the same", () => {
  const seen = [];
  for (let i = 0; i < 14; i++) seen.push(...Daily.roundsFor(Daily.addDays("2026-12-01", i), 70));
  assert.equal(new Set(seen).size, 70);
  assert.deepEqual(Daily.roundsFor("2027-02-14", 70), Daily.roundsFor("2027-02-14", 70));
  assert.equal(new Set(Daily.roundsFor("2026-11-20", 70)).size, 5); // before launch still works
});

test("the day changes at midnight in Malaysia", () => {
  assert.equal(Daily.today(Date.UTC(2027, 0, 1, 15, 59)), "2027-01-01");
  assert.equal(Daily.today(Date.UTC(2027, 0, 1, 16, 0)), "2027-01-02");
});

const human = { day: "2027-01-05", picks: [0, 1, 1, 0, 1], times: [2400, 5100, 1800, 3300, 2900], trusted: true };
const context = { today: "2027-01-05", playedToday: false };
test("an ordinary game counts; bots, repeats and old days do not", () => {
  assert.deepEqual(Daily.checkPlay(human, context), []);
  assert.deepEqual(Daily.checkPlay(human, { today: "2027-01-05", playedToday: true }), ["repeat"]);
  assert.deepEqual(Daily.checkPlay({ ...human, day: "2027-01-04" }, context), ["not-today"]);
  assert.deepEqual(Daily.checkPlay({ ...human, trusted: false }, context), ["scripted"]);
  assert.ok(Daily.checkPlay({ ...human, times: [50, 40, 60, 45, 30] }, context).includes("too-fast"));
  assert.deepEqual(Daily.checkPlay({ ...human, times: [2000, 2000, 2001, 2000, 1999] }, context), ["too-regular"]);
  assert.ok(Daily.checkPlay({ ...human, times: [], picks: [] }, context).includes("incomplete"));
  assert.ok(Daily.checkPlay({ ...human, times: [NaN, 1, 1, 1, 1] }, context).includes("too-fast"));
});

test("challenge links reject bad days, future days and bad scores", () => {
  const now = Date.UTC(2027, 0, 5);
  assert.deepEqual(Daily.readChallenge("?day=2027-01-03&beat=4", now), { day: "2027-01-03", beat: 4 });
  assert.equal(Daily.readChallenge("?day=2027-01-03&beat=99", now).beat, null);
  for (const bad of ["", "?day=2027-02-31&beat=3", "?day=2028-01-01&beat=3", "?day=<b>&beat=3", "?day=2020-01-01&beat=2"]) {
    assert.equal(Daily.readChallenge(bad, now), null, bad);
  }
});

test("a streak survives until the day is over", () => {
  assert.equal(Daily.streak(["2027-01-03", "2027-01-04"], "2027-01-05"), 2);
  assert.equal(Daily.streak(["2027-01-03", "2027-01-04", "2027-01-05"], "2027-01-05"), 3);
  assert.equal(Daily.streak(["2027-01-03"], "2027-01-05"), 0);
});

const ranked = [{ id: "a", Type: 1 }, { id: "b", Type: 2 }, { id: "c", Type: 1 }];
test("support is capped at the need and moves on after an adoption", () => {
  let { state, amount } = Funds.sponsor(Funds.empty(), "a", 1500);
  assert.equal(amount, 1500);
  ({ state, amount } = Funds.sponsor(state, "a", 100000));
  assert.equal(amount, Funds.MONTHLY_NEED - 1500);
  assert.equal(Funds.sponsor(state, "a", 1000).amount, 0);
  assert.equal(Funds.nextInLine(state, ranked).id, "b");
  const before = state.sponsorships.reduce((t, s) => t + s.monthly, 0);
  const result = Funds.adopt(state, "a", ranked);
  assert.deepEqual(result.moves.map((m) => m.to), ["c", "c"]); // same kind first
  assert.equal(result.state.sponsorships.reduce((t, s) => t + s.monthly, 0), before);
  assert.equal(Funds.adopt(result.state, "a", ranked).moves.length, 0);
});

test("game money is shown on the pet that received it", () => {
  const state = Funds.recordPlay(Funds.recordPlay(Funds.empty(), "2027-01-04", "a"), "2027-01-05", "a");
  assert.equal(Funds.playsFor(state, "a"), 2 * Funds.PLAY_VALUE);
  assert.equal(Funds.playsFor(state, "b"), 0);
});

test("pets are ordered by the chance shown on the page, then by id", () => {
  const pet = (id, chance100, days) => ({ id, result: { chance100, days } });
  const order = [pet("c", 0.4, 90), pet("b", 0.5, 10), pet("a", 0.4, 20)].sort(require("../scorer.js").byChance);
  assert.deepEqual(order.map((p) => p.id), ["b", "a", "c"]);
});

test("with nobody left to help, support pauses", () => {
  const one = [{ id: "a", Type: 1 }];
  const { state } = Funds.sponsor(Funds.empty(), "a", 1500);
  const after = Funds.adopt(state, "a", one).state;
  assert.equal(after.sponsorships[0].pet, null);
  assert.equal(Funds.nextInLine(after, one), null);
});

test("damaged saved data is dropped, not trusted", () => {
  assert.deepEqual(Funds.clean("junk"), Funds.empty());
  const s = Funds.clean({ sponsorships: [{ id: 4, pet: "a", monthly: 1500, history: [] }, { monthly: "x" }], adopted: [3], plays: null });
  assert.equal(s.sponsorships.length, 1);
  assert.equal(s.next, 5);
});

test("one play a day is recorded", () => {
  const once = Funds.recordPlay(Funds.empty(), "2027-01-05", "a");
  assert.equal(Funds.recordPlay(once, "2027-01-05", "b").plays.length, 1);
});

test("income: monthly support builds up and never exceeds what donors pay", () => {
  const first = Income.month({}, 1);
  const twelfth = Income.month({}, 12);
  assert.ok(Math.abs(first.active - 4.32) < 1e-9);
  assert.ok(twelfth.active > first.active * 9 && twelfth.active < first.active * 12);
  assert.ok(twelfth.total > first.total);
  assert.equal(Income.month({ users: 0 }, 12).total, 0);
});
