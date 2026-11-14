// Runs LogSender on a GameObject of its own, hidden and kept across scene
// loads, so forwarding does not depend on BepInEx's manager object (which
// some games disable or destroy). Says in the log when it stops.
using BepInEx.Logging;
using UnityEngine;

namespace Cgls.Redirect.Logging
{
  internal sealed class LogRunner : MonoBehaviour
  {
    private ManualLogSource log;

    public static void Start(LogSender sender, ManualLogSource log)
    {
      var host = new GameObject("CGLS log forwarding");
      host.hideFlags = HideFlags.HideAndDontSave;
      DontDestroyOnLoad(host);
      var runner = host.AddComponent<LogRunner>();
      runner.log = log;
      runner.StartCoroutine(sender.Run());
    }

    private void OnDisable()
    {
      log.LogWarning("Log forwarding stopped: its GameObject was disabled or destroyed");
    }
  }
}
