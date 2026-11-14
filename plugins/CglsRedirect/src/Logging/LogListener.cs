// Receives every BepInEx log entry, including the game's Unity log (BepInEx
// setting UnityLogListening, on by default), and queues it. Called from any
// thread.
using System;
using BepInEx.Logging;

namespace Cgls.Redirect.Logging
{
  internal sealed class LogListener : ILogListener
  {
    private readonly LogQueue queue;

    public LogListener(LogQueue queue)
    {
      this.queue = queue;
    }

    public void LogEvent(object sender, LogEventArgs eventArgs)
    {
      queue.Add(LogLine.Format(
        DateTime.Now,
        eventArgs.Level.ToString(),
        eventArgs.Source.SourceName,
        Convert.ToString(eventArgs.Data)
      ));
    }

    public void Dispose() { }
  }
}
