// Runs against disposable configuration files, never the working game's balance data.
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const dll = path.resolve(process.argv[2] || path.join(__dirname, 'bin/Debug/net8.0/GameConfigEditor.dll'));

(async () => {
  fs.mkdirSync(path.join(root, '.build-check'), { recursive: true });
  const fixture = fs.mkdtempSync(path.join(root, '.build-check/config-verify-'));
  fs.cpSync(path.join(root, 'GConfig'), path.join(fixture, 'GConfig'), { recursive: true });
  const port = await new Promise(resolve => {
    const socket = net.createServer();
    socket.listen(0, '127.0.0.1', () => { const port = socket.address().port; socket.close(() => resolve(port)); });
  });
  const server = spawn('dotnet', [dll, '--contentRoot', __dirname, '--project-root', fixture, '--port', String(port)], { windowsHide: true, stdio: 'ignore' });
  let spawnError;
  server.on('error', error => { spawnError = error; });
  const base = 'http://127.0.0.1:' + port;
  try {
    let catalog;
    for (let attempt = 0; attempt < 80; attempt++) {
      if (spawnError) throw spawnError;
      try { catalog = await (await fetch(base + '/api/catalog')).json(); break; }
      catch { await new Promise(resolve => setTimeout(resolve, 100)); }
    }
    assert.ok(catalog, 'Configuration server did not start');
    assert.deepEqual(catalog.files, ['Weapons.json', 'Modes.json']);
    assert.equal((await fetch(base)).status, 200);
    const retired = ['BattleWeapon.json', 'Modes/training.json', 'Modes/battle.json'];
    for (const name of ['../README.md', ...retired])
      assert.equal((await fetch(base + '/api/document?name=' + encodeURIComponent(name))).status, 404);

    for (const name of catalog.files) {
      const original = await (await fetch(base + '/api/document?name=' + name)).json();
      const data = JSON.parse(original.content);
      const key = name === 'Weapons.json' ? 'weapons' : 'modes';
      const rows = data[key];
      const index = rows.findIndex(row => row.id === (key === 'weapons' ? 'battle_m4' : 'battle'));
      assert.ok(index >= 0, 'Migrated battle record missing from ' + name);
      assert.equal(rows[index].configId, key === 'weapons' ? 38 : 2);
      assert.equal(Math.min(...rows.map(row => row.configId)), 1);
      assert.equal(new Set(rows.map(row => row.configId)).size, rows.length);
      assert.equal(rows.length, key === 'weapons' ? 38 : 2);
      async function save(content, revision = original.revision, token = catalog.token) {
        return fetch(base + '/api/document', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Config-Token': token }, body: JSON.stringify({ name, content, revision }) });
      }
      async function reject(change, message) {
        const copy = structuredClone(data); change(copy[key]);
        assert.equal((await save(JSON.stringify(copy))).status, 400, message);
      }
      assert.equal((await save(original.content, original.revision, 'wrong')).status, 403);
      assert.equal((await save('null')).status, 400);
      assert.equal((await save(JSON.stringify({[key]: []}))).status, 400);
      await reject(rows => { rows[0] = null; }, 'Null row accepted');
      for (const configId of [0, -1, 1.5, 999, '1', null])
        await reject(rows => { rows[0].configId = configId; }, 'Invalid or reassigned numeric ID accepted');
      await reject(rows => { delete rows[0].configId; }, 'Missing numeric ID accepted');
      await reject(rows => { rows[0].id = 'renamed'; }, 'Stable key changed');
      await reject(rows => { rows[1].configId = rows[0].configId; }, 'Duplicate ID accepted');
      await reject(rows => { rows[1].id = rows[0].id; }, 'Duplicate key accepted');
      await reject(rows => { [rows[0].configId, rows[1].configId] = [rows[1].configId, rows[0].configId]; }, 'IDs reassigned');
      if (key === 'weapons') await reject(rows => { rows[index].cycleTime = -1; }, 'Invalid weapon parameters accepted');
      else await reject(rows => { rows[index].components = ['world', 'clock', 'unknown']; }, 'Unknown component accepted');
      assert.equal(fs.readFileSync(path.join(fixture, 'GConfig', name), 'utf8'), original.content);

      const changed = structuredClone(data);
      if (key === 'weapons') changed[key][index].damage += 1;
      else changed[key][index].respawnDelay += 1;
      changed[key].reverse();
      const saved = await save(JSON.stringify(changed));
      assert.equal(saved.status, 200);
      const result = await saved.json();
      assert.deepEqual(JSON.parse(result.content), changed);
      assert.equal(fs.readFileSync(path.join(fixture, 'GConfig', name), 'utf8'), result.content);
      assert.equal(fs.readFileSync(path.join(fixture, 'Assets/Resources/Config', name), 'utf8'), result.content);
      const reloaded = await (await fetch(base + '/api/document?name=' + name)).json();
      assert.deepEqual(JSON.parse(reloaded.content), changed);
      assert.equal((await save(original.content)).status, 409, 'Stale edit overwrote newer table');
    }
    for (const name of retired)
      assert.ok(!fs.existsSync(path.join(fixture, 'Assets/Resources/Config', name)), 'Retired config was exported');
    console.log('CONFIG_TABLES_PASS: 2 tables, migrated records, stable IDs, isolated save/export, stale-write protection');
  } finally { server.kill(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
