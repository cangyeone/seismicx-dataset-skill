"""Run two isolated examples on synthetic three-component data."""
from pathlib import Path
import tempfile
import shutil
import subprocess
import sys
import h5py
import numpy as np
from obspy import Stream, Trace, UTCDateTime

root = Path(__file__).resolve().parent
runs = root / "demo_runs"
runs.mkdir(exist_ok=True)
dest = Path(tempfile.mkdtemp(dir=runs, prefix="demo_"))
print("示例输出", dest, flush=True)
for filename in ("events.json", "stations.csv", "DEMO_LICENSE.txt"):
    (dest / "input").mkdir(exist_ok=True)
    shutil.copy(root / "examples/input" / filename, dest / "input")
raw = dest / "input/waveforms"
raw.mkdir()
stream = Stream()
t = np.arange(12000) / 100
for i, comp in enumerate("ZNE"):
    values = np.rint(3000*np.sin(2*np.pi*(i+1)*t)*np.exp(-((t-65)/3)**2)+20*np.cos(t+i))
    stream += Trace(values.astype("int32"), dict(network="XX", station="TEST", location="00",
                    channel="BH"+comp, sampling_rate=100., starttime=UTCDateTime("2026-12-01")))
stream.write(str(raw / "one.mseed"), format="MSEED")
for mode, size in [("event",4001), ("continuous",9000)]:
    config = shutil.copy(root / "examples" / (mode+".json"), dest)
    subprocess.run([sys.executable,"-I",str(root/"run.py"),config],check=True)
    sizes = []
    with h5py.File(dest/"release"/mode/"dataset.h5","r") as f:
        def collect(name, item):
            if isinstance(item,h5py.Dataset) and item.attrs.get("type") == "trace" and "trace_quality" not in item.attrs:
                sizes.append(item.size)
        f.visititems(collect)
    if sizes != [size]*3:
        raise ValueError((mode,sizes))
    print(mode, "三分量回读通过，每分量采样点数",size,flush=True)
print("示例完成",dest/"release")
