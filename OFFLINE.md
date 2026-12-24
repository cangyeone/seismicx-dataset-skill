# 测震人工智能数据集制作程序｜离线操作手册

离线版 v1.0.1，依据 2026-12-01 修订草案。程序直接读写本地文件，无需模型服务。先在小样本上核对时间、台站和单位，再批量制作。

## 一、下载与安装

从 [v1.0.1 发布页](https://github.com/cangyeone/seismicx-dataset-skill/releases/tag/offline-v1.0.1) 选择对应文件。旧版 1.0.0 的回读接口不同。

- Apple 芯片 Mac（建议 macOS 14 及以上）：下载 SeismicX_Offline_Mac_arm64_1.0.1.zip，整包复制到离线机，解压到可写目录。保留 runtime、assets 和 scripts 的相对位置。双击「启动示例.command」即可。若用终端，先进入解压目录，执行下方命令。
- Linux 服务器：下载 SeismicX_Offline_Source_1.0.1.zip，按第七节提前准备依赖。GitHub 自带的 Source code 也只有源码。不要把 Mac 的 runtime 拷贝到 Linux 上运行。

以下命令在程序根目录执行。每次新开终端先选好 Python。路径有空格时保留双引号。

```bash
# Mac 完整包
PY="$PWD/runtime/bin/python3.12"
# Linux 完成第七节安装后，改用下面这行
# PY="$PWD/.venv/bin/python"
"$PY" -I demo.py
```

示例会在 demo_runs 下新建独立目录，自动生成 XX.TEST.00 台站的 BHZ、BHN、BHE 模拟记录，采样率 100 Hz。先做事件样本，再复用波形库做连续样本。最后应看到 event 每分量 4001 点、continuous 每分量 9000 点及输出目录。模拟信号不代表真实地震记录。

## 二、建立自己的项目

先选模式。围绕地震发震时刻截取波形，用 event；按给定起止时间提取台站记录，用 continuous。两者可共用同一波形库，工作目录和发布目录应分开。

```bash
mkdir -p project/input
cp examples/event.json examples/continuous.json project/
```

只在新项目执行复制，避免覆盖编辑过的配置。按下列结构放置自己的文件，或在 JSON 中填绝对路径。相对路径以配置文件所在目录为准，不以终端位置为准。

```text
project/
  event.json                  事件任务
  continuous.json             连续任务
  input/
    waveforms/                原始 miniSEED，可含多层子目录
    events.json               地震目录及震相到时
    stations.csv              台站表
    DATA_LICENSE.txt          数据所有者提供的许可
  work/                       程序生成，含波形库和中间结果
  release/                    程序生成，按任务分开
```

必须把模板的 license 改为 input/DATA_LICENSE.txt，并修改 name、单位和实际时间窗。DEMO_LICENSE.txt 只用于模拟数据。软件仓库根目录的 LICENSE 不是数据许可。

| 配置项 | 填写方法 |
|---|---|
| waveforms、convert | 已是 miniSEED 填 false，扩展名支持 .mseed、.msd、.miniseed、.seed。其他 ObsPy 可读格式填 true，转换结果写入 work 指定目录下的 converted |
| database | 如 work/waveform.sqlite。文件不存在才建库，存在则复用，不会自动扫描新增文件 |
| work、release | 每批各用新目录，均放在原始波形目录之外。不要把其他文件放入发布目录 |
| stations | 参照 [台站表](examples/input/stations.csv)。台网、台站、位置码要与波形头段一致。保留 00 的前导零，空位置码查询用 -- |
| unit、quality | 确认是原始计数才填 counts。更改单位名不会换算波形。true 生成质量序列，标记缺失和重叠，不自动检测标定信号 |
| catalog、mapping | 参照 [事件目录](examples/input/events.json)。事件模式必填 catalog。连续无标注时省略。非标准列名可另给 mapping，见 [映射说明](references/catalog_normalization.md) |

## 三、事件型数据集

编辑 [event.json](examples/event.json) 的副本。before、after 以秒计，取窗中心为 source_origintime，不是 P 波到时。例中发震时刻为 00:01:00 UTC，前 10 秒、后 30 秒，得到 00:00:50 至 00:01:30 的闭区间。震相到时保留为标注。经纬度用度，震源深度用千米，台站高程和埋深用米。不要将未知时区直接加 Z。

```bash
"$PY" -I run.py project/event.json --stop 2
```

在大批量运行之前，先用实际台站代码和时间预查一次。下例使用模拟数据的参数，请按项目修改。未指定 --output 时只预览。

```bash
"$PY" -E -s scripts/seismicx_dataset.py query-mseed \
  --db project/work/waveform.sqlite --network XX --station TEST \
  --location 00 --channel 'BH?' --starttime 2026-12-01T00:00:50Z \
  --endtime 2026-12-01T00:01:30Z
"$PY" -I run.py project/event.json --start 3
```

## 四、连续型数据集

编辑 [continuous.json](examples/continuous.json) 的副本。windows 可放多个查询条件，每项均填 network、station、location、channel、starttime、endtime。BH? 匹配 BH 开头的三字符通道。时间用 UTC，末尾加 Z。split 可选 hour、day、single，分别按小时、按天或不再按固定时长切分。

```bash
"$PY" -I run.py project/continuous.json
```

连续模式先查库，把命中窗口写到工作目录的 selected，再用这些小文件制作 HDF5。相邻窗口都含端点，100 Hz 数据上一窗止于 00:00:59.990Z，下一窗可从 00:01:00.000Z 开始。查询会打开匹配的原始文件，长时段多台站任务建议按日期或台站分批，避免内存不足。

## 质量序列与时间（第 8.2 条、表 A.3、A.4、B.1）

设置 quality 为 true 后，每个样本的每个台站分量只有一条 trace_quality，与编号 0、1、2 等波形段并列。它不计入 num_of_seg。各波形段仍单独存放，不补零。

连续数据按小时或天分组，但样本编号使用窗内最早的实际观测时刻。不同分量各自确定首末点。例如 BHN 从 00:02:01.750000 开始，BHZ 从 00:02:03.250000 开始，两条质量序列也分别从这两个时刻开始。不会将 BHZ 向前扩展到 BHN 的起点或整点。

例如 10 Hz 的同一分量有三段各 10 点，起点分别是第 0、5、20 点。质量序列从第 0 点到第 29 点，共 30 点。第 5–9 点重叠，标 2；第 15–19 点缺测，标 1。0 表示只观测一次，3 留给标定信号，程序不自动判定标定。

第 07 步默认按分量回读。Python 使用 item["segments"] 逐段取 waveform，用每段的 trace_quality_offset 定位 item["trace_quality"]。旧代码如需逐段读取，请使用 SeismicXHDF5Dataset(..., by_channel=False)，命令行加 --by-segment。

时间片末点为起点加 (点数−1)/采样率。通道与质量序列同起同止，取最早首点和最晚末点，不外推到请求窗边界。程序输出 UTC，示例 2026-12-01T00:00:00.000000Z。JSON 输入的相对发震时刻和到时需在 metadata.time_reference 给出统一零点，程序换算后写 UTC。参考时刻应记在数据集说明中，不作为新的 HDF5 字段。对已有相对秒 HDF5，建立绝对时间索引时使用 build-hdf5-index --time-reference 2026-12-01T00:00:00Z（请替换为真实零点）。未知零点不能按 Unix 秒处理。

## 五、分步执行和中断恢复

不加参数执行全部步骤。--step 只执行一步，--start 和 --stop 包含起止编号。先确认上一步的文件完整，程序不会自动补跑依赖步骤。

| 步骤 | 完成后检查 |
|---|---|
| 00 环境检查 | NumPy、ObsPy、h5py 和本机 mseedindex 可用 |
| 01 波形准备 | 已有库或原始 miniSEED 则跳过转换 |
| 02 波形建库 | waveform.sqlite 中有 tsindex 记录，原始文件可访问 |
| 03 按窗提取 | 连续模式生成 selected，事件模式留到 05 查库 |
| 04 标注整理 | 有目录时生成 labels.json，检查震相时间和标注来源 |
| 05 生成数据集 | 发布目录出现 dataset.h5 和数据许可 |
| 06 成品建索引 | dataset_index.sqlite 用来定位 HDF5 内部的波形段 |
| 07 样本回读 | 检查台站、通道、时间范围、点数和标签 |
| 08 发布校验 | 生成 dataset.json 和 checksums.md5，检查 valid、errors、warnings |

```bash
"$PY" -I run.py project/event.json --start 4 --stop 5
"$PY" -I run.py project/event.json --start 6
"$PY" -I run.py project/event.json --step 7
```

以上演示从 04 继续，前提是 00–03 已完成、05 尚未写入。已完成的任务只回读时用最后一行。08 在目录内整理发布文件，不另压缩。新增说明文件后重跑 --step 8 更新校验清单。

## 六、常见问题

- **换机器后查不到波形。** waveform.sqlite 默认记录绝对路径，不包含原始数据。将原始或转换后的 miniSEED 一起带到目标机，路径改变时指定新 database 重建。若只需读取成品，带走完整 release 子目录。
- **波形有新增。** 只把新增的 miniSEED 放在独立目录，用下方命令追加。不要移动已入库文件。删除、改名或上次建库中断时，请改用新库路径重新建库并预查。
- **目录已存在。** selected.partial 表示截取可能中断。换新的 work 重新截取。已有完整 selected 则从 04 继续。05 中断请换新 release 再执行 05。不要用空文件代替缺失产物。
- **没有匹配记录。** 核对台网、位置码、通道和 UTC 时间。空位置码在命令行用 --location=--。还要确认 database 对应当前波形目录。
- **校验有提示。** valid 为 true 后仍需检查 warnings，特别是缺失的震源或台站参数。不要为消除缺失值提示填写虚构数值。质量标志不等于人工审核结果。
- **数据交付。** 保留 dataset.h5、dataset.json、dataset_index.sqlite、LICENSE 和 checksums.md5。JSON 记录结构和标注，不含完整波形数组。建议把输入批次、单位、时区、截取参数和处理说明写入发布目录后再做 08。

```bash
"$PY" -E -s scripts/seismicx_dataset.py index-mseed \
  --input project/new_mseed --db project/work/waveform.sqlite
```

## 七、Linux 内网部署

在与目标机相同的 Linux 发行版、CPU 架构和 Python 3.12 环境中准备离线材料。系统需有 Python 3.12、venv、pip、C 编译器、make、libcurl 开发库。若目标机缺少这些工具，请提前从对应系统软件源准备离线安装包及依赖。Python wheels 不含上述系统工具。

联网准备机，在源码根目录执行：

```bash
python3.12 -m pip download --only-binary=:all: -r requirements.txt -d wheels
```

确认下载成功后，连同 wheels、assets、scripts、examples 等完整源码目录一起复制到离线机。不要只复制 requirements.txt。离线机在源码根目录执行：

```bash
python3.12 -m venv .venv
PY="$PWD/.venv/bin/python"
"$PY" -m pip install --no-index --find-links wheels -r requirements.txt
"$PY" -m pip check
make -C assets/mseedindex
"$PY" -I demo.py
```

如果提示找不到匹配版本，回到同平台准备机补齐 wheels。若编译报 curl 头文件缺失，补装系统 libcurl 开发包。Mac 版二进制不能代替 Linux 编译结果。
