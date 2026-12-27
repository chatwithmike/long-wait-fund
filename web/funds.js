// Where the money goes: monthly sponsors, the play pledge, and moving support on after an adoption.
// No DOM access. Amounts are whole sen (RM 1 = 100 sen) so sums are exact.
(function (root) {
  "use strict";
  const DAILY_CARE = 300; // assumed care cost per animal per day, in sen
  const MONTHLY_NEED = DAILY_CARE * 30;
  const PLAY_VALUE = 5; // released by the demo sponsor for each counted game
  const empty = () => ({ sponsorships: [], adopted: [], plays: [], next: 1 });

  function clean(value) {
    const s = empty();
    if (!value || typeof value !== "object") return s;
    const list = (v) => (Array.isArray(v) ? v : []);
    s.sponsorships = list(value.sponsorships).filter((x) => x && Number.isInteger(x.monthly) && x.monthly > 0 && Number.isInteger(x.id));
    s.adopted = list(value.adopted).filter((x) => typeof x === "string");
    s.plays = list(value.plays).filter((x) => x && typeof x.day === "string" && typeof x.pet === "string");
    s.next = s.sponsorships.reduce((n, x) => Math.max(n, x.id + 1), 1);
    return s;
  }

  const monthlyFor = (state, pet) => state.sponsorships.filter((s) => s.pet === pet).reduce((t, s) => t + s.monthly, 0);
  const playsFor = (state, pet) => state.plays.filter((p) => p.pet === pet).length * PLAY_VALUE;
  const stillNeeds = (state, pet) => Math.max(0, MONTHLY_NEED - monthlyFor(state, pet));

  // ranked: pets in the model's order, likeliest to wait 100+ days first.
  const waiting = (state, ranked) => ranked.filter((p) => !state.adopted.includes(p.id));
  // Play money always goes here. The player cannot choose, so faking plays cannot help a chosen animal.
  const nextInLine = (state, ranked) => waiting(state, ranked).find((p) => stillNeeds(state, p.id) > 0) || null;

  function sponsor(state, pet, monthly) {
    const amount = Math.min(monthly, stillNeeds(state, pet));
    if (state.adopted.includes(pet) || !Number.isInteger(monthly) || amount <= 0) return { state, amount: 0 };
    const entry = { id: state.next, pet, monthly: amount, history: [] };
    return { state: Object.assign({}, state, { sponsorships: [...state.sponsorships, entry], next: state.next + 1 }), amount };
  }

  const cancel = (state, id) => Object.assign({}, state, { sponsorships: state.sponsorships.filter((s) => s.id !== id) });

  // Each sponsor moves to the next animal of the same kind that still needs the full amount;
  // failing that, any kind; failing that, the support pauses (pet: null) and nobody is charged.
  function adopt(state, pet, ranked) {
    if (state.adopted.includes(pet)) return { state, moves: [] };
    const kind = (ranked.find((p) => p.id === pet) || {}).Type;
    let after = Object.assign({}, state, { adopted: [...state.adopted, pet] });
    const moves = [];
    for (const s of state.sponsorships.filter((x) => x.pet === pet)) {
      const open = waiting(after, ranked).filter((p) => stillNeeds(after, p.id) >= s.monthly);
      const target = open.find((p) => p.Type === kind) || open[0] || null;
      const moved = Object.assign({}, s, { pet: target ? target.id : null, history: [...s.history, pet] });
      after = Object.assign({}, after, { sponsorships: after.sponsorships.map((x) => (x.id === s.id ? moved : x)) });
      moves.push({ id: s.id, from: pet, to: moved.pet });
    }
    return { state: after, moves };
  }

  const recordPlay = (state, day, pet) => (state.plays.some((p) => p.day === day) ? state
    : Object.assign({}, state, { plays: [...state.plays, { day, pet }] }));

  const api = { DAILY_CARE, MONTHLY_NEED, PLAY_VALUE, empty, clean, monthlyFor, playsFor, stillNeeds, waiting, nextInLine, sponsor, cancel, adopt, recordPlay };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Funds = api;
})(typeof self !== "undefined" ? self : this);
