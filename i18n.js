// English and Bahasa Melayu for the game and the sponsor page.
(function (root) {
  "use strict";
  const TEXT = {
    en: {
      demo: "Demo: payments, sponsors and adoptions are simulated",
      nav_play: "Play", nav_sponsor: "Sponsor", nav_checkup: "Check a listing", nav_numbers: "The numbers",
      title: "Who got overlooked?",
      intro: "Two real pets. One was adopted within a month. The other was still waiting after 100 days. Tap the one you think is still waiting.",
      round: "Round {n} of 5", pick: "Pick {name}", dog: "Dog", cat: "Cat", unnamed: "No name given",
      male: "male", female: "female", month: "{n} month old", months: "{n} months old", year: "{n} year old", years: "{n} years old",
      right: "You spotted it.", wrong: "Easy to miss.",
      still: "Still waiting after 100 days", speed0: "Adopted the same day", speed1: "Adopted within a week", speed2: "Adopted within a month",
      your_pick: "Your pick", ai_pick: "AI's pick",
      ai_right: "The AI got this one right.", ai_wrong: "The AI got this one wrong too.", ai_wrong_only: "You beat the AI here.",
      ai_why: "What tipped it: {facts}.", ai_close: "It saw almost nothing between them.",
      age: "age", breed: "breed", size: "size", coat: "coat", sex: "sex", health: "health", location: "location", photo: "how it looks in the photo",
      did_you_know: "Did you know?", next: "Next pair", finish: "See my result",
      result: "You {you}, AI {ai}", result_win: "You see pets the AI misses.", result_tie: "Level with the AI.", result_lose: "The AI spots more of them. Now you know what it looks for.",
      beat: "Your friend got {n} out of 5. {verdict}", beat_yes: "You beat them.", beat_tie: "It's a tie.", beat_no: "They win this one.",
      challenge_intro: "A friend got {n} out of 5 on these pairs. Can you beat them?",
      unlocked: "Your game sent {amount} to {name}", unlocked_text: "Our demo sponsor pays for every real game. The money goes to the next pet in line, so nobody can play to help only their own.",
      not_counted: "This game did not release sponsor money",
      why_repeat: "One game a day counts. Come back tomorrow for five new pairs.", why_old: "Only today's game counts.", why_other: "It did not look like a person playing. If you are one, tomorrow's game is a fresh start.",
      waiting_now: "{name} is next in line", waiting_text: "The AI gives {name} a {chance} chance of still waiting after 100 days. RM15 a month covers about five days of care.",
      sponsor_name: "Sponsor {name}", see_all: "See everyone waiting",
      share: "Challenge a friend", copied: "Copied. Paste it to a friend.", copy_failed: "Copy this link:",
      share_text: "Overlooked, day {day}: I spotted {n} of 5 pets still waiting for a home. The AI got {ai}. Can you beat me?",
      streak: "{n} day streak", played: "You have played today. New pairs arrive at midnight, Malaysia time.", again: "Play an earlier day",
      earlier: "Practice day {day}. Practice games do not release sponsor money.",
      them: "this pet", sponsor_title: "They are likely to wait the longest", sponsor_intro: "The AI puts the pets most likely to be overlooked first. Give monthly, and when your pet is adopted your support moves to the next one.",
      chance: "chance of waiting 100+ days", need: "{given} of {need} a month covered", funded: "Fully covered", from_games: "Plus {amount} from your games.", why: "Why: {facts}", why_none: "Nothing stands out against a typical listing.",
      yours: "Your pets", yours_none: "You are not sponsoring anyone yet.", monthly: "{amount} a month", stop: "Stop", adopted_sim: "Simulate: {name} gets adopted",
      moved: "{from} went home. Your {amount} a month now helps {to}.", paused: "{from} went home. Nobody else needs that amount right now, so your support is paused and you pay nothing.",
      paused_item: "Paused", since: "Already helped home: {names}", thanks: "Thank you. {name} has {amount} more a month.",
      checkout: "Sponsor {name}", choose: "Each month", confirm: "Confirm (simulated)", close: "Close", simulated: "Simulated checkout. No card details, no money moves.",
      fair_title: "Why you can trust the order", fair_1: "A worse listing earns nothing. The ranking ignores photos, text, name, fee and vaccination, so removing them cannot move a pet up.",
      fair_2: "Support stops at the need. Each pet can receive only its monthly care cost, assumed here to be RM3 a day.",
      fair_3: "Game money cannot be steered. It always goes to the next pet in line, so faking games gains nobody anything.",
      fair_4: "Before real money moves, a live version would verify each rescuer and pay in stages. This demo does not.",
      credit: "Pet photos and details: PetFinder.my, used to demonstrate this entry. These are past listings, not pets you can adopt today.",
      reset: "Clear my demo data", load_error: "The game could not load. Check your connection and reload the page.",
    },
    ms: {
      demo: "Demo: bayaran, penaja dan pengambilan adalah simulasi",
      nav_play: "Main", nav_sponsor: "Taja", nav_checkup: "Semak iklan", nav_numbers: "Angka",
      title: "Siapa yang terlepas pandang?",
      intro: "Dua haiwan sebenar. Seekor diambil dalam masa sebulan. Seekor lagi masih menunggu selepas 100 hari. Ketik yang anda rasa masih menunggu.",
      round: "Pusingan {n} daripada 5", pick: "Pilih {name}", dog: "Anjing", cat: "Kucing", unnamed: "Tiada nama",
      male: "jantan", female: "betina", month: "{n} bulan", months: "{n} bulan", year: "{n} tahun", years: "{n} tahun",
      right: "Tepat sekali.", wrong: "Memang mudah terlepas pandang.",
      still: "Masih menunggu selepas 100 hari", speed0: "Diambil pada hari yang sama", speed1: "Diambil dalam seminggu", speed2: "Diambil dalam sebulan",
      your_pick: "Pilihan anda", ai_pick: "Pilihan AI",
      ai_right: "AI betul kali ini.", ai_wrong: "AI pun salah kali ini.", ai_wrong_only: "Anda menewaskan AI kali ini.",
      ai_why: "Sebab utama: {facts}.", ai_close: "AI hampir tidak nampak beza antara keduanya.",
      age: "umur", breed: "baka", size: "saiz", coat: "bulu", sex: "jantina", health: "kesihatan", location: "lokasi", photo: "rupanya dalam foto",
      did_you_know: "Tahukah anda?", next: "Pasangan seterusnya", finish: "Lihat keputusan",
      result: "Anda {you}, AI {ai}", result_win: "Anda nampak haiwan yang AI terlepas.", result_tie: "Seri dengan AI.", result_lose: "AI nampak lebih banyak. Kini anda tahu apa yang dicarinya.",
      beat: "Rakan anda dapat {n} daripada 5. {verdict}", beat_yes: "Anda menang.", beat_tie: "Seri.", beat_no: "Rakan anda menang kali ini.",
      challenge_intro: "Rakan anda dapat {n} daripada 5 untuk pasangan ini. Boleh anda kalahkannya?",
      unlocked: "Permainan anda menghantar {amount} kepada {name}", unlocked_text: "Penaja demo kami membayar untuk setiap permainan sebenar. Wang itu pergi kepada haiwan seterusnya dalam giliran, jadi tiada sesiapa boleh bermain untuk haiwan sendiri sahaja.",
      not_counted: "Permainan ini tidak melepaskan wang penaja",
      why_repeat: "Satu permainan sehari dikira. Datang esok untuk lima pasangan baharu.", why_old: "Hanya permainan hari ini dikira.", why_other: "Ia tidak kelihatan seperti dimainkan oleh manusia. Jika anda manusia, cuba lagi esok.",
      waiting_now: "{name} seterusnya dalam giliran", waiting_text: "AI menganggarkan {name} berpeluang {chance} masih menunggu selepas 100 hari. RM15 sebulan menampung kira-kira lima hari penjagaan.",
      sponsor_name: "Taja {name}", see_all: "Lihat semua yang menunggu",
      share: "Cabar rakan", copied: "Disalin. Tampal dan hantar kepada rakan.", copy_failed: "Salin pautan ini:",
      share_text: "Overlooked, hari {day}: Saya kenal pasti {n} daripada 5 haiwan yang masih menunggu rumah. AI dapat {ai}. Boleh kalahkan saya?",
      streak: "{n} hari berturut-turut", played: "Anda sudah bermain hari ini. Pasangan baharu tiba tengah malam, waktu Malaysia.", again: "Main hari terdahulu",
      earlier: "Latihan hari {day}. Latihan tidak melepaskan wang penaja.",
      them: "haiwan ini", sponsor_title: "Mereka mungkin menunggu paling lama", sponsor_intro: "AI mendahulukan haiwan yang paling mungkin terlepas pandang. Beri setiap bulan, dan apabila haiwan anda diambil, sokongan anda beralih kepada yang seterusnya.",
      chance: "peluang menunggu 100+ hari", need: "{given} daripada {need} sebulan ditampung", funded: "Ditampung sepenuhnya", from_games: "Tambahan {amount} daripada permainan anda.", why: "Sebab: {facts}", why_none: "Tiada yang ketara berbanding iklan biasa.",
      yours: "Haiwan anda", yours_none: "Anda belum menaja sesiapa.", monthly: "{amount} sebulan", stop: "Henti", adopted_sim: "Simulasi: {name} diambil",
      moved: "{from} sudah mendapat rumah. {amount} sebulan anda kini membantu {to}.", paused: "{from} sudah mendapat rumah. Tiada haiwan lain memerlukan jumlah itu sekarang, jadi sokongan anda dijeda dan anda tidak dicaj.",
      paused_item: "Dijeda", since: "Sudah dibantu pulang: {names}", thanks: "Terima kasih. {name} mendapat tambahan {amount} sebulan.",
      checkout: "Taja {name}", choose: "Setiap bulan", confirm: "Sahkan (simulasi)", close: "Tutup", simulated: "Bayaran simulasi. Tiada butiran kad, tiada wang berpindah.",
      fair_title: "Mengapa susunan ini boleh dipercayai", fair_1: "Iklan yang lebih teruk tidak mendapat apa-apa. Susunan tidak mengambil kira foto, teks, nama, yuran dan vaksin, jadi membuangnya tidak menaikkan kedudukan.",
      fair_2: "Sokongan berhenti pada keperluan. Setiap haiwan hanya boleh menerima kos penjagaan bulanannya, dianggarkan RM3 sehari.",
      fair_3: "Wang permainan tidak boleh diarahkan. Ia sentiasa pergi kepada haiwan seterusnya, jadi permainan palsu tidak menguntungkan sesiapa.",
      fair_4: "Sebelum wang sebenar bergerak, versi sebenar akan mengesahkan setiap penyelamat dan membayar secara berperingkat. Demo ini tidak.",
      credit: "Foto dan butiran haiwan: PetFinder.my, digunakan untuk menunjukkan penyertaan ini. Ini iklan lama, bukan haiwan yang boleh diambil hari ini.",
      reset: "Padam data demo saya", load_error: "Permainan gagal dimuatkan. Semak sambungan anda dan muat semula halaman.",
    },
  };
  const KEY = "overlooked.lang";
  let lang = "en";
  try { if (localStorage.getItem(KEY) === "ms") lang = "ms"; } catch (error) { /* stays English */ }

  const t = (key, values) => {
    const text = TEXT[lang][key];
    if (text === undefined) throw new Error("no text for " + key);
    return text.replace(/\{(\w+)\}/g, (_, name) => String(values[name]));
  };
  function apply() {
    document.documentElement.lang = lang;
    for (const node of document.querySelectorAll("[data-t]")) node.textContent = t(node.dataset.t, {});
    const button = document.getElementById("language");
    button.textContent = lang === "en" ? "Bahasa Melayu" : "English";
    button.lang = lang === "en" ? "ms" : "en";
  }
  function toggle() {
    lang = lang === "en" ? "ms" : "en";
    try { localStorage.setItem(KEY, lang); } catch (error) { /* lasts for this page only */ }
    apply();
  }
  const api = { TEXT, t, apply, toggle, get lang() { return lang; } };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.I18n = api;
})(typeof self !== "undefined" ? self : this);
