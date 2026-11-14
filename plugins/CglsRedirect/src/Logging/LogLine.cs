// The wire format of POST /cgls/log (read by offline-server, server.py):
// one entry per line with time, level, source and message, separated by tabs.
// Backslash, tab and line breaks inside a field are escaped as \\, \t and \n.
using System;

namespace Cgls.Redirect.Logging
{
  internal static class LogLine
  {
    public static string Format(DateTime time, string level, string source, string message)
    {
      return time.ToString("yyyy-MM-dd HH:mm:ss.fff") + "\t"
        + level + "\t"
        + Escape(source) + "\t"
        + Escape(message);
    }

    private static string Escape(string text)
    {
      return (text ?? "")
        .Replace("\\", "\\\\")
        .Replace("\t", "\\t")
        .Replace("\r\n", "\\n")
        .Replace("\n", "\\n")
        .Replace("\r", "\\n");
    }
  }
}
