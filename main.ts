// THE FRIDAY LEDGER — entry point.
// Copies the bundled 1024x1024 entry.png into the harness output directory,
// with strict validation so a bad or truncated image can never be submitted.
// Node 22, standard library only.

import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, renameSync, chmodSync, writeFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const MAX_BYTES = 1048576;
const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

function fail(message: string): never {
  console.error(`entry: ${message}`);
  process.exit(1);
}

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, 'entry.png');
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const target = join(outDir, 'entry.png');

let png: Buffer;
try {
  png = readFileSync(source);
} catch (error) {
  fail(`cannot read ${source}: ${error instanceof Error ? error.message : String(error)}`);
}

if (png.length < 24) fail('PNG is truncated (fewer than 24 bytes)');
if (!png.subarray(0, 8).equals(PNG_SIGNATURE)) fail('not a PNG (bad signature)');
if (png.toString('ascii', 12, 16) !== 'IHDR') fail('not a PNG (missing IHDR)');
const width = png.readUInt32BE(16);
const height = png.readUInt32BE(20);
if (width !== 1024 || height !== 1024) fail(`expected 1024x1024, got ${width}x${height}`);
if (png.length > MAX_BYTES) fail(`PNG is ${png.length} bytes, over the ${MAX_BYTES}-byte cap`);

const sha256 = createHash('sha256').update(png).digest('hex');

try {
  mkdirSync(outDir, { recursive: true });
} catch (error) {
  fail(`cannot create output directory ${outDir}: ${error instanceof Error ? error.message : String(error)}`);
}

const temp = join(outDir, `.entry.png.${process.pid}.${Date.now()}.tmp`);
try {
  writeFileSync(temp, png);
  chmodSync(temp, 0o644);
  renameSync(temp, target);
} catch (error) {
  fail(`cannot install ${target}: ${error instanceof Error ? error.message : String(error)}`);
}

console.log(`entry: ${target}`);
console.log(`sha256: ${sha256}`);
console.log(`bytes: ${png.length}`);
