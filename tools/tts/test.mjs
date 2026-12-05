import ESpeakNg from './package/dist/espeak-ng.js';
const espeak = await ESpeakNg({
  arguments: ['-v', 'ar', '-w', 'out.wav', '-s', '140', '-p', '50', '"أهلاً يا زين، كيف حالك اليوم؟"'],
});
const data = espeak.FS.readFile('out.wav');
const fs = await import('node:fs');
fs.writeFileSync('test_ar.wav', data);
console.log('WAV bytes:', data.length);
