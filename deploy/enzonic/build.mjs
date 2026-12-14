import { createHash } from 'node:crypto';
import { chmod, mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';

export const VERSION = '1.14.3';
export const ARCHIVES = {
  x64: { arch: 'amd64', sha256: 'e2bdf179c15a3652955dc44867e33ca0965c9c9b91b34267dcc5a5d639a5feee' },
  arm64: { arch: 'arm64', sha256: '29dae24d76bea3bc62d07dd3e60cfc12003de7debbd6b768df9be9c68360174e' },
};
export const digest = data => createHash('sha256').update(data).digest('hex');

export function extractBinary(archive, arch) {
  const content = gunzipSync(archive);
  const wanted = `sing-box-${VERSION}-linux-${arch}/sing-box`;
  for (let offset = 0; offset + 512 <= content.length;) {
    const header = content.subarray(offset, offset + 512);
    if (header.every(byte => byte === 0)) break;
    const name = header.subarray(0, 100).toString().replace(/\0.*$/s, '');
    const size = Number.parseInt(header.subarray(124, 136).toString().replace(/\0.*$/s, '').trim(), 8);
    if (!Number.isSafeInteger(size) || size < 0 || offset + 512 + size > content.length) {
      throw new Error('Invalid sing-box archive');
    }
    if (name === wanted && [0, 48].includes(header[156])) {
      return content.subarray(offset + 512, offset + 512 + size);
    }
    offset += 512 + Math.ceil(size / 512) * 512;
  }
  throw new Error('Expected sing-box executable is absent from the archive');
}

export async function build({ env = process.env, root = dirname(fileURLToPath(import.meta.url)) } = {}) {
  const release = ARCHIVES[process.arch];
  if (process.platform !== 'linux' || !release) throw new Error('Build requires Linux amd64 or arm64');
  const filename = `sing-box-${VERSION}-linux-${release.arch}.tar.gz`;
  const cache = join(root, '.enzonic-cache');
  await mkdir(cache, { recursive: true });
  let archive;
  try { archive = await readFile(env.SINGBOX_ARCHIVE || join(cache, filename)); }
  catch (error) { if (env.SINGBOX_ARCHIVE || error.code !== 'ENOENT') throw error; }
  if (!archive) {
    const url = `https://github.com/SagerNet/sing-box/releases/download/v${VERSION}/${filename}`;
    console.log(`Enzonic build: downloading official sing-box ${VERSION}/${release.arch}`);
    const response = await fetch(url, { signal: AbortSignal.timeout(180_000) });
    if (!response.ok) throw new Error(`sing-box download failed: HTTP ${response.status}`);
    archive = Buffer.from(await response.arrayBuffer());
  }
  if (digest(archive) !== release.sha256) throw new Error('sing-box archive SHA-256 mismatch');
  await writeFile(join(cache, filename), archive);
  const binary = extractBinary(archive, release.arch);
  const target = join(root, 'bin');
  await mkdir(target, { recursive: true });
  const temporary = join(target, 'sing-box.tmp');
  await writeFile(temporary, binary, { mode: 0o755 });
  await chmod(temporary, 0o755);
  await rename(temporary, join(target, 'sing-box'));
  await writeFile(join(target, 'manifest.json'), JSON.stringify({
    version: VERSION, arch: process.arch, sha256: digest(binary),
  }));
  console.log(`Enzonic build: verified sing-box ${VERSION}/${release.arch}; Server entrypoint=server.mjs`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  await build().catch(error => { console.error(error.message); process.exitCode = 1; });
}
