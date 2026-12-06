const { mkdirSync, readFileSync, readdirSync, writeFileSync } = require('node:fs');
const { dirname, isAbsolute, relative, resolve } = require('node:path');
const { gunzipSync } = require('node:zlib');

const root = resolve(__dirname, 'public');
const parts = readdirSync(__dirname).filter(name => /^site-\d{2}\.gz$/.test(name)).sort();
const compressed = Buffer.concat(parts.map(name => readFileSync(resolve(__dirname, name))));
const files = JSON.parse(gunzipSync(compressed));
for (const [name, data] of Object.entries(files)) {
  const destination = resolve(root, name);
  const pathFromRoot = relative(root, destination);
  if (!pathFromRoot || pathFromRoot.startsWith('..') || isAbsolute(pathFromRoot)) {
    throw new Error(`Invalid static file path: ${name}`);
  }
  mkdirSync(dirname(destination), { recursive: true });
  writeFileSync(destination, Buffer.from(data, 'base64'));
}
