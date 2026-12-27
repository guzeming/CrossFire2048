'use strict';
const $ = id => document.getElementById(id);
const ruleLabels = {FreezeSeconds:'购买准备 / 秒', RoundSeconds:'回合时长 / 秒', BombSeconds:'安装后爆炸 / 秒', PlantSeconds:'安装 C4 / 秒', DefuseSeconds:'无拆弹器 / 秒', KitSeconds:'有拆弹器 / 秒', ResultSeconds:'回合结算 / 秒', HalfRounds:'半场回合数', StartingMoney:'起始金钱', MaxMoney:'金钱上限'};
let token, data, guide, rules, documents = {}, selected = 0, busy = false, previewing = false;
const dirty = name => documents[name] && JSON.stringify(name === 'AssistantGuide.json' ? guide : rules) !== documents[name].baseline;
const isDirty = () => dirty('AssistantGuide.json') || dirty('DemolitionRules.json');
const element = (tag, text, className) => { const node = document.createElement(tag); if (text != null) node.textContent = text; if (className) node.className = className; return node; };
async function request(url, options) { const res = await fetch(url, options); const body = await res.json(); if (!res.ok) throw Error(body.error || '请求失败：' + res.status); return body; }
function post(url, body) { return request(url, {method:'POST', headers:{'Content-Type':'application/json','X-Config-Token':token}, body:JSON.stringify(body)}); }
function status(text, kind = '') { $('status').textContent = text; $('status').className = kind; }
function controls() {
  document.querySelectorAll('button,input,textarea').forEach(node => { node.disabled = busy || previewing || !data; });
  $('reload').disabled = busy || previewing;
  $('save').disabled = busy || previewing || !data; // Also exports unchanged source when the Unity copy is missing/out of sync.
  $('ask').disabled = busy || !data || previewing;
  if (guide) $('delete').disabled = busy || previewing || data.requiredIds.includes(guide.facts[selected]?.id);
}
function markDirty() {
  status(isDirty() ? '有未保存的修改 · 试问使用当前草稿' : '资料已加载 · 可以编辑、试问或导出到项目', isDirty() ? 'dirty' : '');
  $('save').textContent = isDirty() ? '保存并导出项目 ●' : '保存并导出项目 ↗';
  $('guide-count').textContent = guide.facts.length;
  $('answer-source').textContent = '草稿已变化 · 请重新试问';
  controls();
}
function tab(id) {
  document.querySelectorAll('.panel').forEach(p => { p.hidden = p.id !== id; });
  document.querySelectorAll('[data-tab]').forEach(b => { b.classList.toggle('active', b.dataset.tab === id); b.setAttribute('aria-current', b.dataset.tab === id ? 'page' : 'false'); });
  history.replaceState(null, '', '#tab-' + id);
  window.scrollTo(0,0);
}
function renderList() {
  const q = $('search').value.trim().toLowerCase(), list = $('fact-list'); list.replaceChildren();
  guide.facts.forEach((f, index) => {
    if (q && ![f.id,f.title,f.keywords,f.text].join(' ').toLowerCase().includes(q)) return;
    const button = element('button'); button.type = 'button'; button.classList.toggle('selected', index === selected);
    button.append(element('strong', f.title || '未命名知识'), element('small', f.id));
    button.onclick = () => { selected = index; renderList(); renderFact(); };
    list.append(button);
  });
  if (!list.children.length) list.append(element('p','没有匹配的知识条目','empty'));
}
function renderFact() {
  const fact = guide.facts[selected]; if (!fact) return;
  const required = data.requiredIds.includes(fact.id);
  for (const key of ['id','title','source','keywords','text']) $('fact-' + key).value = fact[key];
  $('fact-id').readOnly = required;
  $('fact-badge').textContent = required ? '内置条目 · ID 固定' : '自定义知识';
  $('char-count').textContent = fact.text.length + ' / 2500';
  $('fact-note').textContent = required ? '保留准确的按键名称、规则和数值描述。' : '标题与关键词越具体，越容易被正确检索。';
  controls();
}
function renderRules() {
  $('rules-fields').replaceChildren();
  for (const [key, labelText] of Object.entries(ruleLabels)) {
    const label = element('label',labelText), input = document.createElement('input');
    input.type = 'number'; input.value = rules[key]; input.required = true;
    input.step = ['HalfRounds','StartingMoney','MaxMoney'].includes(key) ? '1' : 'any'; input.min = key.endsWith('Money') ? '0' : '0.01';
    input.readOnly = key === 'HalfRounds'; input.id = 'rule-' + key; input.setAttribute('aria-label', labelText);
    input.oninput = () => { rules[key] = input.value === '' ? null : input.valueAsNumber; markDirty(); renderSources(); };
    label.append(input); $('rules-fields').append(label);
  }
}
function card(fact, score) {
  const card = element('article',null,'source-card');
  card.append(element('h4',fact.title), element('p',fact.text), element('small', (score != null ? '检索分数 ' + score + ' · ' : '') + fact.source));
  return card;
}
function renderSources() {
  const q = $('source-search').value.trim().toLowerCase(); $('source-list').replaceChildren();
  for (const fact of data.facts) {
    if (q && ![fact.title,fact.text,fact.source].join(' ').toLowerCase().includes(q)) continue;
    const c = card(fact);
    if (fact.source.startsWith('Config/Weapons') || fact.source.startsWith('Config/Modes')) {
      const a = element('a','打开对应数据表 ↗'); a.href = '/?file=' + (fact.source.startsWith('Config/Weapons') ? 'Weapons.json' : 'Modes.json'); c.append(a);
    } else if (fact.id === 'demolition.timers') {
      c.append(element('small', dirty('DemolitionRules.json') ? '上方规则已有草稿修改；试问使用草稿，保存后刷新此摘要。' : '在本页上方编辑回合与经济参数。'));
    } else c.append(element('small', '由游戏资源或共享代码生成 · 本页只读'));
    $('source-list').append(c);
  }
  if (!$('source-list').children.length) $('source-list').append(element('p','没有匹配的数值资料','empty'));
}
function renderState() {
  $('state-fields').replaceChildren();
  for (const binding of data.bindings) {
    const label = element('label'), heading = element('span',binding.label), input = element('input');
    heading.append(element('code',binding.key)); input.id = 'state-' + binding.key; input.value = binding.sample; input.maxLength = 400;
    input.oninput = () => { $('answer-source').textContent = '示例状态已变化 · 请重新试问'; };
    label.append(heading,input,element('small','读取来源：' + binding.source)); $('state-fields').append(label);
  }
}
function context() {
  const result = {version:1};
  for (const binding of data.bindings) result[binding.key] = $('state-' + binding.key).value.trim() || '未读取';
  result.equippedWeapons = $('state-equippedWeapons').value.split(/[、,，]/).map(s => s.trim()).filter(Boolean);
  return result;
}
async function load() {
  if (busy || (isDirty() && !confirm('重新加载会放弃未保存的知识与规则修改，继续？'))) return;
  busy = true; controls(); status('正在读取项目知识…');
  try {
    const [catalog, incoming] = await Promise.all([request('/api/catalog'),request('/api/assistant')]);
    token = catalog.token; data = incoming; documents = {};
    for (const doc of data.documents) documents[doc.name] = {...doc, baseline:JSON.stringify(JSON.parse(doc.content))};
    guide = JSON.parse(documents['AssistantGuide.json'].content); rules = JSON.parse(documents['DemolitionRules.json'].content); selected = 0;
    $('guide-count').textContent = guide.facts.length; $('derived-count').textContent = data.facts.length;
    $('model-name').textContent = data.model; $('persona').textContent = data.persona;
    renderList(); renderFact(); renderRules(); renderSources(); renderState();
    $('answer').textContent = '输入问题，查看助手能否找到答案。'; $('answer-source').textContent = '等待试问'; $('matches').replaceChildren(); $('prompt').textContent = '';
    status(data.exported ? '项目资料与 Unity 导出一致 · 所有读取均在本机完成' : '源文件与 Unity 资源尚未同步 · 点击保存并导出项目', data.exported ? '' : 'dirty');
    $('save').textContent = '保存并导出项目 ↗';
  } catch (error) { status(error.message,'error'); }
  finally { busy = false; controls(); }
}
function valid() {
  for (const input of $('rules-fields').querySelectorAll('input')) if (!input.checkValidity()) { tab('sources'); input.reportValidity(); return false; }
  for (let i = 0; i < guide.facts.length; i++) {
    const f = guide.facts[i];
    if (['id','title','source','keywords','text'].some(k => !f[k]?.trim())) { selected = i; tab('knowledge'); renderList(); renderFact(); $('fact-form').reportValidity(); status('知识条目的字段不能为空','error'); return false; }
  }
  return true;
}
async function save() {
  if (busy || !data || !valid()) return;
  busy = true; controls(); status('正在保存并导出项目…'); const completed = [];
  try {
    for (const name of ['AssistantGuide.json','DemolitionRules.json']) {
      const doc = documents[name];
      const result = await post('/api/assistant/document',{name,revision:doc.revision,content:JSON.stringify(name === 'AssistantGuide.json' ? guide : rules)});
      documents[name] = {...result,baseline:JSON.stringify(JSON.parse(result.content))}; completed.push(name);
    }
    const fresh = await request('/api/assistant'); data.facts = fresh.facts; renderSources();
    $('save').textContent = '保存并导出项目 ↗'; status('已保存并导出 2 个配置文件 · Unity 导入完成后，新一轮对话读取更新后的资料');
  } catch (error) { status((completed.length ? completed.join('、') + ' 已保存；其余操作失败：' : '') + error.message,'error'); }
  finally { busy = false; controls(); }
}
async function ask() {
  if (busy || previewing || !data || !valid() || !$('question-form').reportValidity()) return;
  previewing = true; controls(); $('answer-source').textContent = '检查中…';
  try {
    const result = await post('/api/assistant/preview',{question:$('question').value,guideContent:JSON.stringify(guide),rulesContent:JSON.stringify(rules),context:context()});
    $('answer').textContent = result.answer; $('answer-source').textContent = result.answerSource === 'game_data' ? '游戏资料直接回答' : '模型提示词预览';
    $('prompt').textContent = result.prompt; $('matches').replaceChildren(...result.matches.map(m => card(m.fact,m.score)));
    if (!result.matches.length) $('matches').append(element('p','没有文字资料命中；当前状态问题可以直接读取状态字段。','empty'));
    $('preview-note').textContent = '使用当前草稿与示例状态。此结果来自实际资料回答代码；网页未运行大模型或语音。';
  } catch (error) { $('answer').textContent = error.message; $('answer-source').textContent = '检查失败'; }
  finally { previewing = false; controls(); }
}
document.querySelectorAll('[data-tab]').forEach(b => { b.onclick = () => tab(b.dataset.tab); });
for (const key of ['id','title','source','keywords','text']) $('fact-' + key).oninput = e => {
  guide.facts[selected][key] = e.target.value; $('char-count').textContent = guide.facts[selected].text.length + ' / 2500'; renderList(); markDirty();
};
$('fact-form').onsubmit = e => e.preventDefault();
$('search').oninput = () => { if (guide) renderList(); }; $('source-search').oninput = () => { if (data) renderSources(); };
$('add').onclick = () => {
  if (guide.facts.length >= 64) { status('最多可保存 64 条文字知识','error'); return; }
  guide.facts.push({id:'custom.' + crypto.randomUUID().slice(0,8),title:'新知识',keywords:'',source:'项目手工维护',text:''});
  selected = guide.facts.length - 1; $('search').value = ''; renderList(); renderFact(); markDirty(); $('fact-title').focus();
};
$('delete').onclick = () => {
  if (data.requiredIds.includes(guide.facts[selected].id) || !confirm('删除这条自定义知识？保存后生效。')) return;
  guide.facts.splice(selected,1); selected = Math.min(selected,guide.facts.length-1); renderList(); renderFact(); markDirty();
};
$('try-fact').onclick = () => { $('question').value = guide.facts[selected].title; tab('preview'); $('question').focus(); };
$('edit-state').onclick = () => tab('state');
document.querySelectorAll('[data-question]').forEach(b => { b.onclick = () => { $('question').value = b.dataset.question; ask(); }; });
$('question-form').onsubmit = e => { e.preventDefault(); ask(); };
$('reload').onclick = load; $('save').onclick = save;
$('download').onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(guide,null,2)+'\n'],{type:'application/json'}));
  const a = element('a'); a.href = url; a.download = 'AssistantGuide.json'; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url),1000);
};
window.addEventListener('beforeunload',event => { if (isDirty()) { event.preventDefault(); event.returnValue = ''; } });
window.addEventListener('keydown',event => { if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') { event.preventDefault(); save(); } });
const initialTab = location.hash.replace(/^#(?:tab-)?/, '');
tab(['knowledge','sources','state','preview'].includes(initialTab) ? initialTab : 'knowledge');
load();
