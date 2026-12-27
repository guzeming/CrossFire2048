namespace OperationBlacktide.Client.Features.Lobby
{
    internal enum MicrophoneCaptureHealth { Starting, Capturing, StartFailed, Stopped, Stalled }

    /// <summary>Tracks capture progress independently of audio volume and the looping buffer's origin.</summary>
    internal sealed class MicrophoneCaptureWatchdog
    {
        private const float ProgressTimeout = 3;
        private int lastPosition;
        private float lastProgressAt;
        private bool receivedSamples;

        public void Reset(float now)
        {
            lastPosition = 0;
            lastProgressAt = now;
            receivedSamples = false;
        }

        public MicrophoneCaptureHealth Observe(int position, bool recording, float now)
        {
            // A looping clip returns to zero normally. Any changed, valid cursor is progress.
            if (recording && position >= 0 && position != lastPosition)
            {
                lastPosition = position;
                lastProgressAt = now;
                receivedSamples = true;
            }
            if (!receivedSamples)
                return now - lastProgressAt >= ProgressTimeout ? MicrophoneCaptureHealth.StartFailed : MicrophoneCaptureHealth.Starting;
            if (!recording || position < 0) return MicrophoneCaptureHealth.Stopped;
            return now - lastProgressAt >= ProgressTimeout ? MicrophoneCaptureHealth.Stalled : MicrophoneCaptureHealth.Capturing;
        }
    }
}
