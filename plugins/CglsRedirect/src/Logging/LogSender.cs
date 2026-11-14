// Posts the queued lines to our server once a second, as a coroutine (see
// LogRunner). UnityWebRequest trusts the Windows certificate store like the
// game's own requests, so the imported CA is enough. A failed batch goes back
// into the queue and is sent later, retrying less often (up to every 30 s), so
// entries from before the server was up arrive too. Logs only when its state
// changes (first batch sent, failing, working again), so its own lines do not
// keep the queue busy.
using System;
using System.Collections;
using System.Text;
using BepInEx.Logging;
using UnityEngine;
using UnityEngine.Networking;

namespace Cgls.Redirect.Logging
{
  internal sealed class LogSender
  {
    private const int MaxBatch = 1000;
    private const float Interval = 1f;
    private const float MaxInterval = 30f;

    private readonly LogQueue queue;
    private readonly string url;
    private readonly ManualLogSource log;

    public LogSender(LogQueue queue, string url, ManualLogSource log)
    {
      this.queue = queue;
      this.url = url;
      this.log = log;
    }

    public IEnumerator Run()
    {
      log.LogInfo("Log forwarding started");
      var wait = Interval;
      var sent = false;
      var failing = false;
      while (true)
      {
        yield return new WaitForSecondsRealtime(wait);
        var batch = queue.Take(MaxBatch);
        if (batch.Count == 0)
        {
          continue;
        }
        var body = Encoding.UTF8.GetBytes(string.Join("\n", batch.ToArray()) + "\n");
        using (var request = new UnityWebRequest(url, UnityWebRequest.kHttpVerbPOST))
        {
          request.uploadHandler = new UploadHandlerRaw(body);
          request.downloadHandler = new DownloadHandlerBuffer();
          request.SetRequestHeader("Content-Type", "text/plain; charset=utf-8");
          request.timeout = 10;
          yield return request.SendWebRequest();
          if (request.result == UnityWebRequest.Result.Success)
          {
            wait = Interval;
            if (!sent || failing)
            {
              log.LogInfo((failing ? "Log forwarding works again" : "Log forwarding: first batch sent")
                + " (" + batch.Count + " entries)");
            }
            sent = true;
            failing = false;
          }
          else
          {
            queue.PutBack(batch);
            wait = Math.Min(wait * 2, MaxInterval);
            if (!failing)
            {
              log.LogWarning("Log forwarding failed: " + request.result + ", " + request.error
                + " (HTTP " + request.responseCode + "); retrying");
            }
            failing = true;
          }
        }
      }
    }
  }
}
