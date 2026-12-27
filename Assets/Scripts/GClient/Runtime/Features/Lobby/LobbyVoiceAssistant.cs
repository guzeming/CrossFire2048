using System;
using System.Collections.Generic;
using OperationBlacktide.Client.App;
using OperationBlacktide.Client.UI;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Lobby
{
    public enum LobbyVoiceState { Loading, Idle, Listening, Thinking, Speaking, Error }

    public sealed class LobbyVoiceAssistant : MonoBehaviour
    {
        [SerializeField] private Text statusText, playerText, assistantText, actionText;
        [SerializeField] private GameObject conversation;
        [SerializeField] private Button talkButton;
        [SerializeField] private LobbyVoiceWaveform waveform;
        [SerializeField] private AudioSource voiceSource;
        [SerializeField] private CanvasGroup group;
        [SerializeField] private float silenceTimeout = 8;
        private LocalAssistantProcess backend;
        private readonly Queue<AudioClip> audioQueue = new Queue<AudioClip>();
        private readonly float[] outputSamples = new float[512];
        private readonly MicrophoneCaptureWatchdog microphoneWatchdog = new MicrophoneCaptureWatchdog();
        private AudioClip microphone;
        private float[] capture;
        private int readPosition, turn, frameSamples;
        private float listeningSince, replySince;
        private bool ready, finished, startWhenReady, hasTranscript, previewMode;
        private RectTransform rect;
        private string sentContext = "";
        private float nextContextAt;
        private bool textTurn, replyReported;
        private int publishedTurn = -1;
        public event Action<int, string> MessageSubmitted;
        public event Action<int, string, bool> ReplyReceived;
        public event Action<int, string> ReplyFailed;
        public string Status => statusText != null ? statusText.text : "niko 尚未就绪";
        private static readonly Color PlayerColor = BlackGoldTheme.Mint;
        public LobbyVoiceState State { get; private set; }
        public string PlayerTranscript => playerText.text;
        public string AssistantTranscript => assistantText.text;

        [Serializable] private sealed class Message
        {
            public string type, text, pcm, context;
            public int turn, sampleRate, contextVersion, textChatVersion;
            public bool speak = true;
        }

        public static void Attach(LobbyPanel panel)
        {
            if (panel.GetComponentInChildren<LobbyVoiceAssistant>(true) != null) return;
            var prefab = Resources.Load<GameObject>("UI/LobbyAssistant");
            if (prefab != null) Instantiate(prefab, panel.transform, false);
        }

        private void Awake()
        {
            rect = (RectTransform)transform;
            voiceSource.playOnAwake = false; voiceSource.loop = false; voiceSource.spatialBlend = 0;
            voiceSource.ignoreListenerPause = true;
            talkButton.onClick.AddListener(Activate);
            LocalAssistantSettings.Changed += ApplyPreference;
        }
        private void OnDestroy() { LocalAssistantSettings.Changed -= ApplyPreference; }
        private void ApplyPreference()
        {
            if (previewMode) return;
            if (!LocalAssistantSettings.Enabled)
            {
                Shutdown(); group.alpha = 0; group.interactable = group.blocksRaycasts = false;
                conversation.SetActive(false); return;
            }
            group.alpha = 1; group.interactable = group.blocksRaycasts = true;
            if (isActiveAndEnabled) StartBackend();
        }
        private void OnEnable()
        {
            if (!Application.isPlaying || previewMode) return;
            State = LobbyVoiceState.Idle; statusText.text = "niko · 大厅助手"; actionText.text = "对话";
            conversation.SetActive(false); waveform.Clear(); hasTranscript = false;
            playerText.text = ""; assistantText.text = "";
            ApplyPreference();
        }
        private void StartBackend()
        {
            if (previewMode || backend != null || !LocalAssistantSettings.Enabled) return;
#if UNITY_EDITOR_WIN || UNITY_STANDALONE_WIN
            string root = LocalAssistantInstallation.FindModels();
            if (root == null) { SetState(LobbyVoiceState.Error, "请在设置中下载 AI 助手"); return; }
            try { backend = new LocalAssistantProcess(LocalAssistantInstallation.FindHost(root), root); SetState(LobbyVoiceState.Loading, "正在加载本地助手…"); }
            catch (Exception) { SetState(LobbyVoiceState.Error, "本地助手启动失败，按 T 重试"); }
#else
            SetState(LobbyVoiceState.Error, "本地助手目前支持 Windows");
#endif
        }

        private bool InputBlocked()
        {
            if (GameSceneFlow.Instance != null && GameSceneFlow.Instance.IsLoading) return true;
            if (UIManager.Instance != null && UIManager.Instance.GetStackCount(UILayer.Popup) > 0) return true;
            var selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            return selected != null && selected.GetComponentInParent<InputField>() != null;
        }
        private void Update()
        {
            if (previewMode || !LocalAssistantSettings.Enabled) return;
            if (backend != null)
            {
                int count = 0;
                while (count++ < 100 && backend != null && backend.TryRead(out string line))
                {
                    try { Handle(JsonUtility.FromJson<Message>(line)); }
                    catch (Exception) { Fail("本地助手返回了无效数据，请按 T 重试"); }
                }
                if (backend != null && backend.HasExited) { backend.Dispose(); backend = null; ready = false; Fail("本地助手已停止，按 T 重试"); }
            }
            bool blocked = InputBlocked();
            talkButton.interactable = !blocked;
            group.alpha = blocked ? .35f : 1;
            bool modal = GameSceneFlow.Instance?.IsLoading == true || UIManager.Instance?.GetStackCount(UILayer.Popup) > 0;
            if ((modal || (blocked && !textTurn)) && (State == LobbyVoiceState.Listening || State == LobbyVoiceState.Speaking || State == LobbyVoiceState.Thinking)) CancelTurn();
            if (!blocked && Input.GetKeyDown(KeyCode.T)) Activate();
            if (State == LobbyVoiceState.Listening && Time.unscaledTime >= nextContextAt) RefreshContext();
            if (State == LobbyVoiceState.Listening) CaptureMicrophone();
            PumpPlayback();
            if (State == LobbyVoiceState.Thinking && Time.unscaledTime - replySince > 65) Fail("回复超时，请重新发送或按 T 重试");
            bool expanded = hasTranscript || State == LobbyVoiceState.Listening || State == LobbyVoiceState.Thinking || State == LobbyVoiceState.Speaking;
            rect.sizeDelta = Vector2.Lerp(rect.sizeDelta, expanded ? new Vector2(560, 164) : new Vector2(310, 46), 1 - Mathf.Exp(-15 * Time.unscaledDeltaTime));
            conversation.SetActive(expanded);
        }

        public void Activate()
        {
            if (!LocalAssistantSettings.Enabled || InputBlocked()) return;
            if (State == LobbyVoiceState.Listening)
            {
                CaptureMicrophone(true);
                if (State != LobbyVoiceState.Listening) return;
                if (!RefreshContext()) return;
                StopMicrophone(); Send("end"); SetState(LobbyVoiceState.Thinking, "正在识别…"); replySince = Time.unscaledTime; return;
            }
            if (backend == null) { StartBackend(); if (backend == null) return; }
            if (!ready) { startWhenReady = true; return; }
            BeginListening();
        }
        public bool SubmitText(string text, out string error)
        {
            error = OperationBlacktide.Shared.Protocol.ChatRules.ValidateText(text);
            if (error.Length > 0) return false;
            if (!LocalAssistantSettings.Enabled) { error = "请在设置中开启 niko 本地助手"; return false; }
            if (GameSceneFlow.Instance?.IsLoading == true || UIManager.Instance?.GetStackCount(UILayer.Popup) > 0) { error = "请关闭弹窗后再发送"; return false; }
            if (backend == null) StartBackend();
            if (!ready) { error = Status; return false; }
            CancelTurn();
            if (!TryCaptureContext(out sentContext)) { error = Status; return false; }
            textTurn = true; replyReported = false; finished = false; hasTranscript = true;
            playerText.text = Tail(SafeText(text.Trim()), 48); assistantText.text = "";
            PublishUser(text.Trim()); replySince = Time.unscaledTime;
            SetState(LobbyVoiceState.Thinking, "niko 正在回复…");
            if (!Send("text", context: sentContext, text: text.Trim(), speak: false)) { error = Status; return false; }
            return true;
        }
        public void StopReply() { if (State == LobbyVoiceState.Thinking || State == LobbyVoiceState.Speaking || State == LobbyVoiceState.Listening) CancelTurn(); }
        private void PublishUser(string text)
        {
            if (publishedTurn == turn) return;
            publishedTurn = turn; replyReported = false; MessageSubmitted?.Invoke(turn, text);
        }
        private void ReportStopped(string reason)
        {
            if (publishedTurn == turn && !replyReported) { replyReported = true; ReplyFailed?.Invoke(turn, reason); }
        }
        private void BeginListening()
        {
            CancelTurn();
            if (Microphone.devices.Length == 0) { Fail("未找到麦克风，请连接后按 T 重试"); return; }
            if (!TryCaptureContext(out sentContext)) return;
            try
            {
                microphone = Microphone.Start(null, true, 3, 16000);
                if (microphone == null) { Fail("无法打开麦克风，请检查输入设备和权限"); return; }
                frameSamples = Mathf.Max(1, microphone.frequency / 10);
                capture = new float[frameSamples * microphone.channels]; readPosition = 0;
                listeningSince = Time.unscaledTime; finished = false;
                microphoneWatchdog.Reset(listeningSince);
                playerText.text = "…"; assistantText.text = ""; hasTranscript = true;
                if (!Send("begin", context: sentContext)) return;
                nextContextAt = Time.unscaledTime + .5f;
                SetState(LobbyVoiceState.Listening, "正在听你说");
            }
            catch (Exception error)
            {
                Debug.LogWarning($"[LobbyAssistant] Microphone start failed: {error.GetType().Name}", this);
                Fail("无法打开麦克风，请检查输入设备和权限");
            }
        }
        private void CaptureMicrophone(bool flush = false)
        {
            if (microphone == null) return;
            int position = Microphone.GetPosition(null);
            bool recording = Microphone.IsRecording(null);
            var health = microphoneWatchdog.Observe(position, recording, Time.unscaledTime);
            if (health == MicrophoneCaptureHealth.Starting) return;
            if (health != MicrophoneCaptureHealth.Capturing)
            {
                // Device state only: do not log the player's audio or transcript.
                Debug.LogWarning($"[LobbyAssistant] Microphone capture {health}: position={position}, recording={recording}", this);
                Fail(health == MicrophoneCaptureHealth.StartFailed ? "麦克风未能开始录音，请检查输入设备和权限"
                    : health == MicrophoneCaptureHealth.Stopped ? "麦克风录音已中断，按 T 重试" : "麦克风录音已停滞，按 T 重试");
                return;
            }
            int available = (position - readPosition + microphone.samples) % microphone.samples;
            while (available >= frameSamples || (flush && available > 0))
            {
                int count = Mathf.Min(available, frameSamples);
                float[] samples = count == frameSamples ? capture : new float[count * microphone.channels];
                if (!microphone.GetData(samples, readPosition))
                {
                    Debug.LogWarning("[LobbyAssistant] Microphone audio read failed", this);
                    Fail("读取麦克风音频失败，按 T 重试"); return;
                }
                waveform.SetSamples(samples, microphone.channels);
                byte[] pcm = new byte[count * 2];
                for (int i = 0; i < count; i++)
                {
                    float mono = 0;
                    for (int channel = 0; channel < microphone.channels; channel++) mono += samples[i * microphone.channels + channel];
                    short value = (short)Mathf.RoundToInt(Mathf.Clamp(mono / microphone.channels, -1, 1) * 32767);
                    pcm[i * 2] = (byte)value; pcm[i * 2 + 1] = (byte)(value >> 8);
                }
                Send("audio", Convert.ToBase64String(pcm), microphone.frequency);
                if (microphone == null) return;
                readPosition = (readPosition + count) % microphone.samples; available -= count;
            }
            if (Time.unscaledTime - listeningSince > 32 || (Time.unscaledTime - listeningSince > silenceTimeout && playerText.text == "…"))
            { StopMicrophone(); Send("end"); SetState(LobbyVoiceState.Thinking, "正在识别…"); replySince = Time.unscaledTime; }
        }
        private void Handle(Message message)
        {
            if (message == null) return;
            if (message.type == "loading") { SetState(LobbyVoiceState.Loading, message.text); return; }
            if (message.type == "ready")
            {
                if (message.contextVersion < 1 || message.textChatVersion < 1) { backend?.Dispose(); backend = null; ready = false; Fail("请更新 AI 组件以使用 niko 文字聊天"); return; }
                ready = true; SetState(LobbyVoiceState.Idle, "niko · 大厅助手");
                if (startWhenReady) { startWhenReady = false; BeginListening(); }
                return;
            }
            if (message.type == "fatal") { backend?.Dispose(); backend = null; ready = false; Fail(message.text); return; }
            if (message.turn != turn) return;
            switch (message.type)
            {
                case "partial": playerText.text = Tail(SafeText(message.text), 48); break;
                case "final":
                    StopMicrophone(); playerText.text = Tail(SafeText(message.text), 48); replySince = Time.unscaledTime;
                    PublishUser(message.text);
                    SetState(LobbyVoiceState.Thinking, "niko正在想…"); break;
                case "reply": assistantText.text = Tail(SafeText(message.text), 90); ReplyReceived?.Invoke(turn, message.text, false); break;
                case "audio": EnqueueAudio(message); break;
                case "done":
                    finished = true; replyReported = true; ReplyReceived?.Invoke(turn, message.text, true);
                    if (textTurn) { textTurn = false; SetState(LobbyVoiceState.Idle, "niko · 大厅助手"); }
                    break;
                case "empty": StopMicrophone(); SetState(LobbyVoiceState.Idle, message.text); break;
                case "error": StopMicrophone(); ClearPlayback(); finished = true; Fail(message.text); break;
            }
        }
        private static string SafeText(string value) => (value ?? "").Replace("<", "〈").Replace(">", "〉");
        private static string Tail(string value, int maximum) => value.Length <= maximum ? value : "…" + value.Substring(value.Length - maximum);
        private void EnqueueAudio(Message message)
        {
            if (message.sampleRate < 8000 || message.sampleRate > 48000 || string.IsNullOrEmpty(message.pcm)) return;
            byte[] bytes = Convert.FromBase64String(message.pcm);
            if (bytes.Length == 0 || bytes.Length % 2 != 0 || bytes.Length > message.sampleRate * 2 * 30) return;
            float[] data = new float[bytes.Length / 2];
            for (int i = 0; i < data.Length; i++) data[i] = BitConverter.ToInt16(bytes, i * 2) / 32768f;
            AudioClip clip = AudioClip.Create("Local assistant speech", data.Length, 1, message.sampleRate, false);
            clip.SetData(data, 0); audioQueue.Enqueue(clip);
        }
        private void PumpPlayback()
        {
            if (!voiceSource.isPlaying && audioQueue.Count > 0)
            {
                if (voiceSource.clip != null) Destroy(voiceSource.clip);
                voiceSource.clip = audioQueue.Dequeue(); voiceSource.Play(); SetState(LobbyVoiceState.Speaking, "niko正在说");
            }
            if (voiceSource.isPlaying) { voiceSource.GetOutputData(outputSamples, 0); waveform.SetSamples(outputSamples); }
            else if (finished && State == LobbyVoiceState.Speaking) { SetState(LobbyVoiceState.Idle, "niko · 大厅助手"); waveform.Clear(); }
        }
        private bool TryCaptureContext(out string context)
        {
            context = "";
            try { context = JsonUtility.ToJson(AssistantGameContext.Capture(GetComponentInParent<LobbyPanel>())); return true; }
            catch (Exception error)
            {
                Debug.LogWarning($"[LobbyAssistant] Game context unavailable: {error.GetType().Name}", this);
                Fail("游戏资料暂时无法读取，请按 T 重试"); return false;
            }
        }
        private bool RefreshContext()
        {
            nextContextAt = Time.unscaledTime + .5f;
            if (!TryCaptureContext(out string current)) return false;
            if (current == sentContext) return true;
            sentContext = current; return Send("context", context: current);
        }
        private bool Send(string type, string pcm = "", int sampleRate = 16000, string context = "", string text = "", bool speak = true)
        {
            if (backend != null && backend.Send(JsonUtility.ToJson(new Message { type = type, turn = turn, pcm = pcm, sampleRate = sampleRate, context = context, text = text, speak = speak }))) return true;
            Fail("本地助手处理繁忙，请按 T 重试"); return false;
        }
        private void SetState(LobbyVoiceState state, string text)
        {
            State = state; statusText.text = text;
            statusText.color = state == LobbyVoiceState.Error ? BlackGoldTheme.Coral : BlackGoldTheme.Text;
            waveform.color = state == LobbyVoiceState.Listening ? PlayerColor : BlackGoldTheme.Coral;
            BlackGoldTheme.Select(talkButton, state == LobbyVoiceState.Listening || state == LobbyVoiceState.Speaking);
            waveform.gameObject.SetActive(state == LobbyVoiceState.Listening || state == LobbyVoiceState.Speaking);
            actionText.text = state == LobbyVoiceState.Listening ? "结束" : state == LobbyVoiceState.Speaking || state == LobbyVoiceState.Thinking ? "打断" : "对话";
            if (state != LobbyVoiceState.Listening && state != LobbyVoiceState.Speaking) waveform.Clear();
        }
        private void Fail(string text)
        {
            ReportStopped(text); textTurn = false;
            ++turn; StopMicrophone(); ClearPlayback(); startWhenReady = false;
            backend?.Send(JsonUtility.ToJson(new Message { type = "cancel", turn = turn }));
            SetState(LobbyVoiceState.Error, text);
        }
        private void StopMicrophone()
        {
            if (microphone != null) { Microphone.End(null); Destroy(microphone); microphone = null; }
            waveform.Clear();
        }
        private void ClearPlayback()
        {
            voiceSource.Stop();
            if (voiceSource.clip != null) { Destroy(voiceSource.clip); voiceSource.clip = null; }
            while (audioQueue.Count > 0) Destroy(audioQueue.Dequeue());
            waveform.Clear();
        }
        private void CancelTurn()
        {
            ReportStopped("已停止回复"); textTurn = false;
            ++turn; StopMicrophone(); ClearPlayback(); Send("cancel"); finished = false;
            if (ready) SetState(LobbyVoiceState.Idle, "niko · 大厅助手");
        }
        private void OnApplicationFocus(bool focused) { if (!focused && ready && !textTurn) CancelTurn(); }
        private void OnDisable()
        {
            if (!Application.isPlaying) return;
            Shutdown();
        }
        private void Shutdown()
        {
            ReportStopped("助手已关闭"); textTurn = false;
            ++turn; StopMicrophone(); ClearPlayback();
            backend?.Dispose(); backend = null; ready = false; startWhenReady = false;
            finished = false; hasTranscript = false; playerText.text = ""; assistantText.text = "";
            State = LobbyVoiceState.Idle;
        }
#if UNITY_EDITOR
        public void Preview(LobbyVoiceState state, string player, string assistant, float[] audio)
        {
            previewMode = true; backend?.Dispose(); backend = null;
            rect = (RectTransform)transform; hasTranscript = true;
            rect.sizeDelta = new Vector2(560, 164); conversation.SetActive(true);
            playerText.text = player; assistantText.text = assistant;
            SetState(state, state == LobbyVoiceState.Listening ? "正在听你说" : state == LobbyVoiceState.Speaking ? "niko正在说" : "niko正在想…");
            waveform.SetSamples(audio);
        }
#endif
    }
}
