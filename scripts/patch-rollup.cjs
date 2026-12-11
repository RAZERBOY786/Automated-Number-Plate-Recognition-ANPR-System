const fs = require('fs');
const p = 'node_modules/rollup/dist/native.js';
if (!fs.existsSync(p)) process.exit(0);
const s = fs.readFileSync(p, 'utf8');
if (s.includes('@rollup/wasm-node/dist/native.js')) process.exit(0);
fs.writeFileSync(p, "try { module.exports = require('@rollup/wasm-node/dist/native.js'); } catch (e) { module.exports = require('@rollup/wasm-node/dist/native.js'); }\n");
console.log('patched rollup to wasm');
