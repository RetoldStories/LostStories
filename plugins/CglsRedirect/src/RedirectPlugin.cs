// BepInEx 5 plugin for the test VM (docs/server/42-testing-in-a-vm.md). Entry point:
// reads the settings and switches the two parts on.
// - Redirect (ServerConnectionPatch): game traffic goes to our offline server
//   instead of app.lost-stories.net, so the VM needs no hosts entry.
// - Log forwarding (Logging/): every BepInEx log entry, including the game's
//   own Unity log, goes to our server while the game runs.
using BepInEx;
using Cgls.Redirect.Logging;
using HarmonyLib;

namespace Cgls.Redirect
{
  // GUID, name and version come from the csproj (PluginInfo is generated).
  [BepInPlugin(PluginInfo.PLUGIN_GUID, PluginInfo.PLUGIN_NAME, PluginInfo.PLUGIN_VERSION)]
  public class RedirectPlugin : BaseUnityPlugin
  {
    private void Awake()
    {
      var settings = Settings.Bind(Config);
      if (settings.ForwardLogs)
      {
        var queue = new LogQueue();
        BepInEx.Logging.Logger.Listeners.Add(new LogListener(queue));
        LogRunner.Start(new LogSender(queue, settings.LogUrl, Logger), Logger);
      }
      if (settings.Redirect)
      {
        ServerConnectionPatch.Apply(new Harmony(PluginInfo.PLUGIN_GUID), settings.Host);
      }
      Logger.LogInfo(
        "Server " + Zero.Config.Environment.Domain + ", CDN " + Zero.Config.Environment.URL
          + (settings.ForwardLogs ? ", logs to " + settings.LogUrl : "")
      );
    }
  }
}
