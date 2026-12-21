"""Csendtérkép a hang erejéből (nem átiratból): python -I -X utf8 csend.py <hang/videó> [küszöb a beszédszint alatt dB=22] [min s=0.12]
A küszöb a beszéd 90. percentiliséhez képest értendő, ezért a háttérzajos felvételen és a tiszta gépi hangon is ugyanazt jelenti."""
import subprocess, sys, numpy as np
def burok(f, lep=.01):
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-af", "highpass=f=120", "-f", "s16le", "-"], capture_output=True, check=True).stdout, np.int16).astype(float)
    n = int(16000 * lep); a = a[:len(a) // n * n].reshape(-1, n); return 20 * np.log10(np.sqrt((a ** 2).mean(1)) / 32768 + 1e-6)
def csendek(f, db=22., minimum=.12):
    e = burok(f); e = np.convolve(np.pad(e, 1, mode="edge"), np.ones(3) / 3, "valid"); k = np.percentile(e, 90) - db; v = np.r_[False, e < k, False]; d = np.flatnonzero(np.diff(v.astype(int)))
    return [(a / 100, b / 100) for a, b in zip(d[::2], d[1::2]) if (b - a) / 100 >= minimum], k
if __name__ == "__main__":
    L, k = csendek(sys.argv[1], *(float(x) for x in sys.argv[2:4])); print(f"küszöb {k:.0f} dB, {len(L)} csend, összesen {sum(b - a for a, b in L):.2f} s")
    print(" ".join(f"{a:.2f}-{b:.2f}({b - a:.2f})" for a, b in L))
