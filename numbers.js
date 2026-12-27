(function () {
  "use strict";
  const { el } = window.App;
  const form = document.getElementById("assumptions");
  const FIELDS = [
    ["users", "Monthly users", 1, 0, 1000000, 100], ["donorRate", "Users who give (%)", 100, 0, 100, 0.1],
    ["monthlyShare", "Of those, give monthly (%)", 100, 0, 100, 1], ["keptAfterYear", "Monthly donors left after a year (%)", 100, 1, 100, 1],
    ["monthlyGift", "Monthly gift (RM)", 1, 0, 1000, 1], ["oneOffGift", "One-off gift (RM)", 1, 0, 1000, 1],
    ["plays", "Games per user a month", 1, 0, 31, 1], ["pledge", "Sponsor pays per counted game (RM)", 1, 0, 10, 0.01],
    ["checkupRate", "Users who buy a check-up (%)", 100, 0, 100, 0.1], ["hosting", "Hosting a month (RM)", 1, 0, 10000, 1],
  ];
  const rm = (v) => "RM" + Math.round(v).toLocaleString("en-MY");

  function read() {
    const input = {};
    for (const [key, , scale, min, max] of FIELDS) {
      const raw = form.elements[key].value.trim();
      const value = Number(raw);
      input[key] = raw === "" || !Number.isFinite(value) ? Income.DEFAULTS[key] : Math.min(max, Math.max(min, value)) / scale;
    }
    return input;
  }
  function render() {
    const input = read();
    const [first, last] = [Income.month(input, 1), Income.month(input, 12)];
    const row = (label, key) => el("tr", {}, el("th", { scope: "row" }, label), el("td", {}, rm(first.parts[key])), el("td", {}, rm(last.parts[key])));
    document.getElementById("rows").replaceChildren(row("Monthly sponsors", "monthly"), row("One-off gifts", "oneOff"),
      row("Sponsored games", "plays"), row("Paid check-ups", "checkups"),
      el("tr", {}, el("th", { scope: "row" }, "To the animals"), el("td", {}, el("strong", {}, rm(first.total))), el("td", {}, el("strong", {}, rm(last.total)))));
  }
  function fill(values) {
    for (const [key, , scale] of FIELDS) form.elements[key].value = String(Math.round(values[key] * scale * 1000) / 1000);
    render();
  }
  form.querySelector(".grid").append(...FIELDS.map(([key, label, , min, max, step]) => el("div", {},
    el("label", { for: "f-" + key }, label), el("input", { id: "f-" + key, name: key, type: "number", min, max, step, inputmode: "decimal" }))));
  form.addEventListener("input", render);
  form.addEventListener("submit", (event) => event.preventDefault());
  document.getElementById("cautious").addEventListener("click", () => fill(Income.CAUTIOUS));
  document.getElementById("benchmark").addEventListener("click", () => fill(Income.DEFAULTS));
  fill(Income.CAUTIOUS);
})();
