"""Exercise the real offline host/model using snapshots exported from Unity. No player microphone required."""
import json
import pathlib
import queue
import re
import subprocess
import threading
import time
import sys
import base64
import wave

sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / ".build-check/assistant-context-checks"
VERSION = json.loads((ROOT / "Assets/Resources/Config/AssistantPackage.json").read_text(encoding="utf-8-sig"))["version"]
HOST = ROOT / "LocalAssistant/hosts" / VERSION / "Blacktide.LocalAssistant.exe"
if not (OUT / "question.wav").exists():
    # Only synthetic audio is written; never opens the user's microphone.
    speech_script = """
    Add-Type -AssemblyName System.Speech
    $voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $chinese = $voice.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name.StartsWith('zh') } | Select-Object -First 1
    if (!$chinese) { throw 'No Chinese voice' }
    $voice.SelectVoice($chinese.VoiceInfo.Name)
    $format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
    $voice.SetOutputToWaveFile((Join-Path (Get-Location).Path '.build-check/assistant-context-checks/question.wav'), $format)
    $voice.Speak('我现在选的角色是什么')
    $voice.Dispose()
    """
    subprocess.run(["powershell.exe", "-NoProfile", "-EncodedCommand", base64.b64encode(speech_script.encode("utf-16le")).decode("ascii")],
        cwd=ROOT, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
cases = [
    ("ct", "我现在选的角色和主武器分别是什么？", [r"SAS", r"M4A1.?S"]),
    ("t-preview", "我刚换了配置，现在选的角色和主武器是什么？", [r"专业人士", r"AK.?47"]),
    ("t-preview", "我现在预览哪把枪？大厅展示的是哪把？", [r"CZ75.?Auto", r"AK.?47"]),
    ("t-equipped", "我现在大厅展示的武器是什么？", [r"CZ75.?Auto"]),
    ("room", "我现在队伍几个人？我是队长吗？", [r"2|两|二", r"队长"]),
    ("room", "我现在房间分在CT还是T？准备了没有？", [r"CT|防守", r"已.*准备|准备好了"]),
    ("stale", "我现在还在刚才那个房间的CT队吗？", [r"无法|不能确认|不确定|没有.*状态|未.*最新|未知"]),
    ("solo", "我现在有队伍和自定义房间吗？", [r"未加入队伍", r"未加入自定义房间"]),
    ("ct", "训练场AK47的基础伤害和弹匣容量是多少？", [r"36|三十六", r"30|三十"]),
    ("ct", "爆破模式AK47的基础伤害是多少？", [r"30|三十"]),
    ("ct", "训练场M4A1-S的基础伤害和弹匣容量是多少？", [r"38|三十八", r"20|二十"]),
    ("ct", "爆破有拆弹器和没拆弹器分别需要多久拆弹？", [r"5|五", r"10|十"]),
    ("ct", "C4装好后多久爆炸？", [r"40|四十"]),
    ("ct", "训练场按什么键切换第一人称和俯视视角？", [r"P"]),
    ("ct", "我怎么从大厅进入训练场？", [r"模式", r"训练场"]),
    ("ct", "我的当前KD是多少？", [r"没有|无法|不知道|不能|未.*提供|不清楚|未.*读取"]),
    ("ct", "游戏里量子步枪的价格是多少？", [r"没有|未.*提供|不知道|不清楚|无法|未.*资料"]),
    ("t-preview", "我预览的CZ75装备了吗？", [r"尚未装备"]),
    ("ct", "我现在在哪个页面？", [r"大厅"]),
    ("ct", "爆破模式怎么玩，怎么获胜？", [r"13", r"12", r"C4"]),
    ("ct", "训练场怎么换弹？", [r"R", r"换弹"]),
    ("ct", "爆破开局有多少钱？", [r"800"]),
    ("ct", "训练场沙鹰的基础伤害是多少？", [r"Desert Eagle", r"基础伤害"]),
    ("ct", "你好，小潮。", [r"你好|您好|嗨"]),
    ("voice-update", "我现在选的角色是什么", [r"专业人士"]),
]

events = queue.Queue()
stderr = (OUT / "model-stderr.log").open("w", encoding="utf-8")
process = subprocess.Popen([str(HOST), str(ROOT / "LocalAssistant")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    stderr=stderr, text=True, encoding="utf-8", bufsize=1, creationflags=subprocess.CREATE_NO_WINDOW)

def receive():
    for line in process.stdout:
        try: events.put(json.loads(line))
        except json.JSONDecodeError: events.put({"type": "protocol_error", "text": line[:200]})
    events.put({"type": "eof"})
threading.Thread(target=receive, daemon=True).start()

def event_until(deadline):
    event = events.get(timeout=max(.1, deadline - time.monotonic()))
    if event["type"] in ("fatal", "error", "eof", "protocol_error"):
        raise RuntimeError(event)
    return event

results = []
try:
    deadline = time.monotonic() + 150
    while True:
        event = event_until(deadline)
        if event["type"] == "ready":
            assert event.get("contextVersion") == 1
            print("REAL_ASSISTANT_READY", flush=True)
            break
    for turn, (fixture, question, expected) in enumerate(cases, 1):
        context = json.loads((OUT / (("ct" if fixture == "voice-update" else fixture) + ".json")).read_text(encoding="utf-8-sig"))
        process.stdin.write(json.dumps({"type": "begin" if fixture == "voice-update" else "text", "turn": turn, "text": question,
            "context": json.dumps(context, ensure_ascii=False)}, ensure_ascii=False) + "\n")
        if fixture == "voice-update":
            updated = (OUT / "t-preview.json").read_text(encoding="utf-8-sig")
            process.stdin.write(json.dumps({"type": "context", "turn": turn, "context": updated}, ensure_ascii=False) + "\n")
            with wave.open(str(OUT / "question.wav"), "rb") as audio:
                assert audio.getsampwidth() == 2 and audio.getnchannels() == 1 and audio.getframerate() == 16000
                while chunk := audio.readframes(1600):
                    process.stdin.write(json.dumps({"type": "audio", "turn": turn, "sampleRate": 16000,
                        "pcm": base64.b64encode(chunk).decode("ascii")}) + "\n")
            process.stdin.write(json.dumps({"type": "end", "turn": turn}) + "\n")
        process.stdin.flush()
        started = time.monotonic()
        first = None
        audio_chunks = 0
        transcript = ""
        while True:
            event = event_until(started + 75)
            if event.get("turn") != turn: continue
            if event["type"] == "reply" and first is None: first = round(time.monotonic() - started, 3)
            if event["type"] == "audio": audio_chunks += 1
            if event["type"] == "final": transcript = event["text"]
            if event["type"] == "done":
                answer = event["text"]
                passed = all(re.search(pattern, answer, re.I) for pattern in expected) and audio_chunks > 0
                result = dict(fixture=fixture, question=question, answer=answer, passed=passed,
                    expected=expected, first_text_seconds=first, audio_chunks=audio_chunks, answer_source=event.get("answerSource"), transcript=transcript)
                results.append(result)
                print(json.dumps(result, ensure_ascii=False), flush=True)
                break
finally:
    try:
        process.stdin.write('{"type":"shutdown"}\n'); process.stdin.flush(); process.stdin.close()
        process.wait(timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        process.kill(); process.wait(timeout=10)
    stderr.close()
    (OUT / "model-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
assert len(results) == len(cases) and all(r["passed"] for r in results), "Some real-model answers failed; inspect model-results.json"
assert results[-2]["answer_source"] == "model" and all(r["answer_source"] == "game_data" for r in results if r != results[-2])
assert "角色" in results[-1]["transcript"], "Synthetic voice did not pass through actual speech recognition"
print(f"REAL_ASSISTANT_CONTEXT_CHECKS_PASS: {len(results)} questions with text and synthesized audio; exact game-data answers plus model conversation", flush=True)
