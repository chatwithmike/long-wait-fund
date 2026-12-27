(function () {
  "use strict";
  const { el, percent } = window.App;
  const { t } = window.I18n;
  const { rm, nameOf, describe, photo } = window.Shared;
  const stage = document.getElementById("stage");
  const announce = document.getElementById("announce");
  const today = Daily.today();
  const challenge = Daily.readChallenge(location.search);
  let data = null;
  let game = null;
  let view = () => {};

  function start(day, beat) {
    const rounds = Daily.roundsFor(day, data.rounds.length).map((i) => data.rounds[i]);
    game = { day, beat, rounds, picks: [], times: [], trusted: true, at: 0, lessons: [], shown: 0, settled: null };
    show(playing);
  }
  function show(next) { view = next; next(); }

  const heading = (level, text) => el(level, { tabindex: "-1" }, text);
  function render(...nodes) {
    stage.replaceChildren(...nodes);
    const first = stage.querySelector("[tabindex='-1']");
    if (first && game && (game.at || game.picks.length)) first.focus({ preventScroll: true });
    if (game && (game.at || game.picks.length)) stage.scrollIntoView({ block: "start" });
  }

  function dots() {
    return el("ol", { class: "dots", "aria-hidden": "true" }, ...game.rounds.map((r, i) =>
      el("li", { class: i < game.picks.length ? (game.picks[i] === r.waited ? "hit" : "miss") : i === game.at ? "now" : "" })));
  }

  function playing() {
    const round = game.rounds[game.at];
    const cards = round.pets.map((pet, i) => {
      const button = el("button", { type: "button", class: "pet", "aria-label": t("pick", { name: pet.name || t("them") }) + ". " + describe(pet, data.spec) },
        photo(pet, data.spec), el("strong", {}, pet.name || t("unnamed")), el("span", {}, describe(pet, data.spec)));
      button.addEventListener("click", (event) => {
        if (game.picks.length > game.at) return;
        game.picks.push(i);
        game.times.push(Math.round(performance.now() - game.shown));
        game.trusted = game.trusted && event.isTrusted;
        show(revealed);
      });
      return button;
    });
    const intro = [];
    if (game.at === 0) {
      if (game.beat !== null) intro.push(el("p", { class: "note" }, t("challenge_intro", { n: game.beat })));
      else if (game.day !== today) intro.push(el("p", { class: "note" }, t("earlier", { day: Daily.dayNumber(game.day) })));
    }
    render(...intro, el("div", { class: "bar" }, heading("h2", t("round", { n: game.at + 1 })), dots()),
      el("div", { class: "pair" }, ...cards));
    game.shown = performance.now(); // a language switch restarts the clock, which only ever makes a time shorter
  }

  function revealed() {
    const round = game.rounds[game.at];
    const mine = game.picks[game.at];
    const right = mine === round.waited;
    if (!game.lessons[game.at]) game.lessons[game.at] = Lessons.pick(round.pets[0].Type, game.lessons);
    const cards = round.pets.map((pet, i) => el("div", { class: "pet " + (i === round.waited ? "waited" : "home") },
      photo(pet, data.spec),
      el("strong", {}, pet.name || t("unnamed")), el("span", {}, describe(pet, data.spec)),
      el("span", { class: "fate" }, i === round.waited ? t("still") : t("speed" + round.speeds[i])),
      el("span", { class: "tags" },
        ...(i === mine ? [el("span", { class: "tag you" }, t("your_pick"))] : []),
        ...(i === round.ai ? [el("span", { class: "tag ai" }, t("ai_pick"))] : []))));
    const aiRight = round.ai === round.waited;
    const verdict = aiRight ? t("ai_right") : right ? t("ai_wrong_only") : t("ai_wrong");
    const why = round.why.length ? t("ai_why", { facts: round.why.map((f) => t(f)).join(", ") }) : t("ai_close");
    const next = el("button", { type: "button" }, t(game.at < 4 ? "next" : "finish"));
    next.addEventListener("click", () => {
      if (game.at < 4) { game.at += 1; show(playing); } else { settle(); show(finished); }
    });
    render(el("div", { class: "bar" }, heading("h2", t(right ? "right" : "wrong")), dots()),
      el("div", { class: "pair" }, ...cards),
      el("p", {}, verdict + " " + why),
      el("p", { class: "fact" }, el("strong", {}, t("did_you_know") + " "), Lessons.say(I18n.lang, game.lessons[game.at], data.lessons)),
      next);
    const waited = round.pets[round.waited];
    announce.textContent = `${t(right ? "right" : "wrong")} ${waited.name || describe(waited, data.spec)}: ${t("still")}`;
  }

  function settle() {
    if (game.settled) return;
    const state = Shared.load();
    const failed = Daily.checkPlay({ day: game.day, picks: game.picks, times: game.times, trusted: game.trusted },
      { today, playedToday: state.funds.plays.some((p) => p.day === today) || state.days.includes(today) });
    const pet = Funds.nextInLine(state.funds, data.waiting);
    if (!failed.length && pet) state.funds = Funds.recordPlay(state.funds, today, pet.id);
    if (game.day === today && !state.days.includes(today)) state.days.push(today);
    Shared.store(state);
    game.settled = { failed, pet };
  }

  async function share(points, ai, status) {
    const link = new URL(Daily.challengeQuery(game.day, points), location.origin + location.pathname).href;
    const text = t("share_text", { day: Daily.dayNumber(game.day), n: points, ai });
    if (navigator.share) {
      try { await navigator.share({ text, url: link }); return; } catch (error) { if (error.name === "AbortError") return; }
    }
    try {
      await navigator.clipboard.writeText(text + " " + link);
      status.textContent = t("copied");
    } catch (error) {
      status.textContent = t("copy_failed") + " " + link;
    }
  }

  function finished() {
    const points = Daily.score(game.rounds, game.picks);
    const ai = Daily.score(game.rounds, game.rounds.map((r) => r.ai));
    const { failed, pet } = game.settled;
    const parts = [heading("h2", t("result", { you: points, ai })), dots(),
      el("p", {}, t(points > ai ? "result_win" : points === ai ? "result_tie" : "result_lose"))];
    if (game.beat !== null) {
      parts.push(el("p", { class: "note" }, t("beat", { n: game.beat, verdict: t(points > game.beat ? "beat_yes" : points === game.beat ? "beat_tie" : "beat_no") })));
    }
    if (!failed.length && pet) {
      parts.push(el("section", { class: "panel" }, el("h3", {}, t("unlocked", { amount: rm(Funds.PLAY_VALUE), name: nameOf(pet) })), el("p", {}, t("unlocked_text"))));
    } else if (failed.length) {
      const why = failed.includes("not-today") ? "why_old" : failed.includes("repeat") ? "why_repeat" : "why_other";
      parts.push(el("section", { class: "panel" }, el("h3", {}, t("not_counted")), el("p", {}, t(why))));
    }
    if (pet) {
      const link = el("a", { class: "button", href: "sponsor.html#" + pet.id }, t("sponsor_name", { name: nameOf(pet) }));
      parts.push(el("section", { class: "panel ask" }, photo(pet, data.spec), el("div", {},
        el("h3", {}, t("waiting_now", { name: nameOf(pet) })),
        el("p", {}, t("waiting_text", { name: nameOf(pet), chance: percent(pet.result.chance100) })),
        link, " ", el("a", { href: "sponsor.html" }, t("see_all")))));
    }
    const status = el("p", { class: "meta", role: "status" });
    const button = el("button", { type: "button", class: "secondary" }, t("share"));
    button.addEventListener("click", () => share(points, ai, status));
    const days = Daily.streak(Shared.load().days, today);
    parts.push(el("div", { class: "actions" }, button, ...earlier()), status);
    if (days > 1) parts.push(el("p", { class: "meta" }, t("streak", { n: days })));
    render(...parts);
  }

  function earlier() {
    const day = Daily.addDays(game ? game.day : today, -1);
    if (Daily.dayNumber(day) < 1) return [];
    const button = el("button", { type: "button", class: "secondary" }, t("again"));
    button.addEventListener("click", () => start(day, null));
    return [button];
  }

  document.getElementById("language").addEventListener("click", () => { I18n.toggle(); view(); });

  (async function () {
    I18n.apply();
    try {
      const { model, spec } = await App.loadModel("feed_model");
      const [rounds, waiting, lessons] = await Promise.all(["rounds", "waiting", "lessons"].map((n) => App.getJson(`demo/${n}.json`)));
      data = { rounds: rounds.rounds, lessons, spec, waiting: Shared.rank(waiting.pets, model, spec) };
      if (challenge) start(challenge.day, challenge.beat);
      else if (Shared.load().days.includes(today)) {
        show(() => render(el("p", { class: "note" }, t("played")), el("div", { class: "actions" }, ...earlier(),
          el("a", { class: "button", href: "sponsor.html" }, t("see_all")))));
      } else start(today, null);
    } catch (error) {
      console.error(error);
      App.showError(t("load_error"));
    }
    document.getElementById("loading").hidden = true;
  })();
})();
