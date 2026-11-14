// Every host the game uses (web app, API, catalogs, bundles) comes from
// Zero.Config.Environment.GetServerConnectionData; a postfix swaps the host in
// its result. The scheme stays https, so the server certificate must name the
// host (cgls server certs --host 192.168.250.1).
using HarmonyLib;
using Zero.Config;

namespace Cgls.Redirect
{
  [HarmonyPatch(typeof(Zero.Config.Environment), "GetServerConnectionData")]
  internal static class ServerConnectionPatch
  {
    private static string host;

    public static void Apply(Harmony harmony, string target)
    {
      if (string.IsNullOrEmpty(target))
      {
        return;
      }
      host = target;
      harmony.CreateClassProcessor(typeof(ServerConnectionPatch)).Patch();
      // The game may have set its connection data before this plugin loaded.
      Zero.Config.Environment.SetServerConnectionType(ServerConnectionType.Production);
    }

    private static void Postfix(ref ServerConnectionData __result)
    {
      if (__result == null)
      {
        return;
      }
      __result = new ServerConnectionData(
        __result.ServerConnectionType,
        host,
        host,
        __result.AccessToken,
        __result.CDNAccessToken,
        __result.SnsUserIdKeySuffix
      );
    }
  }
}
