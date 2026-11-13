// BepInEx 5 plugin: sends all game traffic to our offline server instead of
// app.lost-stories.net, so the test VM needs no hosts entry. Every host the
// game uses (web app, API, catalogs, bundles) comes from
// Zero.Config.Environment.GetServerConnectionData; a postfix swaps the host in
// its result. The scheme stays https, so the server certificate must name the
// host (cgls server certs --host 192.168.250.1). See docs/42-testing-in-a-vm.md.
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using Zero.Config;

namespace Cgls.Redirect
{
  [BepInPlugin(Guid, "CGLS server redirect", "0.1.0")]
  public class RedirectPlugin : BaseUnityPlugin
  {
    public const string Guid = "cgls.redirect";

    internal static string Host;
    internal static ManualLogSource Log;

    private void Awake()
    {
      Log = Logger;
      Host = Config.Bind(
        "Server",
        "Host",
        "192.168.250.1",
        "Host, optionally with :port, used instead of app.lost-stories.net. The scheme stays https."
      ).Value;
      new Harmony(Guid).PatchAll(typeof(RedirectPlugin).Assembly);
      // The game may have set its connection data before this plugin loaded.
      Zero.Config.Environment.SetServerConnectionType(ServerConnectionType.Production);
      Log.LogInfo(
        "Server " + Zero.Config.Environment.Domain + ", CDN " + Zero.Config.Environment.URL
      );
    }
  }

  [HarmonyPatch(typeof(Zero.Config.Environment), "GetServerConnectionData")]
  internal static class ServerConnectionPatch
  {
    private static void Postfix(ref ServerConnectionData __result)
    {
      if (__result == null || string.IsNullOrEmpty(RedirectPlugin.Host))
      {
        return;
      }
      __result = new ServerConnectionData(
        __result.ServerConnectionType,
        RedirectPlugin.Host,
        RedirectPlugin.Host,
        __result.AccessToken,
        __result.CDNAccessToken,
        __result.SnsUserIdKeySuffix
      );
    }
  }
}
