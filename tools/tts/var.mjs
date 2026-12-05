import ESpeakNg from './package/dist/espeak-ng.js';
import fs from 'node:fs';
const tests = ['ar', 'ar+f2', 'ar+f4', 'ar+m1', 'ar+m5', 'ar+croak'];
for (const v of tests) {
  try {
    const e = await ESpeakNg({ arguments: ['-v', v, '-w', 't.wav', '-s', '150', '"أهلاً بيك يا زين"'] });
    const d = e.FS.readFile('t.wav');
    fs.writeFileSync(`var_${v.replace('+','_')}.wav`, d);
    console.log('OK', v, d.length);
  } catch (err) { console.log('FAIL', v, err.message); }
}
