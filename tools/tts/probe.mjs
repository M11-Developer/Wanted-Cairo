import ESpeakNg from './package/dist/espeak-ng.js';
const espeak = await ESpeakNg({ arguments: ['--voices'] });
try { console.log(espeak.FS.readFile('/dev/stdout', {encoding:'utf8'}).slice(0,50)); } catch(e) {}
