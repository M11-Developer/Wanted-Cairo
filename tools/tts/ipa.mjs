import ESpeakNg from './package/dist/espeak-ng.js';
const lines = [
  'أهلاً يا زين، كيف حالك اليوم؟',
  'الطماطم طازة يا فلاح',
  'أنا مش ببيع ضهري',
  'أتاي بالنعناع',
];
for (const t of lines) {
  const espeak = await ESpeakNg({ arguments: ['-q','-v','ar','--ipa=3', `"${t}"`] });
  let ipa='';
  try { ipa = espeak.FS.readFile('/dev/stdout',{encoding:'utf8'}); } catch(e) { ipa = 'ERR '+e.message; }
  console.log('TEXT:', t);
  console.log('IPA :', ipa.trim());
}
