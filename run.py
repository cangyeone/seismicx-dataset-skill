"""SeismicX offline pipeline. Paths in each JSON file are relative to that file."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "scripts" / "seismicx_dataset.py"
STEPS = ["检查环境", "准备波形", "建立或复用波形库", "截取波形", "整理标注",
         "生成数据集", "建立成品索引", "回读样本", "打包并校验"]

def call(*args):
    subprocess.run([sys.executable, "-E", "-s", str(CLI), *map(str, args)], check=True)

def main():
    parser = argparse.ArgumentParser(description="按编号运行，默认从头执行。")
    parser.add_argument("config", type=Path)
    parser.add_argument("--step", type=int, choices=range(9))
    parser.add_argument("--start", type=int, default=0, choices=range(9))
    parser.add_argument("--stop", type=int, default=8, choices=range(9))
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
    os.chdir(args.config.resolve().parent)
    mode = cfg["mode"]
    if mode not in ("event", "continuous"):
        raise SystemExit("mode 应为 event 或 continuous")
    work = Path(cfg["work"]).resolve()
    db = Path(cfg["database"]).resolve()
    source = Path(cfg["waveforms"]).resolve()
    release = Path(cfg["release"]).resolve()
    h5 = release / "dataset.h5"
    index = release / "dataset_index.sqlite"
    labels = work / "labels.json"
    selected = work / "selected"
    raw = work / "converted" if cfg.get("convert") else source
    if source in (work, release) or source in work.parents or source in release.parents:
        raise SystemExit("请将工作目录、成品目录放在原始波形目录之外")
    if release == work or release in work.parents or release in db.parents:
        raise SystemExit("发布目录必须独立于中间文件和波形库")
    if args.start > args.stop:
        raise SystemExit("起始步骤不能大于结束步骤")
    steps = [args.step] if args.step is not None else range(args.start, args.stop + 1)
    for i in steps:
        print(f"\n{i:02d}  {STEPS[i]}", flush=True)
        if i == 0:
            import numpy, obspy, h5py
            binary = ROOT / "assets/mseedindex" / ("mseedindex.exe" if os.name == "nt" else "mseedindex")
            if not binary.is_file():
                raise SystemExit("请先在本地编译 assets/mseedindex")
            binary.chmod(binary.stat().st_mode | 0o100)
            call("check-deps")
            call("install-mseedindex", "--no-build")
        elif i == 1:
            if db.exists():
                print("已有索引，跳过转换。")
            elif cfg.get("convert"):
                if raw.exists():
                    raise SystemExit("转换目录已存在，请检查后从第 02 步继续。")
                call("convert-waveforms", "--input", source, "--output-dir", raw, "--strict")
            else:
                print("直接使用原始 miniSEED。")
        elif i == 2:
            if db.exists():
                import sqlite3
                with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as con:
                    if not con.execute("SELECT 1 FROM tsindex LIMIT 1").fetchone():
                        raise SystemExit("波形库为空")
                print("复用", db)
            else:
                call("index-mseed", "--input", raw, "--db", db)
        elif i == 3:
            if not db.is_file():
                raise SystemExit("请先建库")
            if mode == "event":
                print("事件模式在第 05 步按发震时刻直接查库截取。")
                continue
            if selected.exists():
                raise SystemExit("截取目录已存在，请换工作目录或从第 04 步继续")
            windows = cfg["windows"]
            if not windows:
                raise SystemExit("请指定截取窗口")
            from obspy import UTCDateTime
            stage = work / "selected.partial"
            stage.mkdir(parents=True, exist_ok=False)
            for n, window in enumerate(windows):
                if not all(window[k].endswith("Z") for k in ("starttime", "endtime")) or UTCDateTime(window["starttime"]) >= UTCDateTime(window["endtime"]):
                    raise SystemExit("时间窗需按 UTC 递增，以 Z 结尾")
                options = [f"--{k}={window[k]}" for k in ("network","station","location","channel","starttime","endtime")]
                call("query-mseed", "--db", db, *options, "--output", stage / f"{n:06}.mseed")
            stage.rename(selected)
        elif i == 4:
            if cfg.get("catalog"):
                work.mkdir(parents=True, exist_ok=True)
                mapping = ["--mapping", cfg["mapping"]] if cfg.get("mapping") else []
                call("normalize-labels", "--input", cfg["catalog"], "--output", labels, *mapping)
            elif mode == "event":
                raise SystemExit("事件模式需要目录文件")
            else:
                print("连续无标注模式")
        elif i == 5:
            if release.exists() and any(release.iterdir()):
                raise SystemExit("请指定空发布目录，避免覆盖已有数据")
            opts = ["--output", h5, "--license-file", cfg["license"], "--unit", cfg["unit"],
                    "--name", cfg["name"], "--data-group", cfg.get("data_group","data_001")]
            if cfg.get("stations"):
                opts += ["--station-csv", cfg["stations"]]
            if cfg.get("catalog"):
                opts += ["--catalog", labels]
            if cfg.get("quality"):
                opts.append("--trace-quality")
            if mode == "event":
                if not db.is_file():
                    raise SystemExit("请先建库")
                opts += ["--mseed-index-db", db, "--event-window-before", cfg["before"],
                         "--event-window-after", cfg["after"]]
            else:
                opts += ["--waveform-input", selected, "--split-interval", cfg["split"]]
            call("make-hdf5", mode, *opts)
        elif i == 6:
            if not h5.exists() or index.exists():
                raise SystemExit("请检查成品文件。已有索引不会自动覆盖。")
            call("build-hdf5-index", "--h5", h5, "--db", index)
        elif i == 7:
            if not index.is_file():
                raise SystemExit("请先建立成品索引")
            call("example-dataloader", "--h5", h5, "--index-db", index, "--n-samples", 3)
        elif i == 8:
            call("package-dataset", "--h5", h5)
            call("validate-hdf5", "--h5", h5, "--release")
    print("所选步骤执行完成。", release)

if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as err:
        sys.exit(err.returncode)
