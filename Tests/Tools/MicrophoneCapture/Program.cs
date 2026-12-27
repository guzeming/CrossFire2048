using OperationBlacktide.Client.Features.Lobby;

var capture = new MicrophoneCaptureWatchdog();
void Expect(int position, bool recording, float time, MicrophoneCaptureHealth expected, string scenario)
{
    var actual = capture.Observe(position, recording, time);
    if (actual != expected) throw new Exception($"{scenario}: expected {expected}, got {actual}");
}

capture.Reset(0);
Expect(0, false, 0, MicrophoneCaptureHealth.Starting, "device initializes asynchronously");
Expect(0, true, .05f, MicrophoneCaptureHealth.Starting, "recording begins before first samples");
// 3-second / 16 kHz ring, including exact zero at 3, 6, 9 and 12 seconds.
for (int tick = 1; tick <= 120; tick++)
    Expect((tick * 1600) % 48000, true, tick / 10f, MicrophoneCaptureHealth.Capturing, $"continuous capture tick {tick}");
Expect(0, true, 12.1f, MicrophoneCaptureHealth.Capturing, "brief pause at buffer origin");
Expect(0, true, 15, MicrophoneCaptureHealth.Stalled, "cursor stuck at origin");

capture.Reset(20);
Expect(0, false, 22.9f, MicrophoneCaptureHealth.Starting, "startup grace period");
Expect(0, false, 23, MicrophoneCaptureHealth.StartFailed, "device never starts");
capture.Reset(30);
Expect(0, true, 33, MicrophoneCaptureHealth.StartFailed, "device reports recording without samples");

capture.Reset(40);
Expect(1600, true, 40.1f, MicrophoneCaptureHealth.Capturing, "restart resets old timeout");
Expect(1600, true, 40.2f, MicrophoneCaptureHealth.Capturing, "cursor need not change each frame");
Expect(1600, true, 43.2f, MicrophoneCaptureHealth.Stalled, "nonzero stalled cursor");
Expect(1600, false, 43.3f, MicrophoneCaptureHealth.Stopped, "device disconnected");
Expect(-1, true, 43.4f, MicrophoneCaptureHealth.Stopped, "invalid device cursor");

Console.WriteLine("MICROPHONE_CAPTURE_CHECKS_PASS: repeated buffer wrap, startup grace, missing samples, zero/nonzero stall, device stop, restart.");
