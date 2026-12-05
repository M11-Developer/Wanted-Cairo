// WANTED: CAIRO — Arabic voice lines: synthesis (eSpeak-NG ar) + IPA pronunciation verification.
// node lines.mjs            -> synthesizes raw/<id>.wav + raw/<id>.ipa, prints verify report
// exits non-zero if any line fails pronunciation checks.
import ESpeakNg from './package/dist/espeak-ng.js';
import fs from 'node:fs';

// profile = voice variant + pitch + speed sent to espeak
const P = {
  zain:    { v: 'ar',    p: 42, s: 140 },  // hero, young man
  adel:    { v: 'ar+m1', p: 26, s: 124 },  // older engineer
  elder:   { v: 'ar+m2', p: 30, s: 126 },  // village elder
  mina:    { v: 'ar+m5', p: 56, s: 150 },  // friend, young
  driver:  { v: 'ar+m6', p: 48, s: 146 },  // bus driver
  vendor:  { v: 'ar+m7', p: 44, s: 140 },  // market vendor
  thug:    { v: 'ar+croak', p: 24, s: 134 }, // rough
  nadia:   { v: 'ar+f2', p: 84, s: 148 },  // woman
  dj:      { v: 'ar+f1', p: 76, s: 156 },  // radio host (f)
  vendf:   { v: 'ar+f4', p: 88, s: 146 },  // tea lady
  narr:    { v: 'ar',    p: 38, s: 128 },  // narrator
};

// archetype greetings for ambient NPCs (5 voices x 4 phrases)
const ARCH = ['m1', 'm2', 'm3', 'f1', 'f2'];
const ARCH_V = {
  m1: { v: 'ar+m1', p: 26, s: 128 },
  m2: { v: 'ar',    p: 46, s: 144 },
  m3: { v: 'ar+croak', p: 24, s: 136 },
  f1: { v: 'ar+f2', p: 84, s: 148 },
  f2: { v: 'ar+f4', p: 92, s: 156 },
};

const LINES = [];
function add(id, prof, text) { LINES.push({ id, prof, text }); }

// --- ambient greetings -------------------------------------------------
const greetings = {
  hello: 'أهلاً يا باشا!',
  salam: 'سلام عليكم!',
  yalla: 'يلا بينا!',
  hala: 'إيه الأخبار يا عم؟',
};
for (const a of ARCH) for (const [k, t] of Object.entries(greetings)) add(`greet_${a}_${k}`, a, t);

// --- pain / effort grunts ----------------------------------------------
add('uh_m1', 'm1', 'أوووه!');
add('uh_m2', 'm2', 'آخ!');
add('uh_m3', 'm3', 'ياااه!');
add('uh_f1', 'f1', 'آآه!');
add('uh_f2', 'f2', 'آه!');
// legacy aliases (World.cs also references uh1..4)
add('uh1', 'm2', 'آخ!');
add('uh2', 'm1', 'أوووه!');
add('uh3', 'm3', 'ياااه!');
add('uh4', 'f1', 'آآه!');

// --- main mission dialogue ---------------------------------------------
add('m1_zain',   'zain',   'رجعت تاني للحارة… يااه، اتغيرت كتير.');
add('m2_driver', 'driver', 'ركب يا باشا… وش القاهرة مستنيك!');
add('m3_adel',   'adel',   'يا زين! من ساعة ما سبتنا والبلد اتغيرت… تعالى اقعد.');
add('m3_zain',   'zain',   'قولي على أوراق الشقة يا عمو عادل.');
add('m3_adel2',  'adel',   'الأوراق معايا… بس محتاج ظهرك على ملف وحيد. توافق؟');
add('m4_vendor', 'vendor', 'خد الشنط التلاتة… ومتتأخرش!');
add('m5_mina',   'mina',   'السباق جاهز يا زين… مين فينا الأشطر؟');
add('m6_adel',   'adel',   'المزاد النهارده… الصفقة هاتغير حياتك. توافق ولا لأ؟');
add('m6_no',     'zain',   'أنا مش ببيع ضهري… لأ.');
add('m6_yes',    'zain',   'اتفضل… موافق.');
add('m7_mina',   'mina',   'تعال على المركب… النيل بيحكي أسرار كتير.');
add('m8_thug',   'thug',   'مش هتعدي من هنا يا وش!');
add('m8_zain',   'zain',   'سيبوا الحارة في حالها!');
add('m9_mina',   'mina',   'اقتحم العربية واهرب… يلا بينا!');
add('m10_elder', 'elder',  'الميراث بتاع الحارة قرارك… اختار بعقلك.');

// --- endings ------------------------------------------------------------
add('end_deal',   'narr', 'نهاية الصفقة… وش القاهرة بقى تحت اسمك. بس الحارة نامت.');
add('end_street', 'narr', 'نهاية الشارع… الحارة صحيت على صوتك. والباقي تاريخ.');
add('end_mid',    'narr', 'نهاية الوسط… حاجة في النص. زي كل حاجة في البلد.');

// --- phone / jobs -------------------------------------------------------
add('job_taxi_boss',   'adel', 'فينك يا زين؟ في شغل تاكسي مستنيك!');
add('job_taxi_done',   'driver', 'شكراً يا باشا… خد البقشيش!');
add('job_deliver',     'mina', 'هات الطرد من السوق ووديه للزمالك… يلا!');
add('job_deliver_done','driver', 'وصلت الطرد… تمام يا زين!');
add('contact_nadia',   'nadia', 'لو سمحت… ممكن توصلني لوسط البلد؟');
add('contact_nadia2',  'nadia', 'شكراً يا زين… أنت شهم!');
add('phone_msg',       'nadia', 'رسالة جديدة على التليفون.');

// --- radio DJs ----------------------------------------------------------
add('dj_shaabi', 'vendor', 'معاكم على شاشة شعبية… يلا نوشي!');
add('dj_pop',    'dj',     'إذاعة النيل… أغانٍ جديدة كل يوم!');
add('dj_maqam',  'narr',   'سلام… نغم وطرب من قلب القاهرة.');

// --- vendor cries (market ambience) ------------------------------------
add('vend1', 'vendor', 'يا فلاح! الطماطم طازة!');
add('vend2', 'vendor', 'جبنة رومي… أصلي!');
add('vend3', 'vendor', 'عيش سخن! يا عيش!');
add('vend4', 'vendf',  'أتاي بالنعناع… أتاي!');

// ---------------------------------------------------- IPA expectations
// letters whose IPA is distinctive -> require symbol in output
const LETTER_IPA = {
  'ح': ['ħ'], 'ع': ['ʕ'], 'خ': ['x', 'χ'], 'غ': ['ɣ'], 'ق': ['q'],
  'ض': ['dˤ', 'd̪'], 'ص': ['sˤ', 's̪'], 'ش': ['ʃ'], 'ذ': ['ð'], 'ث': ['θ'],
  'ه': ['h'], 'أ': ['ʔ'], 'إ': ['ʔ'], 'آ': ['ʔ'], 'ء': ['ʔ'],
};
function expectsFor(text) {
  const out = [];
  for (const ch of text) if (LETTER_IPA[ch]) out.push(LETTER_IPA[ch]);
  return out;
}

fs.mkdirSync('raw', { recursive: true });
const report = [];
let fails = 0;

async function synth(id, prof, text) {
  const p = prof;
  const e = await ESpeakNg({
    arguments: ['-v', p.v, '-w', 'out.wav', '-s', String(p.s), '-p', String(p.p),
                '-g', '6', `"${text}"`],
  });
  const wav = e.FS.readFile('out.wav');
  fs.writeFileSync(`raw/${id}.wav`, wav);

  // IPA dump for verification
  const e2 = await ESpeakNg({
    arguments: ['-q', '-v', p.v, '--ipa=3', '--phonout', 'ipa.txt', `"${text}"`],
  });
  let ipa = '';
  try { ipa = e2.FS.readFile('ipa.txt', { encoding: 'utf8' }); } catch (_) { ipa = ''; }
  ipa = ipa.replace(/\s+/g, ' ').trim();
  fs.writeFileSync(`raw/${id}.ipa`, ipa);

  // ---- checks
  const problems = [];
  const exp = expectsFor(text);
  if (ipa.length < 4) problems.push('IPA empty');
  for (const group of exp) if (!group.some(s => ipa.includes(s))) problems.push(`missing IPA '${group.join('|')}'`);
  // duration sanity: ~0.06-0.35 s per character of speech
  const dur = wav.length > 44 ? (wav.length - 44) / (22050 * 2) : 0;
  const nchars = text.replace(/[^ء-ي]/g, '').length;
  if (dur < 0.25) problems.push(`too short ${dur.toFixed(2)}s`);
  if (nchars > 3 && dur > nchars * 0.55) problems.push(`too long ${dur.toFixed(2)}s`);
  report.push({ id, dur: +dur.toFixed(2), ipa: ipa.slice(0, 90), problems });
  if (problems.length) fails++;
}

for (const l of LINES) {
  const prof = P[l.prof] || ARCH_V[l.prof];
  if (!prof) { console.log('NO PROFILE', l.prof); fails++; continue; }
  await synth(l.id, prof, l.text);
}

console.log('=== VOICE VERIFY REPORT ===');
for (const r of report) {
  const ok = r.problems.length === 0 ? 'OK ' : 'FAIL';
  if (r.problems.length) console.log(`${ok} ${r.id}  ${r.problems.join('; ')}  | ${r.ipa}`);
}
console.log(`total ${report.length}, fail ${fails}`);
// dump a few IPA samples for human review
for (const id of ['m1_zain', 'm3_adel', 'm8_thug', 'vend4', 'contact_nadia', 'dj_maqam']) {
  const r = report.find(x => x.id === id);
  if (r) console.log(`SAMPLE ${id}: ${r.ipa}`);
}
process.exit(fails ? 1 : 0);
