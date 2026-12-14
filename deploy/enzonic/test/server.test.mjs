import assert from 'node:assert/strict';
import { once } from 'node:events';
import { createServer, request } from 'node:http';
import { connect } from 'node:net';
import { test } from 'node:test';
import { buildConfig, childEnvironment, createGateway, redact, settingsFromEnv } from '../server.mjs';

const UUID = '123e4567-e89b-12d3-a456-426614174000';

test('ports, UUID and runtime-only credentials', () => {
  const env = { UUID, PORT: '18080', SINGBOX_PORT: '19000', AGK: 'private-token',
    TAILSCALE_AUTH_KEY: 'tskey-auth-private', SUDO_UID: '1000', PATH: '/bin' };
  const settings = settingsFromEnv(env);
  assert.equal(settings.publicPort, 18080);
  assert.equal(settings.singboxPort, 19000);
  assert.equal(settings.wsPath, '/123e4567-vm');
  const config = buildConfig(settings);
  assert.equal(config.inbounds[0].listen_port, 19000);
  assert.equal(config.inbounds[0].listen, '127.0.0.1');
  assert.equal(config.inbounds[1].token, 'private-token');
  assert.equal(buildConfig(settingsFromEnv({ UUID })).inbounds.length, 1);
  assert.equal(redact('private-token tskey-auth-private', env), '[redacted] [redacted]');
  assert.deepEqual(childEnvironment(env), { UUID, PORT: '18080', SINGBOX_PORT: '19000', PATH: '/bin' });
  for (const changes of [{ UUID: 'invalid' }, { PORT: '0' }, { PORT: '65536' },
    { SINGBOX_PORT: 'no' }, { PORT: '19999' }]) {
    assert.throws(() => settingsFromEnv({ UUID, ...changes }));
  }
});

function httpStatus(server, path) {
  return new Promise((resolve, reject) => {
    const req = request({ host: '127.0.0.1', port: server.address().port, path }, response => {
      response.resume();
      resolve(response.statusCode);
    });
    req.on('error', reject);
    req.end();
  });
}

test('health indicates readiness and WS paths never return a 200 HTML page', async t => {
  const runtime = { ready: false };
  const server = createGateway(settingsFromEnv({ UUID }), runtime);
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(() => new Promise(resolve => server.close(resolve)));
  assert.equal(await httpStatus(server, '/healthz'), 503);
  runtime.ready = true;
  assert.equal(await httpStatus(server, '/healthz'), 204);
  assert.equal(await httpStatus(server, '/123e4567-vm'), 426);
  assert.equal(await httpStatus(server, '/wrong'), 404);
});

test('raw WebSocket Upgrade, early data and bidirectional bytes reach the backend', async t => {
  const early = Buffer.from([0x82, 4, 1, 2, 3, 4]);
  const expectedHead = Buffer.from('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n');
  const backend = createServer();
  const backendSockets = new Set();
  backend.on('connection', socket => {
    backendSockets.add(socket);
    socket.on('close', () => backendSockets.delete(socket));
  });
  let header;
  let body;
  backend.on('upgrade', (req, socket, head) => {
    header = req.headers['sec-websocket-protocol'];
    body = head;
    socket.on('error', () => {});
    socket.write(Buffer.concat([expectedHead, head]));
    socket.on('data', data => socket.write(data));
  });
  backend.listen(0, '127.0.0.1');
  await once(backend, 'listening');
  const runtime = { ready: true };
  const settings = { ...settingsFromEnv({ UUID }), singboxPort: backend.address().port };
  const gateway = createGateway(settings, runtime);
  gateway.listen(0, '127.0.0.1');
  await once(gateway, 'listening');
  const client = connect(gateway.address().port, '127.0.0.1');
  t.after(async () => {
    client.destroy();
    gateway.destroyConnections();
    for (const socket of backendSockets) socket.destroy();
    await new Promise(resolve => gateway.close(resolve));
    await new Promise(resolve => backend.close(resolve));
  });
  const response = [];
  client.on('data', data => response.push(data));
  await once(client, 'connect');
  client.write(Buffer.concat([Buffer.from('GET /123e4567-vm?ed=2048 HTTP/1.1\r\nHost: public.test\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Protocol: early-data-token\r\n\r\n'), early]));
  const deadline = Date.now() + 3000;
  while (Buffer.concat(response).length < expectedHead.length + early.length) {
    assert.ok(Date.now() < deadline, 'upgrade response timed out');
    await new Promise(resolve => setTimeout(resolve, 5));
  }
  assert.deepEqual(Buffer.concat(response), Buffer.concat([expectedHead, early]));
  assert.equal(header, 'early-data-token');
  assert.deepEqual(body, early);
  response.length = 0;
  client.write('proxy-data');
  while (Buffer.concat(response).length < 10) {
    assert.ok(Date.now() < deadline, 'proxy data timed out');
    await new Promise(resolve => setTimeout(resolve, 5));
  }
  assert.equal(Buffer.concat(response).toString(), 'proxy-data');
});
