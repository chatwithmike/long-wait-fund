// Expected money per 1,000 monthly users. Sources and assumptions are listed on numbers.html.
(function (root) {
  "use strict";
  const DEFAULTS = {
    users: 1000,
    donorRate: 0.016, // charity website visitors who give (M+R Benchmarks 2026)
    monthlyShare: 0.27, // share of those who choose monthly (M+R: 27% of online revenue is monthly)
    monthlyGift: 15, oneOffGift: 20, // RM, assumed
    keptAfterYear: 0.71, // monthly donors still giving after 12 months (M+R 2026)
    plays: 6, pledge: 0.05, countedShare: 0.8, // games per user a month, RM per counted game: assumed
    checkupRate: 0.005, checkupPrice: 10, // assumed
    feeRate: 0.03, feeFixed: 1, // card fees, assumed
    hosting: 0,
  };

  // A quarter of the benchmark giving rate, no game sponsor, weaker loyalty and fewer check-ups.
  const CAUTIOUS = Object.assign({}, DEFAULTS, { donorRate: 0.004, pledge: 0, keptAfterYear: 0.5, checkupRate: 0.001 });

  // Month m of running with the same number of users each month; monthly donors build up and fall away.
  function month(input, m) {
    const v = Object.assign({}, DEFAULTS, input);
    const donors = v.users * v.donorRate;
    const joining = donors * v.monthlyShare;
    const keep = Math.pow(v.keptAfterYear, 1 / 12);
    const active = keep === 1 ? joining * m : joining * (1 - Math.pow(keep, m)) / (1 - keep);
    const oneOff = donors * (1 - v.monthlyShare);
    const checkups = v.users * v.checkupRate;
    const net = (count, amount) => count * Math.max(0, amount * (1 - v.feeRate) - v.feeFixed);
    const parts = {
      monthly: net(active, v.monthlyGift),
      oneOff: net(oneOff, v.oneOffGift),
      plays: v.users * v.plays * v.countedShare * v.pledge,
      checkups: net(checkups, v.checkupPrice),
    };
    const total = parts.monthly + parts.oneOff + parts.plays + parts.checkups - v.hosting;
    return { parts, active, total };
  }

  const api = { DEFAULTS, CAUTIOUS, month };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Income = api;
})(typeof self !== "undefined" ? self : this);
