# mseedindex Workflow

This skill bundles [EarthScope mseedindex](https://github.com/EarthScope/mseedindex)
source under `assets/mseedindex`.
The helper script can clone it again if the directory is missing and can build
it on the current user environment.

## Build

```bash
python scripts/seismicx_dataset.py install-mseedindex
```

The script tries `make`, then `gmake`. It respects `CC`, `CFLAGS`, and
`LDFLAGS`. PostgreSQL support is not required for SQLite indexing.

## Convert arbitrary waveform formats to miniSEED

ObsPy reads many seismic formats. Convert first:

```bash
python scripts/seismicx_dataset.py convert-waveforms \
  --input raw_waveforms \
  --output-dir mseed \
  --recursive --strict
```

Use `--obspy-format FORMAT` only when ObsPy cannot infer the format.
The supplied 2026-12-01 draft forbids interpolation or zero filling of missing
waveforms. Masked/nonfinite samples are split into uninterrupted segments;
overlapping records are retained. --merge and non-none --fill-value are rejected
by this profile. Keep original archives and document any separate scientific
preprocessing; format conversion alone does not establish physical units.

## Build a miniSEED SQLite index

```bash
python scripts/seismicx_dataset.py index-mseed \
  --input mseed \
  --db waveform.sqlite
```

Internally this runs:

```bash
assets/mseedindex/mseedindex -sqlite waveform.sqlite @file-list.txt
```

Use absolute paths by default. Use `--keep-paths` to pass `-kp` when paths
should be stored as provided. Reuse an existing index for unchanged files.
For additions, index just the new files into the same database. If paths
have moved or files were removed, build and verify a new database before
switching. The --reset option removes the existing database.

## Query and read from a miniSEED index

```bash
python scripts/seismicx_dataset.py query-mseed \
  --db waveform.sqlite \
  --network BK \
  --station BDM \
  --location 00 \
  --channel 'BH*' \
  --starttime 2019-07-06T04:00:00 \
  --endtime 2019-07-06T04:01:00 \
  --output out.mseed
```

The query command uses the `tsindex` table created by EarthScope mseedindex,
then reads matching files with ObsPy and trims the returned stream.
Omit --output to preview coverage. --preview controls printed rows only,
while --limit restricts the actual selection and can truncate a cut.
The current reader opens matching files in full, so size batches for memory
and avoid broad wildcard queries across a long archive.
For event extracts supply --mseed-index-db directly. For continuous extracts
stage time-windowed miniSEED first and use --waveform-input on that subset.

## Dataset production order

1. Convert raw waveforms to miniSEED.
2. Build the mseedindex SQLite database.
3. Normalize labels to canonical JSON.
4. Build event or continuous HDF5.
5. Build the HDF5 dataset index.
6. Validate with the dataloader example.
7. Add run notes and optional StationXML to a dedicated release directory,
   then run package-dataset and validate-hdf5 --release to cover all files.
