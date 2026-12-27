// One true fact per round, worded from the measured shares in demo/lessons.json.
(function (root) {
  "use strict";
  const p = (x) => Math.round(x.share * 100) + "%";
  const WORDS = {
    en: {
      dog_age: (d) => `${p(d.a)} of dogs aged 4 months to 4 years were still waiting after 100 days. For puppies up to 3 months it was ${p(d.b)}.`,
      cat_age: (d) => `${p(d.a)} of cats aged 4 months to 4 years were still waiting after 100 days. For kittens up to 3 months it was ${p(d.b)}.`,
      dog_mixed: (d) => `${p(d.a)} of mixed-breed dogs were still waiting after 100 days, against ${p(d.b)} of dogs listed as one breed.`,
      dog_black: (d) => `Many people believe black dogs wait longest. Here they did not: ${p(d.a)} were still waiting after 100 days, against ${p(d.b)} of other dogs.`,
      cat_black: (d) => `${p(d.a)} of black cats were still waiting after 100 days, against ${p(d.b)} of other cats.`,
      fur: (d) => `${p(d.a)} of short-haired pets were still waiting after 100 days, against ${p(d.b)} of long-haired ones.`,
      one_photo: (d) => `${p(d.a)} of pets with one photo were still waiting after 100 days. With five or more photos it was ${p(d.b)}.`,
    },
    ms: {
      dog_age: (d) => `${p(d.a)} anjing berumur 4 bulan hingga 4 tahun masih menunggu selepas 100 hari. Bagi anak anjing hingga 3 bulan, hanya ${p(d.b)}.`,
      cat_age: (d) => `${p(d.a)} kucing berumur 4 bulan hingga 4 tahun masih menunggu selepas 100 hari. Bagi anak kucing hingga 3 bulan, hanya ${p(d.b)}.`,
      dog_mixed: (d) => `${p(d.a)} anjing kacukan masih menunggu selepas 100 hari, berbanding ${p(d.b)} anjing yang disenaraikan sebagai satu baka.`,
      dog_black: (d) => `Ramai percaya anjing hitam menunggu paling lama. Di sini tidak: ${p(d.a)} masih menunggu selepas 100 hari, berbanding ${p(d.b)} anjing lain.`,
      cat_black: (d) => `${p(d.a)} kucing hitam masih menunggu selepas 100 hari, berbanding ${p(d.b)} kucing lain.`,
      fur: (d) => `${p(d.a)} haiwan berbulu pendek masih menunggu selepas 100 hari, berbanding ${p(d.b)} yang berbulu panjang.`,
      one_photo: (d) => `${p(d.a)} haiwan dengan satu foto masih menunggu selepas 100 hari. Dengan lima foto atau lebih, ${p(d.b)}.`,
    },
  };
  const FOR = { 1: ["dog_age", "dog_mixed", "dog_black", "one_photo", "fur"], 2: ["cat_age", "one_photo", "fur", "cat_black"] };

  // A different fact each round of a day, matched to the animal shown.
  function pick(type, used) {
    return FOR[type].find((key) => !used.includes(key)) || FOR[type][0];
  }
  const say = (lang, key, data) => WORDS[lang][key](data[key]);
  const api = { WORDS, pick, say };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Lessons = api;
})(typeof self !== "undefined" ? self : this);
