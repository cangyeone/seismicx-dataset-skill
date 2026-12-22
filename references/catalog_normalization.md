# Catalog Normalization

Normalize all earthquake catalogs and annotation files to
`seismicx_canonical_labels_v1` before HDF5 writing.

## Canonical JSON

```json
{
  "format": "seismicx_canonical_labels_v1",
  "events": [
    {
      "type": "event",
      "event_id": "ci37220324",
      "source_type": "eq",
      "source_origintime": "2019-07-06T04:13:06.130000Z",
      "time_standard": "UTC",
      "source_longitude_deg": -117.6893,
      "source_latitude_deg": 35.9092,
      "source_depth_km": 8.39,
      "source_magnitude_type": ["lr"],
      "source_magnitude": [3.63],
      "preferred_magnitude_type": "lr",
      "source_agency": "SC",
      "stations": [
        {
          "type": "station",
          "station_id": "CI.CLC.--",
          "station_network": "CI",
          "station_station": "CLC",
          "station_location": "--",
          "station_channel_list": ["BHE", "BHN", "BHZ"],
          "station_longitude_deg": -117.59751,
          "station_latitude_deg": 35.81574,
          "station_elevation_m": 775.0,
          "station_depth_m": 0.0,
          "picks": [
            {
              "type": "label",
              "phase_name": "P",
              "phase_arrival_time": "2019-07-06T04:13:08.824000Z",
              "phase_name_prob": 1.0,
              "phase_name_snr": null,
              "polarity_type": "U",
              "polarity_clarity": "none",
              "phase_annotation_method": "manual_example_agency",
              "polarity_annotation_method": "none",
              "user_defined": {}
            }
          ]
        }
      ]
    }
  ],
  "metadata": {
    "source_file": "catalog.json",
    "warnings": []
  }
}
```

## Use the model for unknown catalogs

When a catalog format is not already canonical:

1. Inspect headers, field counts, units, repeated blocks, comments, and several
   representative records.
2. Infer event fields, station fields, and pick fields. Prefer standard field
   names from `standard_hdf5_schema.md`.
3. Create a mapping JSON when the built-in aliases are not enough.
4. Preserve unmodeled fields under `user_defined` so information is not lost.
5. Convert known timezone offsets to ISO 8601 UTC strings. If timezone is
   unknown, retain the original string, set time_standard to none, and record
   a warning. Do not extract event windows until it is resolved. GPS/TAI need
   an explicit conversion, not a change of suffix. Relative arrivals need a
   documented reference before conversion to absolute pick times.
6. Retain unmapped event, station and pick fields in user_defined, including
   original annotation methods. Do not infer a manual/automatic method when
   evidence is missing. Keep repeated sources and reviews as separate picks.
7. Align magnitude types, values and error lists; never guess a pairing.
   Missing station depth or location-use counts are NaN, not zero. Counts of
   phases/stations used for location must not be replaced by dataset totals.
8. Write strict JSON: numeric missing values are null, never NaN or Infinity.
   The writer converts these to float64 NaN. Canonical input JSON is separate
   from the hierarchical release JSON exported from completed HDF5.

## Mapping JSON

`scripts/seismicx_dataset.py normalize-labels --mapping mapping.json` accepts:

```json
{
  "event_id": "evid",
  "source_origintime": "origin_time",
  "source_longitude_deg": "lon",
  "source_latitude_deg": "lat",
  "source_depth_km": "depth",
  "source_magnitude": "mag",
  "source_magnitude_type": "mag_type",
  "station_network": "net",
  "station_station": "sta",
  "station_location": "loc",
  "station_longitude_deg": "station_lon",
  "station_latitude_deg": "station_lat",
  "station_elevation_m": "elev_m",
  "phase_name": "phase",
  "phase_arrival_time": "pick_time",
  "phase_name_prob": "score",
  "phase_name_snr": "snr",
  "phase_arrival_uncertainty_sec": "pick_uncertainty_sec",
  "weight": "weight",
  "travel_time_residual_sec": "residual_sec",
  "amplitude": "amplitude",
  "amplitude_period_sec": "period_sec",
  "polarity_type": "polarity",
  "polarity_clarity": "clarity",
  "phase_annotation_method": "status"
}
```

For C.1 use seconds for uncertainty, residual and period. Preserve signed
residuals. Amplitude must use the associated waveform unit. Keep unknown
uncertainty missing, never substitute zero. For JSON events with relative
seconds use metadata.time_reference, e.g. "2026-12-01T00:00:00.000000Z".
Normalize external tables to UTC before importing. Keep source event
association in pick user_defined.source_event_id when known; a station
or method alone cannot identify an earthquake.

Values may be a string column name or a list of candidate column names.
Mappings align fields only. Unit conversions and unfamiliar block grammars
require an inspected source-specific adapter. The CLI is not an LLM and does
not infer arbitrary formats by itself; the hosting agent performs that work.
Record adapter/mapping, original units, conversion formulas and assumptions
in canonical metadata and release run notes.

## Common aliases

Event:

- `event_id`: `event_id`, `evid`, `ev_id`, `id`, `source_id`, `quake_id`.
- `source_origintime`: `event_time`, `origin_time`, `origintime`, `time`, `ot`.
- `source_longitude_deg`: `longitude`, `lon`, `evlo`.
- `source_latitude_deg`: `latitude`, `lat`, `evla`.
- `source_depth_km`: `depth_km`, `depth`, `evdp`.
- `source_magnitude`: `magnitude`, `mag`, `ml`, `mw`, `mb`, `md`.
- `source_magnitude_type`: `magnitude_type`, `mag_type`, `mtype`.

Station:

- `station_id`: `station_id`, `stid`, `seed_id`.
- `station_network`: `network`, `net`.
- `station_station`: `station`, `sta`.
- `station_location`: `location`, `loc`.
- `station_channel_list`: `channels`, `channel_hint`, `component`.
- `station_longitude_deg`: `station_longitude`, `station_lon`, `stlo`.
- `station_latitude_deg`: `station_latitude`, `station_lat`, `stla`.
- `station_elevation_m`: `elevation`, `elevation_m`, `stel`.

Pick:

- `phase_name`: `phase`, `phase_name`, `type`, `phase_type`.
- `phase_arrival_time`: `pick_time`, `arrival_time`, `phase_time`, `time`.
- `phase_name_prob`: `score`, `probability`, `confidence`, `phase_score`.
- `phase_name_snr`: `snr`, `phase_snr`.
- `polarity_type`: `polarity`, `updown`, `first_motion`.
- `polarity_clarity`: `clarity`, `quality`, `onset`.
- `phase_annotation_method`: `status`, `method`, `picker`, `source`.

## Reference JSON

The source workspace example
`mini_data/data/label/annotations_mini_two_hours.json` is hierarchical:

`years -> days -> events -> stations -> picks`.

The normalizer recognizes this shape and converts it to canonical events. Other
JSON shapes should be mapped by inference or with `mapping.json`.
