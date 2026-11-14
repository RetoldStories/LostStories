// Formatted log lines waiting to be sent. Filled from any thread, emptied by
// LogSender on the main thread. Bounded: when full, the oldest lines go first,
// and the next batch starts with a note on how many were dropped.
using System;
using System.Collections.Generic;

namespace Cgls.Redirect.Logging
{
  internal sealed class LogQueue
  {
    private const int MaxQueued = 20000;

    private readonly LinkedList<string> lines = new LinkedList<string>();
    private int dropped;

    public void Add(string line)
    {
      lock (lines)
      {
        if (lines.Count >= MaxQueued)
        {
          lines.RemoveFirst();
          dropped++;
        }
        lines.AddLast(line);
      }
    }

    public List<string> Take(int max)
    {
      var batch = new List<string>();
      lock (lines)
      {
        if (dropped > 0)
        {
          batch.Add(LogLine.Format(
            DateTime.Now, "Warning", "CGLS log forwarding", dropped + " entries dropped, queue full"
          ));
          dropped = 0;
        }
        while (lines.Count > 0 && batch.Count < max)
        {
          batch.Add(lines.First.Value);
          lines.RemoveFirst();
        }
      }
      return batch;
    }

    // A batch that could not be sent goes back to the front, in order.
    public void PutBack(List<string> batch)
    {
      lock (lines)
      {
        for (var i = batch.Count - 1; i >= 0; i--)
        {
          if (lines.Count >= MaxQueued)
          {
            dropped++;
            continue;
          }
          lines.AddFirst(batch[i]);
        }
      }
    }
  }
}
