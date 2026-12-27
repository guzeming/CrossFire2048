// Integration checks use a disposable project; never edit the user's game data.
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const root = path.resolve(__dirname,'../..');
const dll = path.resolve(process.argv[2] || path.join(__dirname,'bin/Debug/net8.0/GameConfigEditor.dll'));
(async () => {
  fs.mkdirSync(path.join(root,'.build-check'),{recursive:true});
  const fixture = fs.mkdtempSync(path.join(root,'.build-check/assistant-editor-'));
  fs.cpSync(path.join(root,'GConfig'),path.join(fixture,'GConfig'),{recursive:true});
  fs.mkdirSync(path.join(fixture,'Assets/Resources/Loadout'),{recursive:true});
  fs.copyFileSync(path.join(root,'Assets/Resources/Loadout/EquipmentCatalog.asset'),path.join(fixture,'Assets/Resources/Loadout/EquipmentCatalog.asset'));
  const port = await new Promise(resolve => { const socket = net.createServer(); socket.listen(0,'127.0.0.1',() => { const port = socket.address().port; socket.close(() => resolve(port)); }); });
  const server = spawn('dotnet',[dll,'--contentRoot',__dirname,'--project-root',fixture,'--port',String(port)],{windowsHide:true,stdio:'ignore'});
  let spawnError; server.on('error',e => { spawnError = e; });
  const base = 'http://127.0.0.1:' + port;
  try {
    let catalog;
    for (let attempt=0;attempt<80;attempt++) {
      if (spawnError) throw spawnError;
      try { catalog = await (await fetch(base+'/api/catalog')).json(); break; } catch { await new Promise(r => setTimeout(r,100)); }
    }
    assert.ok(catalog);
    const get = async () => { const response = await fetch(base+'/api/assistant'); const data = await response.json(); assert.equal(response.status,200,JSON.stringify(data)); return data; };
    const initial = await get();
    const docs = Object.fromEntries(initial.documents.map(doc => [doc.name,doc]));
    const guide = JSON.parse(docs['AssistantGuide.json'].content), rules = JSON.parse(docs['DemolitionRules.json'].content);
    const context = Object.fromEntries(initial.bindings.map(b => [b.key,b.sample])); context.version=1; context.equippedWeapons=['AK-47','Glock-18'];
    const post = (endpoint,body,token=catalog.token) => fetch(base+endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Config-Token':token},body:JSON.stringify(body)});
    const preview = async (question,extra={}) => {
      const res = await post('/api/assistant/preview',{question,context,...extra}); const result = await res.json(); assert.equal(res.status,200,JSON.stringify(result)); return result;
    };
    assert.equal(initial.requiredIds.length,12);
    assert.ok(initial.facts.length>30);
    assert.ok(initial.facts.find(f=>f.id==='agents').text.includes('T：专业人士'));
    assert.match((await preview('训练场 AK-47 伤害多少')).answer,/基础伤害36/);
    assert.match((await preview('爆破模式 AK-47 伤害多少')).answer,/基础伤害30/);
    assert.match((await preview('我现在选的角色是什么')).answer,/专业人士/);
    assert.match((await preview('我现在选的角色是什么',{context:{...context,agent:'SAS'}})).answer,/SAS/);
    assert.match((await preview('我现在的队伍是谁')).answer,/未取得最新队伍状态/);
    assert.equal((await preview('你好')).answerSource,'model_preview');
    guide.facts.find(f=>f.id==='menu.training').text='测试资料：打开模式选择器，然后选择训练场。';
    guide.facts.push({id:'custom.signal',title:'信号台',keywords:'信号台 联络频道',source:'测试资料',text:'测试信号台使用绿色指示灯。'});
    assert.match((await preview('怎么进入训练场',{guideContent:JSON.stringify(guide)})).answer,/测试资料/);
    assert.match((await preview('信号台是什么',{guideContent:JSON.stringify(guide)})).answer,/绿色指示灯/);
    assert.match((await preview('拆弹器拆除要几秒',{rulesContent:JSON.stringify({...rules,KitSeconds:7})})).answer,/有拆弹器7秒/);
    const save = (name,content,revision=docs[name]?.revision,token=catalog.token) => post('/api/assistant/document',{name,content,revision},token);
    assert.equal((await save('AssistantGuide.json',JSON.stringify(guide),undefined,'bad-token')).status,403);
    assert.equal((await save('../outside.json','{}','x')).status,400);
    assert.equal((await save('AssistantGuide.json','{')).status,400);
    assert.equal((await save('AssistantGuide.json',JSON.stringify({facts:[null]}))).status,400);
    assert.equal((await save('AssistantGuide.json',JSON.stringify({facts:guide.facts.filter(f=>f.id!=='menu.training')}))).status,400);
    assert.equal((await save('AssistantGuide.json',JSON.stringify({facts:[...guide.facts,guide.facts[0]]}))).status,400);
    assert.equal((await save('AssistantGuide.json',JSON.stringify({facts:[...guide.facts,{...guide.facts[0],id:'demolition.timers'}]}))).status,400);
    assert.equal((await save('AssistantGuide.json',JSON.stringify({facts:[...guide.facts,{...guide.facts[0],id:'custom.huge',text:'字'.repeat(2501)}]}))).status,400);
    assert.equal((await save('DemolitionRules.json',JSON.stringify({...rules,KitSeconds:-1}))).status,400);
    assert.equal((await save('DemolitionRules.json',JSON.stringify({...rules,HalfRounds:13}))).status,400);
    assert.equal((await save('DemolitionRules.json','{}')).status,400);
    const res = await save('AssistantGuide.json',JSON.stringify(guide)); assert.equal(res.status,200); const saved=await res.json();
    assert.deepEqual(JSON.parse(saved.content),guide);
    assert.equal(fs.readFileSync(path.join(fixture,'GConfig/AssistantGuide.json'),'utf8'),saved.content);
    assert.equal(fs.readFileSync(path.join(fixture,'Assets/Resources/Config/AssistantGuide.json'),'utf8'),saved.content);
    assert.equal((await save('AssistantGuide.json',docs['AssistantGuide.json'].content)).status,409);
    assert.match((await preview('怎么进入训练场')).answer,/测试资料/);
    assert.match((await preview('信号台是什么')).answer,/绿色指示灯/);
    const savedRules = await save('DemolitionRules.json',JSON.stringify({...rules,KitSeconds:7})); assert.equal(savedRules.status,200);
    assert.match((await preview('拆弹器拆除要几秒')).answer,/有拆弹器7秒/);
    const fresh = await get(); assert.equal(fresh.exported,true);
    assert.equal(JSON.parse(fresh.documents.find(d=>d.name==='AssistantGuide.json').content).facts.length,guide.facts.length);
    assert.match(fresh.facts.find(f=>f.id==='demolition.timers').text,/有拆弹器7秒/);
    const badHost = await new Promise((resolve,reject) => require('node:http').get(base+'/api/assistant',{headers:{Host:'evil.example'}},res => { res.resume(); resolve(res.statusCode); }).on('error',reject)); assert.equal(badHost,403);
    assert.equal((await post('/api/assistant/preview',{question:'test',context},'bad')).status,403);
    for (const file of ['assistant.html','assistant.css','assistant.js']) assert.equal((await fetch(base+'/'+file)).status,200);
    const report={result:'PASS',fixture,knowledgeTopics:guide.facts.length,derivedFacts:initial.facts.length,checks:'isolated save/reload/export, actual answer routing, draft facts, custom knowledge, numeric edits, sample state, limits, token, host, whitelist, stale writes'};
    fs.writeFileSync(path.join(root,'.build-check/assistant-editor-result.json'),JSON.stringify(report,null,2));
    console.log('ASSISTANT_EDITOR_VERIFY_PASS '+JSON.stringify(report));
  } finally { server.kill(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
