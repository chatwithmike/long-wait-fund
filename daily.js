// The daily game's rules, with no DOM access so a server or a test can run exactly the same code.
(function (root) {
  "use strict";
  const PER_DAY = 5;
  const DAY = 86400000;
  const LAUNCH = Date.UTC(2026, 11, 1);

  // Malaysian calendar day (UTC+8), so everyone plays the same five pairs.
  const today = (now) => new Date((now === undefined ? Date.now() : now) + 8 * 3600000).toISOString().slice(0, 10);
  const validDay = (text) => /^\d{4}-\d{2}-\d{2}$/.test(text || "") && !Number.isNaN(Date.parse(text)) &&
    new Date(Date.parse(text)).toISOString().slice(0, 10) === text;
  const dayNumber = (day) => Math.round((Date.parse(day) - LAUNCH) / DAY) + 1;
  const addDays = (day, n) => new Date(Date.parse(day) + n * DAY).toISOString().slice(0, 10);

  function random(seed) { // mulberry32
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // Works through the whole pool before any pair repeats, in a new order each time round.
  function roundsFor(day, poolSize) {
    const perCycle = Math.floor(poolSize / PER_DAY);
    if (perCycle < 1) throw new Error("not enough rounds");
    const n = dayNumber(day) - 1;
    const cycle = Math.floor(n / perCycle);
    const order = Array.from({ length: poolSize }, (_, i) => i);
    const next = random(cycle + 7919);
    for (let i = order.length - 1; i > 0; i--) {
      const j = Math.floor(next() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
    const start = (n - cycle * perCycle) * PER_DAY;
    return order.slice(start, start + PER_DAY);
  }

  const score = (rounds, picks) => rounds.reduce((s, r, i) => s + (picks[i] === r.waited ? 1 : 0), 0);

  // Does a finished game release sponsor money? Returns the reasons it does not.
  // The browser runs this for the demo; a live version must run it on a server.
  const RULES = { fastest: 250, median: 500, spread: 0.06 };
  function checkPlay(play, context) {
    const failed = [];
    const times = play.times || [];
    if (play.day !== context.today) failed.push("not-today");
    if (context.playedToday) failed.push("repeat");
    if (play.picks.length !== PER_DAY || times.length !== PER_DAY || !play.picks.every((p) => p === 0 || p === 1)) failed.push("incomplete");
    if (!play.trusted) failed.push("scripted");
    const sorted = times.slice().sort((a, b) => a - b);
    const mean = times.reduce((a, b) => a + b, 0) / (times.length || 1);
    const spread = Math.sqrt(times.reduce((a, t) => a + (t - mean) ** 2, 0) / (times.length || 1)) / (mean || 1);
    if (!(sorted[0] >= RULES.fastest) || !(sorted[Math.floor(sorted.length / 2)] >= RULES.median)) failed.push("too-fast");
    if (times.length > 1 && spread < RULES.spread) failed.push("too-regular");
    return failed;
  }

  // A challenge link carries a day and a score, never a name.
  const challengeQuery = (day, points) => `?day=${day}&beat=${points}`;
  function readChallenge(query, now) {
    const params = new URLSearchParams(query);
    const day = params.get("day");
    const beat = params.get("beat");
    if (!validDay(day) || day > today(now) || dayNumber(day) < 1) return null;
    return { day, beat: /^[0-5]$/.test(beat || "") ? Number(beat) : null };
  }

  function streak(days, day) {
    const played = new Set(days);
    let count = 0;
    let at = played.has(day) ? day : addDays(day, -1);
    while (played.has(at)) { count += 1; at = addDays(at, -1); }
    return count;
  }

  const api = { PER_DAY, today, validDay, dayNumber, addDays, roundsFor, score, checkPlay, challengeQuery, readChallenge, streak };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Daily = api;
})(typeof self !== "undefined" ? self : this);
