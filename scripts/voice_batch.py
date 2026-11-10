"""Batch-decode CRI voice banks (.awb + .acb) to FLAC.

Usage: python -I voice_batch.py <sound dir> <out dir> [jobs]

<sound dir> is e.g. raw_data/Sound/Voice (read only). Each bank is copied
into a temporary folder under <out dir>/_tmp, decoded with vgmstream (all
subsongs, named by the ACB cue name), converted to FLAC with ffmpeg, and
the copy is removed. Output: <out dir>/<rel path>/<bank>/<cue>.flac plus
<out dir>/_manifest.tsv (one row per bank). Banks with a finished folder
are skipped, so the run can be resumed (banks marked "check" are redone).

Needs tools/vgmstream-win64/vgmstream-cli.exe and ffmpeg on PATH.
"""
import array
import concurrent.futures as cf
import shutil
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VGM = ROOT / "tools" / "vgmstream-win64" / "vgmstream-cli.exe"


def autocorr(path):
    """Lag-1 autocorrelation of the first second (speech high, noise near 0)."""
    with wave.open(str(path)) as w:
        if w.getsampwidth() != 2:
            return float("nan")
        s = array.array("h", w.readframes(min(w.getnframes(), 48000)))
    if len(s) < 2:
        return float("nan")
    m = sum(s) / len(s)
    b = sum((x - m) ** 2 for x in s)
    a = sum((s[i] - m) * (s[i + 1] - m) for i in range(len(s) - 1))
    return a / b if b else float("nan")


def bank(awb, src, out):
    rel = awb.parent.relative_to(src)
    dest = out / rel / awb.stem
    done = dest / "_done"
    if done.exists():
        return done.read_text(encoding="utf-8").strip()
    tmp = out / "_tmp" / awb.stem
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "wav").mkdir(parents=True)
    shutil.copy2(awb, tmp)
    acb = awb.with_suffix(".acb")
    if acb.exists():
        shutil.copy2(acb, tmp)
    r = subprocess.run(
        [str(VGM), "-S", "0", "-i", "-o", "?n.wav", str(tmp / awb.name)],
        cwd=tmp / "wav", capture_output=True, text=True, errors="replace")
    subsongs = r.stdout.count("stream index:")
    wavs = sorted((tmp / "wav").glob("*.wav"))
    dest.mkdir(parents=True, exist_ok=True)
    low = []
    for w in wavs:
        ac = autocorr(w)
        if ac < 0.5:
            low.append(f"{w.stem}:{ac:.2f}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w),
                        "-c:a", "flac", str(dest / (w.stem + ".flac"))],
                       check=True)
    shutil.rmtree(tmp)
    status = "ok" if r.returncode == 0 and len(wavs) == subsongs else "check"
    row = "\t".join([str(rel / awb.stem), status, str(subsongs),
                     str(len(wavs)), ",".join(low)])
    if status == "ok":
        done.write_text(row + "\n", encoding="utf-8")
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    awbs = sorted(src.rglob("*.awb"))
    rows = []
    with cf.ThreadPoolExecutor(jobs) as ex:
        futs = {ex.submit(bank, a, src, out): a for a in awbs}
        for i, f in enumerate(cf.as_completed(futs), 1):
            try:
                rows.append(f.result())
            except Exception as e:  # keep going, report the bank
                rows.append(f"{futs[f]}\terror\t\t\t{e}")
            if i % 50 == 0:
                print(f"{i}/{len(awbs)}", flush=True)
    rows.sort()
    (out / "_manifest.tsv").write_text(
        "bank\tstatus\tsubsongs\tfiles\tlow_autocorr\n" + "\n".join(rows) + "\n",
        encoding="utf-8")
    shutil.rmtree(out / "_tmp", ignore_errors=True)
    print(f"{len(rows)} banks, "
          f"{sum(1 for r in rows if r.split(chr(9))[1] != 'ok')} not ok")


if __name__ == "__main__":
    main()
