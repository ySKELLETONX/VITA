// Abre e lacra o bloco de história de um save do VIctory com o codec do ViceForge
// (github.com/jessy-lua/gta_vi_save_editor, MIT), clonado fora do repositório.
// O VITA não copia o codec nem as tabelas dele (derivadas do executável do jogo).
//
//   node story_save.mjs decode <codec> <pasta vN> <saida.jsav>
//   node story_save.mjs seal <codec> <pasta vN de origem> <entrada.jsav> <pasta vN de destino> <título> <porcentagem>
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [command, codecDir, src, ...rest] = process.argv.slice(2);
if (!['decode', 'seal'].includes(command) || !codecDir || !src) {
  console.error('uso: decode <codec> <vN> <saida.jsav> | seal <codec> <vN> <entrada.jsav> <destino> <titulo> <porcentagem>');
  process.exit(2);
}
const load = p => import(pathToFileURL(path.join(codecDir, p)).href);
const { createTables } = await load('src/core/tables.js');
const { createCodec } = await load('src/core/story-codec.js');
const { seal, openStory } = await load('src/core/story.js');
const { readVictoryVersion, updateSlot, buildVictoryVersion } = await load('src/core/container.js');

const codec = createCodec(createTables(new Uint8Array(fs.readFileSync(path.join(codecDir, 'src/core/data/codec-tables.bin')))));
const slot = readVictoryVersion(null, f => new Uint8Array(fs.readFileSync(path.join(src, f))));
const data = slot.blobs[slot.names.indexOf('Save Game Data', 2) - 2];

if (command === 'decode') {
  const opened = openStory(data, codec);  // confere o trailer de integridade
  fs.writeFileSync(rest[0], opened.plain);
  console.log(JSON.stringify(opened.meta));
} else {
  const [plainPath, out, title, percent] = rest;
  const header = new Uint8Array(data.subarray(0, 0x170));
  const view = new DataView(header.buffer);
  if (title) {
    if (title.length > 127) throw new Error('titulo longo demais');
    header.fill(0, 40, 296);
    for (let i = 0; i < title.length; i++) view.setUint16(40 + 2 * i, title.charCodeAt(i), true);
  }
  if (percent) view.setFloat32(344, Number(percent), true);
  const plain = new Uint8Array(fs.readFileSync(plainPath));
  const sealed = seal(header, plain, codec);
  const check = openStory(sealed, codec);
  if (Buffer.compare(Buffer.from(check.plain), Buffer.from(plain))) throw new Error('o save lacrado nao reabre igual');
  fs.mkdirSync(out, { recursive: true });
  for (const [name, bytes] of Object.entries(buildVictoryVersion(updateSlot(slot, sealed)))) {
    fs.writeFileSync(path.join(out, name), bytes);
  }
  console.log(JSON.stringify(check.meta));
}
