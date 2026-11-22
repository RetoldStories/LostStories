// The plugin's settings in BepInEx\config\cgls.redirect.cfg (written with the
// defaults on the first start).
using BepInEx.Configuration;

namespace Cgls.Redirect
{
  internal sealed class Settings
  {
    public string Host { get; private set; }
    public bool ForwardLogs { get; private set; }

    public string LogUrl
    {
      get { return "https://" + Host + "/cgls/log"; }
    }

    public static Settings Bind(ConfigFile config)
    {
      return new Settings
      {
        Host = config.Bind(
          "Server",
          "Host",
          "192.168.250.1",
          "Our server: host, optionally with :port. The scheme stays https."
        ).Value,
        ForwardLogs = config.Bind(
          "Logging",
          "Forward",
          true,
          "Send every log entry to https://<Host>/cgls/log while the game runs."
        ).Value,
      };
    }
  }
}
