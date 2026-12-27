"""Opt-in offline component check. No Unity, network test clients, microphone or audio playback."""
import json
import pathlib
import queue
import subprocess
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / '.build-check/niko-text'
OUT.mkdir(parents=True, exist_ok=True)
version = json.loads((ROOT / 'Assets/Resources/Config/AssistantPackage.json').read_text(encoding='utf-8-sig'))['version']
host = ROOT / 'LocalAssistant/hosts' / version / 'Blacktide.LocalAssistant.exe'
guide = json.loads((ROOT / 'GConfig/AssistantGuide.json').read_text(encoding='utf-8-sig'))
context = dict(version=1, page='大厅', selectedMode='训练场', loadoutTeam='T 恐怖分子', agent='专业人士', primaryWeapon='AK-47', displayWeapon='AK-47', previewWeapon='当前不在装备预览页', equippedWeapons=['AK-47'], partyStatus='未取得最新队伍状态', roomStatus='未取得最新房间状态', facts=guide['facts'])
events = queue.Queue()
with (OUT / 'host-stderr.log').open('w', encoding='utf-8') as log:
    process = subprocess.Popen([str(host), str(ROOT / 'LocalAssistant')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True, encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW)
    def read():
        for line in process.stdout:
            try: events.put(json.loads(line))
            except json.JSONDecodeError: pass
        events.put(dict(type='exited'))
    threading.Thread(target=read, daemon=True).start()
    def send(value):
        process.stdin.write(json.dumps(value, ensure_ascii=False) + '\n'); process.stdin.flush()
    def until(kind, timeout, turn=None):
        deadline = time.monotonic() + timeout
        audio = 0
        while time.monotonic() < deadline:
            event = events.get(timeout=max(.1, deadline-time.monotonic()))
            if event['type'] in ('fatal', 'error', 'exited'): raise AssertionError(event)
            if turn is not None and event.get('turn') != turn: continue
            if event['type'] == 'audio': audio += 1
            if event['type'] == kind: return event, audio
        raise TimeoutError(kind)
    try:
        ready, _ = until('ready', 120)
        assert ready.get('textChatVersion', 0) >= 1
        reports = []
        for turn, question in enumerate(['你叫什么名字', '你好，今天心情如何'], 1):
            send(dict(type='text', turn=turn, text=question, speak=False, context=json.dumps(context, ensure_ascii=False)))
            done, audio = until('done', 65, turn)
            assert done['text'].strip() and audio == 0, (done, audio)
            assert '小潮' not in done['text']
            if turn == 1: assert 'niko' in done['text'].lower()
            else: assert done.get('answerSource') == 'model', done
            reports.append(dict(question=question, reply=done['text'], source=done.get('answerSource'), audioChunks=audio))
        (OUT / 'result.json').write_text(json.dumps(dict(passed=True, version=version, turns=reports), ensure_ascii=False, indent=2), encoding='utf-8')
        print('NIKO_TEXT_PASS: identity + real model chat, streaming text, zero audio chunks; ' + version)
    finally:
        if process.poll() is None:
            try: send(dict(type='shutdown')); process.communicate(timeout=8)
            except (OSError, subprocess.TimeoutExpired): process.kill(); process.wait()
