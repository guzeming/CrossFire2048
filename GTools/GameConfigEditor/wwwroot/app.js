'use strict';
const $ = id => document.getElementById(id);
const tables = {
  'Weapons.json': '武器表', 'Modes.json': '玩法表'
};
const tableDescriptions = {'Weapons.json': '武器属性与数值', 'Modes.json': '玩法规则与补给'};
const recordNames = {training: '训练场', battle: '联机测试场', battle_m4: '联机测试步枪'};
const weaponDefaults = {modelId: '', cycleTime: 0, range: 0, damage: 0, rangeModifier: 0, automatic: true, silenced: false, pelletCount: 1, spreadAngle: 0, magazineSize: 30, reserveAmmo: 90, reloadDuration: 2.5};
const modeDefaults = {version: 1, components: ['world', 'clock', 'respawn', 'supply'], respawnDelay: 3, infiniteAmmoReserve: false, infiniteThrowables: false, autoRechargeTaser: false};
const fields = {
  configId: {label: 'ID', readonly: true, className: 'id-column'},
  name: {label: '名称', readonly: true, className: 'name-column'},
  id: {label: '配置标识', readonly: true, className: 'resource-column'},
  modelId: {label: '模型资源', className: 'resource-column'},
  damage: {label: '伤害', min: 0}, cycleTime: {label: '射击间隔 / 秒', min: .02},
  magazineSize: {label: '弹匣容量', min: 1, integer: true}, reserveAmmo: {label: '备用弹药', min: 0, integer: true},
  reloadDuration: {label: '换弹时间 / 秒', min: .1}, range: {label: '射程 / 米', min: 0},
  rangeModifier: {label: '距离衰减系数', min: 0, max: 1}, automatic: {label: '自动射击'}, silenced: {label: '消音'},
  pelletCount: {label: '弹丸数量', min: 1, integer: true}, spreadAngle: {label: '散射角度 / °', min: 0, max: 15},
  version: {label: '配置版本', readonly: true}, respawnDelay: {label: '重生延迟 / 秒', min: 0},
  infiniteAmmoReserve: {label: '无限备弹'}, infiniteThrowables: {label: '无限投掷物'}, autoRechargeTaser: {label: '电击枪自动充能'},
  components: {label: '玩法组件', className: 'components-column'}
};
const weaponOrder = ['configId', 'name', 'damage', 'cycleTime', 'magazineSize', 'reserveAmmo', 'reloadDuration', 'range', 'rangeModifier', 'automatic', 'silenced', 'pelletCount', 'spreadAngle', 'id', 'modelId'];
const modeOrder = ['configId', 'name', 'respawnDelay', 'infiniteAmmoReserve', 'infiniteThrowables', 'autoRechargeTaser', 'components', 'id', 'version'];
let token, fileName, revision, documentData, baseline, weaponNames = {}, busy = false;
let columns = [], visibleRows = [], sortKey = 'configId', sortDirection = 1;
const changed = new Set(), invalid = new Map();
const isDirty = () => changed.size > 0 || invalid.size > 0;
const records = data => data.weapons || data.modes;
const defaults = () => fileName === 'Modes.json' ? modeDefaults : weaponDefaults;
const equal = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const cellKey = (index, key) => index + ':' + key;

async function request(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw Error(data.error || '操作失败：' + response.status);
  return data;
}
function status(message, error = false) {
  $('status').textContent = message;
  $('status').className = error ? 'error' : '';
}
function rowName(row) {
  return recordNames[row.id] || weaponNames[row.id] || weaponNames[row.modelId] || row.id;
}
function valueOf(row, key) {
  return key === 'name' ? rowName(row) : row[key] ?? defaults()[key] ?? '';
}
function showJSON() {
  if ($('json-details').open && documentData) $('json').textContent = JSON.stringify(documentData, null, 2);
}
function updateControls() {
  for (const control of document.querySelectorAll('main button, main input')) control.disabled = busy;
  $('search').disabled = busy || !documentData;
  $('reload').disabled = busy || !documentData;
  $('save').disabled = busy || !isDirty() || invalid.size > 0;
  $('sheet').setAttribute('aria-busy', String(busy));
}
function editStatus() {
  if (invalid.size) status(invalid.size + ' 个单元格的值无效，请修正后保存', true);
  else if (changed.size) status(changed.size + ' 个单元格已修改 · 尚未保存');
  else status('所有修改已保存');
  updateControls();
  showJSON();
}
function columnClass(key, sample) {
  return fields[key]?.className || (typeof sample === 'boolean' ? 'bool-column' : '');
}
function renderHeaders() {
  const row = document.createElement('tr');
  for (const key of columns) {
    const th = document.createElement('th');
    th.scope = 'col';
    th.className = columnClass(key, valueOf(records(documentData)[0], key));
    th.setAttribute('aria-sort', key === sortKey ? (sortDirection === 1 ? 'ascending' : 'descending') : 'none');
    const button = document.createElement('button');
    button.className = 'sort';
    button.title = '按' + (fields[key]?.label || key) + '排序';
    button.textContent = fields[key]?.label || key;
    if (key === sortKey) {
      const arrow = document.createElement('span'); arrow.className = 'arrow'; arrow.textContent = sortDirection === 1 ? '↑' : '↓'; button.append(arrow);
    }
    const note = document.createElement('small'); note.textContent = key === 'name' ? '名称' : key;
    button.append(note);
    button.onclick = () => { sortDirection = sortKey === key ? -sortDirection : 1; sortKey = key; renderHeaders(); renderRows(); };
    th.append(button); row.append(th);
  }
  $('columns').replaceChildren(row);
}
function parseInput(input, original) {
  if (typeof original === 'boolean') return input.checked;
  if (typeof original === 'number') {
    const value = input.valueAsNumber;
    if (!input.value.trim() || !Number.isFinite(value) || !input.checkValidity()) throw Error('请输入有效数值');
    return value;
  }
  if (Array.isArray(original)) return input.value.split(',').map(s => s.trim()).filter(Boolean);
  return input.value;
}
function changeCell(input, td, index, key, original) {
  const identity = cellKey(index, key), row = records(documentData)[index], source = records(baseline)[index];
  try {
    const value = parseInput(input, original);
    if (equal(value, valueOf(source, key))) {
      if (Object.hasOwn(source, key)) row[key] = structuredClone(source[key]);
      else delete row[key];
      changed.delete(identity);
    } else { row[key] = value; changed.add(identity); }
    invalid.delete(identity);
  } catch { invalid.set(identity, input.value); }
  td.classList.toggle('edited', changed.has(identity));
  td.classList.toggle('invalid', invalid.has(identity));
  input.setAttribute('aria-invalid', String(invalid.has(identity)));
  editStatus();
}
function renderRows() {
  const query = $('search').value.trim().toLocaleLowerCase();
  visibleRows = records(documentData).map((row, index) => ({row, index})).filter(({row}) =>
    [row.configId, rowName(row), row.id, row.modelId].some(value => String(value ?? '').toLocaleLowerCase().includes(query)));
  visibleRows.sort((a, b) => {
    const left = valueOf(a.row, sortKey), right = valueOf(b.row, sortKey);
    const result = typeof left === 'number' || typeof left === 'boolean' ? Number(left) - Number(right) : String(left).localeCompare(String(right), 'zh-CN', {numeric: true});
    return result * sortDirection || a.row.configId - b.row.configId;
  });
  const fragment = document.createDocumentFragment();
  for (const {row, index} of visibleRows) {
    const tr = document.createElement('tr');
    for (const key of columns) {
      const td = document.createElement('td'), value = valueOf(row, key), spec = fields[key] || {};
      const identity = cellKey(index, key);
      td.className = columnClass(key, value);
      if (spec.readonly) {
        const text = document.createElement('span'); text.className = 'cell-text readonly'; text.textContent = value; text.title = String(value); td.append(text);
      } else {
        const input = document.createElement('input');
        input.id = 'cell-' + index + '-' + key;
        input.setAttribute('aria-label', 'ID ' + row.configId + ' ' + rowName(row) + ' · ' + (spec.label || key));
        input.type = typeof value === 'boolean' ? 'checkbox' : typeof value === 'number' ? 'number' : 'text';
        if (input.type === 'checkbox') input.checked = value;
        else input.value = invalid.has(identity) ? invalid.get(identity) : Array.isArray(value) ? value.join(', ') : value;
        if (input.type === 'number') {
          input.step = spec.integer ? '1' : 'any'; input.required = true;
          if (spec.min != null) input.min = spec.min;
          if (spec.max != null) input.max = spec.max;
          else if (spec.integer) input.max = '2147483647';
        }
        if (key === 'components') input.title = '组件使用英文逗号分隔：world, clock, respawn, supply';
        input.setAttribute('aria-invalid', String(invalid.has(identity)));
        input.oninput = () => changeCell(input, td, index, key, value);
        input.onkeydown = event => {
          if (event.key === 'Enter') {
            event.preventDefault();
            const next = visibleRows[visibleRows.findIndex(item => item.index === index) + (event.shiftKey ? -1 : 1)];
            const target = next && $('cell-' + next.index + '-' + key);
            if (target) { target.focus(); if (target.type !== 'checkbox') target.select(); }
          } else if (event.key === 'Escape') {
            const initial = valueOf(records(baseline)[index], key);
            if (input.type === 'checkbox') input.checked = initial;
            else input.value = Array.isArray(initial) ? initial.join(', ') : initial;
            changeCell(input, td, index, key, initial);
          }
        };
        td.classList.toggle('edited', changed.has(identity)); td.classList.toggle('invalid', invalid.has(identity));
        td.append(input);
      }
      tr.append(td);
    }
    fragment.append(tr);
  }
  $('rows').replaceChildren(fragment);
  $('empty').hidden = visibleRows.length > 0;
  $('visible-count').textContent = '显示 ' + visibleRows.length + ' / ' + records(documentData).length + ' 条配置 · ' + columns.length + ' 列';
  updateControls();
}
function render() {
  const order = fileName === 'Modes.json' ? modeOrder : weaponOrder;
  const extras = records(documentData).flatMap(Object.keys).filter(key => !order.includes(key));
  columns = [...order, ...new Set(extras)];
  $('path').textContent = 'GConfig / ' + fileName;
  $('title').textContent = tables[fileName] || fileName;
  $('record-count').textContent = records(documentData).length + ' 条';
  for (const button of $('files').children) {
    button.classList.toggle('selected', button.dataset.file === fileName);
    button.setAttribute('aria-current', button.dataset.file === fileName ? 'page' : 'false');
  }
  renderHeaders(); renderRows(); showJSON();
}
async function load(file) {
  if (busy || (isDirty() && !confirm('放弃当前表格未保存的修改？'))) return;
  busy = true; updateControls(); status('正在加载…');
  try {
    const data = await request('/api/document?name=' + encodeURIComponent(file));
    fileName = file; revision = data.revision; documentData = JSON.parse(data.content); baseline = structuredClone(documentData);
    changed.clear(); invalid.clear(); sortKey = 'configId'; sortDirection = 1; $('search').value = '';
    render(); $('sheet').scrollTop = 0; $('sheet').scrollLeft = 0;
    status('所有修改已保存');
  } catch (error) { status(error.message, true); }
  finally { busy = false; updateControls(); }
}
async function save() {
  if (busy || !isDirty() || invalid.size) return;
  busy = true; updateControls(); status('正在保存…');
  try {
    const data = await request('/api/document', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Config-Token': token}, body: JSON.stringify({name: fileName, revision, content: JSON.stringify(documentData, null, 2)})});
    revision = data.revision; documentData = JSON.parse(data.content); baseline = structuredClone(documentData);
    changed.clear(); invalid.clear(); render(); status('已保存并导出 · 重新进入玩法生效');
  } catch (error) { status(error.message, true); }
  finally { busy = false; updateControls(); }
}
$('search').oninput = () => { if (documentData) renderRows(); };
$('reload').onclick = () => load(fileName);
$('save').onclick = save;
$('json-details').ontoggle = showJSON;
window.addEventListener('keydown', event => { if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') { event.preventDefault(); save(); } });
window.addEventListener('beforeunload', event => { if (isDirty()) { event.preventDefault(); event.returnValue = ''; } });
request('/api/catalog').then(data => {
  token = data.token; weaponNames = data.weaponNames || {};
  $('table-count').textContent = data.files.length;
  for (const file of data.files) {
    const button = document.createElement('button'), title = document.createElement('strong'), path = document.createElement('small');
    title.textContent = tables[file] || file; path.textContent = tableDescriptions[file] || file;
    button.append(title, path); button.dataset.file = file; button.onclick = () => load(file); $('files').append(button);
  }
  const requested = new URLSearchParams(location.search).get('file');
  return load(data.files.includes(requested) ? requested : data.files[0]);
}).catch(error => status(error.message, true));
