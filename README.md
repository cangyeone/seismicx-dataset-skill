![SeismicX Dataset](logo.png)

# SeismicX Dataset Skill

## 离线运行（无需调用模型）

[中文详细说明](OFFLINE.md) · [下载离线包 v1.0.1](https://github.com/cangyeone/seismicx-dataset-skill/releases/tag/offline-v1.0.1) · [事件配置](examples/event.json) · [连续配置](examples/continuous.json)

Apple 芯片 Mac 下载 **SeismicX_Offline_Mac_arm64_1.0.1.zip**，完整解压后双击「启动示例.command」。
Linux 下载 **SeismicX_Offline_Source_1.0.1.zip**，按说明在同平台准备依赖和编译环境。源码包不含 Python 运行环境。
在已配好依赖并编译 mseedindex 的源码目录运行：

```bash
python -I demo.py
python -I run.py --help
```

生产任务由 `run.py` 按 00–08 执行，可分步续跑。大量波形通过 EarthScope mseedindex 建库后查询。
The standalone pipeline runs locally without an AI service. See [offline setup](OFFLINE.md).

### v1.0.1 回读与时间规则

连续数据按小时或天分组，各分量从实际首点开始，到实际末点结束，不在窗头或窗尾补齐。开启 `quality` 后，同一样本、台站、分量的所有波形段共用一条 `trace_quality`，起止时间与该分量一致。内部缺测标 1，重叠标 2，不向波形补零。

默认回读单位从时间片改为分量。以下示例从程序根目录运行，文件路径按实际项目修改。

```python
import sys
sys.path.insert(0, "scripts")
from seismicx_dataset import SeismicXHDF5Dataset

data = SeismicXHDF5Dataset("project/release/continuous/dataset.h5")
for channel in data:
    quality = channel.get("trace_quality")
    for segment in channel["segments"]:
        waveform = segment["waveform"]
        if quality is not None:
            start = segment["trace_quality_offset"]
            flags = quality[start:start + len(waveform)]
            print(channel["channel"], len(waveform), len(flags))
```

旧程序可用 `by_channel=False` 或命令行 `--by-segment` 逐段回读。新数据输出 UTC 时间。已有 HDF5 如果用相对秒，建索引时用 `--time-reference` 指明数据集说明中的 UTC 零点，不再默认按 Unix 秒解释。

## Overview

SeismicX Dataset Skill helps an AI coding agent build standardized
seismological AI datasets from waveform files, miniSEED archives, earthquake
catalogs, phase-pick annotations, and continuous waveform directories.

It is designed for DeepSeek Harness (DSH), OpenCode, Codex, Claude Code, and other agents that can read
Markdown instructions and run local scripts.

It also answers questions about preparing seismological datasets, choosing a
dataset mode, organizing labels, interpreting quality flags, and reading data.
The current implementation follows the supplied **2026-12-01 revision draft**
of 《测震人工智能数据集制作方法》. The v3 writer supports named data
layers (--data-group data_001), documented relative JSON times and C.1
quality/measurement vectors. Event-only --metadata-only is an explicit
interpretation of §6.1. See references/standard_hdf5_schema.md for mixed files.

## DeepSeek Harness

Install the complete repository as a directory skill. Choose **one** location.
For a single project, run these commands from the data project root:

```bash
mkdir -p .dsh/skills
git clone https://github.com/cangyeone/seismicx-dataset-skill.git .dsh/skills/seismicx-dataset
python .dsh/skills/seismicx-dataset/scripts/seismicx_dataset.py check-deps
python .dsh/skills/seismicx-dataset/scripts/seismicx_dataset.py install-mseedindex
```

For all projects under the same user account:

```bash
mkdir -p ~/.dsh/skills
git clone https://github.com/cangyeone/seismicx-dataset-skill.git ~/.dsh/skills/seismicx-dataset
python ~/.dsh/skills/seismicx-dataset/scripts/seismicx_dataset.py check-deps
python ~/.dsh/skills/seismicx-dataset/scripts/seismicx_dataset.py install-mseedindex
```

The first dependency check can report a missing mseedindex binary. The last
command builds it from the bundled source using a C compiler and make.
For guidance-only questions you can skip both Python commands.

Open your data project in Harness. With the
[filesystem skill provider](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.zh.md)
enabled, look for `seismicx-dataset` in the skill list. The project copy takes
precedence. Keep `SKILL.md` directly inside `seismicx-dataset/` alongside
`scripts/`, `assets/` and `references/`. Update an existing checkout with
`git -C .dsh/skills/seismicx-dataset pull --ff-only` (adjust the path for a user install).

Example request in Harness:

```text
请使用 seismicx-dataset，复用 work/waveform.sqlite，按目录中的发震时刻提取前 60 秒、后 180 秒的波形。
先核对一个事件的台站、通道和时间覆盖，再批量制作事件数据集。保留缺测和多来源标注。
```

## Install In Any Agent Tool

This repository is an agent skill. You can install it through any coding agent
that can download a GitHub repository and register or copy a skill directory.

In OpenCode, Codex, Claude Code, or another agent tool, you can type:

```text
Please download https://github.com/cangyeone/seismicx-dataset-skill and install it as an agent skill for making seismological datasets.
```

If your tool needs a more explicit instruction, type:

```text
Please download cangyeone/seismicx-dataset-skill from GitHub, install it as an agent-readable skill, and make it available for future seismic dataset-building tasks. Use SKILL.md, AGENTS.md, or CLAUDE.md depending on what this tool supports.
```

After installation, the skill name is:

```text
$seismicx-dataset
```

The repository also includes `AGENTS.md` for OpenCode-style agents,
`CLAUDE.md` for Claude Code, and `SKILL.md` for Codex-style skill loading.

## Use In Any Agent Tool

Put your waveform files, station metadata, catalogs, or annotation files in the
current project directory. Then ask your agent in plain language.

General request:

```text
Please make a seismological dataset from the data in the current directory.
```

Another good general request:

```text
Please inspect the current directory and build a standardized SeismicX HDF5 dataset from the available waveform, station, catalog, and label files.
```

For an earthquake-event dataset, type:

```text
Please build an event-style earthquake dataset from the waveform files and earthquake catalog in the current directory.
```

For a continuous waveform dataset, type:

```text
Please build a continuous seismological waveform dataset from the data in the current directory and split it by hour.
```

For an unknown catalog or label format, type:

```text
Please inspect the catalog format in the current directory, infer the fields, convert the labels to canonical JSON, and build the dataset.
```

For waveform conversion and miniSEED indexing only, type:

```text
Please convert the waveform files in the current directory to miniSEED and build a searchable mseedindex SQLite database.
```

Explicit invocation is optional. If your agent supports skill names and you
want to force this skill, prefix the request with:

```text
Use $seismicx-dataset.
```

## What The Agent Will Do

For a question, the agent explains the workflow without creating files or
installing tools. You can ask in English, Chinese, or your preferred language:

```text
How do I make a seismological dataset, and what files should I prepare?
Should I choose an event dataset or a continuous waveform dataset?
Can I build a continuous dataset without labels?
What are trace_quality, quality_flag, and quality_metric?
How do I validate a dataset and load it for training?
```

For a dataset-building request, it follows the production steps below.

When you ask an agent to use this skill, it should:

1. Inspect the current directory and identify waveform files, station metadata,
   catalogs, annotation files, and existing indexes.
2. Ask whether you want an event-style dataset or a continuous waveform dataset
   if the directory does not make that clear.
3. Convert waveform files to miniSEED when needed.
4. Reuse or build an EarthScope `mseedindex` SQLite database. For large
   archives, query this index before extracting any waveform windows.
5. Infer and normalize earthquake catalogs or phase-pick labels into canonical
   JSON.
6. Write a standardized SeismicX HDF5 dataset.
7. Build a SQLite index for the generated HDF5 dataset.
8. Run a small dataloader smoke test so the dataset can be read back.
9. Export hierarchical JSON, include your data license, generate complete
   checksums, and validate the release against the revision's schema.

## What This Skill Can Build

### Event-Style Earthquake Dataset

Use this when you have earthquake catalogs, events, picks, or labels.

The dataset stores:

- Event metadata.
- Station metadata.
- Waveform windows around each event when waveform data is available.
- Phase picks and annotation information as labels.
- A unified HDF5 hierarchy following the SeismicX dataset standard.

### Continuous Waveform Dataset

Use this when you have long waveform archives and want model-ready continuous
waveform samples.

The dataset stores:

- Continuous waveform segments split by hour, day, or a custom time interval.
- Station and channel metadata.
- Optional labels assigned to existing windows, or empty label groups when
  labels are unavailable.
- Optional per-sample quality timelines identifying gaps and overlaps.
- A SQLite index and dataloader-compatible access path.

## Expected Input Files

The skill can work with different project layouts. Common inputs include:

- Waveform files: miniSEED, MSEED, SAC, SEED, GCF, SEGY, SU, and other
  ObsPy-readable formats.
- Station metadata: CSV files with network, station, location, latitude,
  longitude, and elevation.
- Earthquake catalogs: JSON, JSONL, CSV, TSV, or text phase catalogs.
- Annotation files: files similar to
  `mini_data/data/label/annotations_mini_two_hours.json`.
- Existing miniSEED indexes or HDF5 dataset indexes.

If the catalog format is not standard, the agent should inspect examples,
infer the meaning of the fields, and preserve unmapped information in
`user_defined`.

## Output Files

A typical run produces:

- `labels.canonical.json`: normalized event and pick labels.
- `waveform.sqlite`: EarthScope `mseedindex` database for miniSEED files.
- `seismicx_event.h5` or `seismicx_continuous.h5`: standardized HDF5 dataset.
- `dataset_index.sqlite`: SQLite index for the HDF5 waveform datasets.
- A matching `.json` file: metadata and labels exported from the HDF5 hierarchy.
- `LICENSE`: the data owner's usage terms.
- `checksums.md5`: one manifest covering every other release file.

## Dataset Standard

The current profile is `seismicx_standard_hdf5_v3`, based on the supplied
2026-12-01 revision draft. The source document still uses a placeholder
standard number; this is not a claim of certification under a published standard.

Both dataset types use the same HDF5 structure:

```text
/
  information/
  data/
    {sample_id}/
      {station_id}/
        waveform/
          {channel}/
            {segment_id}
            trace_quality              optional full-channel quality timeline
        label/
```

The skill uses standard field names such as:

- `source_origintime`
- `source_longitude_deg`
- `source_latitude_deg`
- `source_depth_km`
- `source_magnitude`
- `seg_start_time`
- `sample_rate`

Missing strings are stored as `"none"`. Missing numeric values are stored as
`NaN` in HDF5 and `null` in JSON. Standard lists are native HDF5 arrays.
Event samples use table D.2; continuous samples use table D.1 without invented
earthquake parameters. Gaps are stored as separate segments, with no filling
or interpolation, and overlapping records are retained.

Use a dedicated release directory and provide your data's license. After
adding indexes, StationXML, or run notes, run `package-dataset` again so JSON
and checksums reflect the final files. The waveform unit must come from your
source metadata; conversion to miniSEED alone does not establish it.

See [the schema reference](references/standard_hdf5_schema.md) for fields,
quality sequences, release rules, and legacy v1 migration, and
[dataset questions](references/dataset_questions.md) for practical guidance.

## Advanced Command-Line Use

Most users should ask their agent in plain language. The examples below are for
debugging or manual runs.

`DATA_LICENSE` means a UTF-8 text file containing the data owner's actual
license terms. Replace `counts` below with the verified waveform unit.

Check dependencies and build the bundled EarthScope `mseedindex` tool:

```bash
python scripts/seismicx_dataset.py check-deps
python scripts/seismicx_dataset.py install-mseedindex
```

### Large waveform archives

Run these examples from the repository root or use the absolute script path
from your data project. Skip conversion for existing miniSEED archives.
Reuse a current `waveform.sqlite`. To add data, index the new files into the
same database. The `--reset` option deletes the existing index.

```bash
python scripts/seismicx_dataset.py convert-waveforms --input raw_waveforms --output-dir work/mseed --strict
python scripts/seismicx_dataset.py index-mseed --input work/mseed --db work/waveform.sqlite
```

Normalize labels:

```bash
python scripts/seismicx_dataset.py normalize-labels --input catalog.json --output work/labels.canonical.json
```

Build an event dataset:

```bash
python scripts/seismicx_dataset.py make-hdf5 event --catalog work/labels.canonical.json --mseed-index-db work/waveform.sqlite --output release/seismicx_event.h5 --license-file DATA_LICENSE --unit counts
```

For continuous data, select a station and UTC window first. Replace the
example codes and times with values covered by your archive. Omit `--output`
to preview matches. Use a fresh staging directory for each batch.

```bash
mkdir -p work/selected
python scripts/seismicx_dataset.py query-mseed --db work/waveform.sqlite \
  --network SC --station L0997 --location 00 --channel 'BH?' \
  --starttime 2026-12-01T00:00:00Z --endtime 2026-12-01T00:01:00Z \
  --output work/selected/window.mseed
python scripts/seismicx_dataset.py make-hdf5 continuous --waveform-input work/selected --station-csv stations.csv --output release/seismicx_continuous.h5 --split-interval hour --license-file DATA_LICENSE --unit counts
```

Add `--catalog work/labels.canonical.json` to attach continuous labels, or
`--trace-quality` to either mode for a full-channel gap/overlap quality sequence.

The [waveform database](references/mseedindex_workflow.md) points to original
miniSEED files. Keep them accessible. The reader opens matching files in full
and trims them in memory. Use bounded batches. For training, index and test
the finished HDF5 files with a separate `dataset_index.sqlite`:

```bash
python scripts/seismicx_dataset.py build-hdf5-index --h5 "release/seismicx_*.h5" --db release/dataset_index.sqlite --reset
python scripts/seismicx_dataset.py example-dataloader --h5 "release/seismicx_*.h5" --index-db release/dataset_index.sqlite --n-samples 3
python scripts/seismicx_dataset.py package-dataset --h5 "release/seismicx_*.h5"
python scripts/seismicx_dataset.py validate-hdf5 --h5 "release/seismicx_*.h5" --release
```

As of v1.0.1 the loader returns one channel per item. Read its ordered
`segments` and one optional `trace_quality` array spanning the first to last
observed sample. Use `by_channel=False` or `--by-segment` for the old view.
For relative timestamps, pass the documented UTC zero via `--time-reference`
when building the index.

## Repository Layout

```text
SKILL.md                  Main skill instructions
AGENTS.md                 OpenCode and generic agent entrypoint
CLAUDE.md                 Claude Code entrypoint
agents/openai.yaml        Skill UI metadata
scripts/seismicx_dataset.py
scripts/seismicx_standard.py
references/               Detailed schema and workflow notes
tests/test_standard.py    Synthetic end-to-end regression tests
assets/mseedindex/        Bundled EarthScope mseedindex source
assets/stations_template.csv
assets/label_mapping_template.json
README.md
LICENSE
```

Large waveform archives, generated datasets, generated SQLite databases,
compiled binaries, local virtual environments, and local reference datasets
should not be committed to this repository.

## Related Tools

- [EarthScope mseedindex](https://github.com/EarthScope/mseedindex)
- [ObsPy](https://github.com/obspy/obspy)
- [seismological-ai-tools](https://github.com/cangyeone/seismological-ai-tools)
- [SeismicX Catalog Skill](https://github.com/cangyeone/seismicx-catalog-skill)

## Maintainers

- Xin Liu: xinliu_geo@outlook.com
- Yuqi Cai: caiyuqiming@foxmail.com
- Ziye Yu: yuziye@hotmail.com
