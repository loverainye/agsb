import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { connect } from 'node:net';
import { createInterface } from 'node:readline';
import { chmod, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { homedir, tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { digest, VERSION } from './build.mjs';

const ROOT = dirname(fileURLToPath(import.meta.url));
const SECRET_NAMES = ['AGK', 'agk', 'TAILSCALE_AUTH_KEY', 'TAILSCALE_STATE_KEY'];
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

function port(env, name, fallback) {
  const raw = env[name]?.trim() || String(fallback);
  if (!/^\d+$/.test(raw) || Number(raw) < 1 || Number(raw) > 65535) {
    throw new Error(`${name} must be an integer between 1 and 65535`);
  }
  return Number(raw);
}

export function settingsFromEnv(env = process.env) {
  const uuid = env.UUID?.trim().toLowerCase();
  if (!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(uuid || '')) {
    throw new Error('UUID must contain a valid VMess UUID');
  }
  const publicPort = port(env, 'PORT', 8080);
  const singboxPort = port(env, 'SINGBOX_PORT', 19999);
  if (publicPort === singboxPort) throw new Error('PORT and SINGBOX_PORT must use different ports');
  return { uuid, publicPort, singboxPort, wsPath: `/${uuid.slice(0, 8)}-vm`,
    token: env.AGK?.trim() || env.agk?.trim() || '' };
}

export function redact(message, env = process.env) {
  let text = String(message).replace(/\x1b\[[0-9;]*m/g, '');
  for (const name of SECRET_NAMES) {
    const value = env[name]?.trim();
    if (value) text = text.replaceAll(value, '[redacted]');
  }
  return text.replace(/tskey-[A-Za-z0-9_-]+/g, '[redacted]');
}

export function childEnvironment(env = process.env) {
  return Object.fromEntries(Object.entries(env).filter(([key]) =>
    !SECRET_NAMES.includes(key) && !key.startsWith('SUDO_')));
}

export function buildConfig(settings) {
  const config = {
    log: { level: 'info', timestamp: true },
    inbounds: [{ type: 'vmess', tag: 'vmess-in', listen: '127.0.0.1',
      listen_port: settings.singboxPort, users: [{ uuid: settings.uuid, alterId: 0 }],
      transport: { type: 'ws', path: settings.wsPath, max_early_data: 2048,
        early_data_header_name: 'Sec-WebSocket-Protocol' } }],
    outbounds: [{ type: 'direct', tag: 'direct' }],
  };
  if (settings.token) {
    config.inbounds.push({ type: 'cloudflared', tag: 'cloudflare-tunnel', token: settings.token });
    config.dns = { servers: [{ type: 'local', tag: 'local-dns' }], final: 'local-dns' };
    config.route = { default_domain_resolver: 'local-dns', final: 'direct',
      rules: [{ inbound: ['cloudflare-tunnel'], action: 'route', outbound: 'direct' }] };
  }
  return config;
}

function reject(socket, status) {
  socket.end(`HTTP/1.1 ${status}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n`);
}

export function createGateway(settings, runtime) {
  const sockets = new Set();
  const server = createServer((request, response) => {
    const path = new URL(request.url, 'http://localhost').pathname;
    const health = ['/', '/healthz'].includes(path);
    const status = health ? (runtime.ready ? 204 : 503)
      : path === settings.wsPath ? 426 : 404;
    response.writeHead(status, { 'Content-Length': '0', 'Cache-Control': 'no-store' });
    response.end();
  });
  server.on('connection', socket => {
    sockets.add(socket);
    socket.on('error', () => {});
    socket.on('close', () => sockets.delete(socket));
  });
  server.on('upgrade', (request, client, head) => {
    if (request.method !== 'GET' || new URL(request.url, 'http://localhost').pathname !== settings.wsPath) {
      reject(client, '404 Not Found'); return;
    }
    if (!runtime.ready) { reject(client, '503 Service Unavailable'); return; }
    if (request.headers.upgrade?.toLowerCase() !== 'websocket') {
      reject(client, '426 Upgrade Required'); return;
    }
    client.pause();
    const upstream = connect({ host: '127.0.0.1', port: settings.singboxPort });
    let connected = false;
    upstream.setTimeout(5000, () => upstream.destroy(new Error('Backend connection timed out')));
    upstream.on('connect', () => {
      connected = true;
      upstream.setTimeout(0);
      let headers = `${request.method} ${request.url} HTTP/${request.httpVersion}\r\n`;
      for (let i = 0; i < request.rawHeaders.length; i += 2) {
        headers += `${request.rawHeaders[i]}: ${request.rawHeaders[i + 1]}\r\n`;
      }
      upstream.write(headers + '\r\n');
      if (head.length) upstream.write(head);
      upstream.pipe(client);
      client.pipe(upstream);
      client.resume();
    });
    upstream.on('error', () => {
      if (!connected) reject(client, '502 Bad Gateway'); else client.destroy();
    });
    client.on('error', () => upstream.destroy());
    client.on('close', () => upstream.destroy());
    upstream.on('close', () => { if (connected && !upstream.readableEnded) client.destroy(); });
  });
  server.on('clientError', (_error, socket) => reject(socket, '400 Bad Request'));
  server.destroyConnections = () => { for (const socket of sockets) socket.destroy(); };
  return server;
}

async function prepareBinary(env, payload, childEnv) {
  const source = env.SINGBOX_BINARY || join(ROOT, 'bin', 'sing-box');
  const binary = await readFile(source);
  if (!env.SINGBOX_BINARY) {
    const manifest = JSON.parse(await readFile(join(ROOT, 'bin', 'manifest.json'), 'utf8'));
    if (manifest.version !== VERSION || manifest.arch !== process.arch || manifest.sha256 !== digest(binary)) {
      throw new Error('Built sing-box executable does not match its manifest');
    }
  }
  const failures = [];
  // Enzonic can mount /tmp with noexec. Prefer the verified build artifact;
  // some artifact stores restore files without their executable permission.
  try {
    try { await check(source, payload, childEnv); }
    catch (error) {
      if (!['EACCES', 'EPERM'].includes(error.code)) throw error;
      await chmod(source, 0o700);
      await check(source, payload, childEnv);
    }
    return { directory: null, target: source };
  } catch (error) {
    if (!['EACCES', 'EPERM', 'EROFS'].includes(error.code)) throw error;
    failures.push(`${source}: ${error.code}`);
  }
  // Keep copies private and probe execution before selecting a filesystem.
  for (const base of [...new Set([homedir(), ROOT, tmpdir()])]) {
    let directory;
    try {
      directory = await mkdtemp(join(base, '.agsb-singbox-'));
      const target = join(directory, 'sing-box');
      await writeFile(target, binary, { mode: 0o700 });
      await chmod(target, 0o700);
      await check(target, payload, childEnv);
      return { directory, target };
    } catch (error) {
      if (directory) await rm(directory, { recursive: true, force: true });
      if (!['EACCES', 'EPERM', 'EROFS', 'ENOENT'].includes(error.code)) throw error;
      failures.push(`${base}: ${error.code}`);
    }
  }
  throw new Error(`No executable filesystem available for sing-box (${failures.join('; ')})`);
}

async function check(binary, payload, env) {
  return new Promise((resolve, rejectCheck) => {
    const child = spawn(binary, ['check', '-c', 'stdin'], { env, stdio: ['pipe', 'pipe', 'pipe'] });
    let output = '';
    const timer = setTimeout(() => { child.kill('SIGKILL'); rejectCheck(new Error('sing-box check timed out')); }, 20_000);
    child.stdout.on('data', data => { output += data; });
    child.stderr.on('data', data => { output += data; });
    child.on('error', error => { clearTimeout(timer); rejectCheck(error); });
    child.on('exit', code => { clearTimeout(timer); code === 0 ? resolve() : rejectCheck(new Error(`sing-box check failed: ${output}`)); });
    child.stdin.on('error', () => {});
    child.stdin.end(payload);
  });
}

function listening(port) {
  return new Promise(resolve => {
    const socket = connect({ host: '127.0.0.1', port });
    socket.setTimeout(500);
    socket.once('connect', () => { socket.destroy(); resolve(true); });
    socket.once('error', () => resolve(false));
    socket.once('timeout', () => { socket.destroy(); resolve(false); });
  });
}

export async function start({ env = process.env, log = console.log } = {}) {
  const settings = settingsFromEnv(env);
  const output = message => log(redact(message, env));
  const payload = JSON.stringify(buildConfig(settings));
  const childEnv = childEnvironment(env);
  const binary = await prepareBinary(env, payload, childEnv);
  let child;
  let stopping = false;
  let cleanup;
  const runtime = { ready: false };
  const server = createGateway(settings, runtime);

  const stop = (code = 0) => cleanup ||= (async () => {
    stopping = true;
    runtime.ready = false;
    process.exitCode = code;
    server.destroyConnections();
    if (server.listening) await new Promise(resolve => server.close(resolve));
    if (child?.pid && child.exitCode === null && child.signalCode === null) {
      await new Promise(resolve => {
        const timer = setTimeout(() => child.kill('SIGKILL'), 5000);
        child.once('exit', () => { clearTimeout(timer); resolve(); });
        child.kill('SIGTERM');
      });
    }
    process.removeListener('SIGTERM', onTerm);
    process.removeListener('SIGINT', onTerm);
    if (binary.directory) await rm(binary.directory, { recursive: true, force: true });
  })();
  const onTerm = () => { void stop(0); };
  process.once('SIGTERM', onTerm);
  process.once('SIGINT', onTerm);
  try {
    if (stopping) return { server, stop };
    await new Promise((resolve, rejectListen) => {
      server.once('error', rejectListen);
      server.listen(settings.publicPort, '0.0.0.0', resolve);
    });
    output(`Enzonic Server: PORT=${settings.publicPort}; starting sing-box on ${settings.singboxPort}; Cloudflare=${settings.token ? 'enabled' : 'disabled'}`);
    child = spawn(binary.target, ['run', '-c', 'stdin'], { env: childEnv, stdio: ['pipe', 'pipe', 'pipe'] });
    for (const stream of [child.stdout, child.stderr]) {
      createInterface({ input: stream }).on('line', output);
    }
    child.stdin.on('error', () => {});
    child.stdin.end(payload);
    child.once('error', error => { output(`sing-box failed: ${error.message}`); void stop(1); });
    child.once('exit', (code, signal) => {
      if (!stopping) { output(`sing-box exited: ${signal || code}`); void stop(1); }
    });
    const deadline = Date.now() + 120_000;
    while (!stopping && Date.now() < deadline) {
      if (await listening(settings.singboxPort)) {
        runtime.ready = true;
        output(`Enzonic Server ready: path=${settings.wsPath}; healthz=204; WebSocket upgrades are forwarded directly to sing-box`);
        return { server, child, stop, settings };
      }
      await sleep(250);
    }
    if (!stopping) throw new Error('sing-box listener was not ready within 120 seconds');
    return { server, child, stop, settings };
  } catch (error) {
    await stop(1);
    throw error;
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  await start().catch(error => { console.error(redact(`Enzonic Server: ${error.message}`)); process.exitCode = 1; });
}
