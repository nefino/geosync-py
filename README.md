

# <img src="https://nefino.li/favicon.ico" alt="Nefino Logo" width="25" height="25"/> Nefino Geosync
[![PyPI version](https://img.shields.io/pypi/v/nefino-geosync.svg)](https://pypi.org/project/nefino-geosync/)
[![Python versions](https://img.shields.io/pypi/pyversions/nefino-geosync.svg)](https://pypi.org/project/nefino-geosync/)
[![License](https://img.shields.io/pypi/l/nefino-geosync.svg)](https://github.com/your-org/geosync-py/blob/main/LICENSE)

Python package to download geographical data from Nefino.LI Geo. It uses the Nefino.LI GraphQL API that is accessible through [api.nefino.li/external](https://api.nefino.li/external).

## Installation

```bash
pip install nefino-geosync
```

## Quick Start

1. Get your API key from [nefino.li/account/api-keys](https://nefino.li/account/api-keys)
2. Run to configure settings (they are then saved) and sync data:
   ```bash
   nefino-geosync
   ```
3. Resume interrupted downloads:
   ```bash
   nefino-geosync --resume
   ```
4. Set up a scheduled task to run nefino-geosync regularly

## Joining layers into one file

Layers are downloaded per federal state into `<output folder>/<state>/` (e.g. `DE1`, `DE2`, …). Optionally, geosync can also join the files of each layer into one file covering all your federal states:

1. Install the optional dependency (no GDAL needed):
   ```bash
   pip install "nefino-geosync[join]"
   ```
2. Enable joining in the configuration (`nefino-geosync --configure`), or join for a single run with `nefino-geosync --join`.

The joined files are written to `<output folder>/joined/` with the same file names as the per-state files, which are kept as they are. Features that were cut into several pieces by state boundaries (rows with the same `geom_id`) are fused back into one feature, so polygon and line layers are stored as multi-polygons and multi-lines. Joined files are only rebuilt when one of the per-state files has changed.

Joining works for both output formats. Shapefiles are limited to 2 GB, so very large layers are skipped with a warning when using the SHP format; use GPKG for those.

## Changing the output format or coordinate reference system

If you change the output format or the coordinate reference system with `nefino-geosync --configure`, the next run downloads the affected layers again in the new format or coordinate reference system. Files in the old format are kept, so you can delete them yourself once you no longer need them.

## Running as an automated job

For scheduled jobs that should neither prompt nor block, the sync can be split into two runs, e.g. one in the evening that starts the analyses and one at night that downloads them:

```bash
nefino-geosync --non-interactive --no-wait            # start analyses, download what is already finished
nefino-geosync --non-interactive --no-wait --resume   # only download finished analyses
```

- `--no-wait` does not wait for running analyses; a later run downloads them. It also starts no second analysis for a federal state whose previous analysis has not been downloaded yet, i.e. is still `PENDING` or `RUNNING`, or finished and not downloaded. Every run first downloads the finished analyses of earlier runs.
- `--non-interactive` never prompts and raises errors instead of printing them. It needs an existing configuration (see below).
- `--federal-states DE1 DE2` only starts analyses for the given federal states (NUTS codes, not case-sensitive). When starting analyses, a code outside your account's analysis areas is an error.
- `--app-dir PATH` keeps the configuration and the journal in `PATH` instead of the default app directory. It also holds the session logs, the temporary `downloads/` folder and, for a new configuration, the default output folder `newestData`.

The results of an analysis can be downloaded for 7 days after it finished. If a download fails, e.g. because a split job downloaded too late, the run ends with an error and the next run without `--resume` requests its layers again.

Without a terminal, create the configuration file `config.json` in the app directory before the first run:

```json
{
    "output_path": "/data/nefino/newestData",
    "output_format": "GPKG",
    "crs": "EPSG_25832",
    "skip_layers": [],
    "api_key": "<your API key>",
    "join_layers": false
}
```

- `output_format`: `GPKG` or `SHP`
- `crs`: one of `EPSG_25832`, `EPSG_25833`, `EPSG_3035`, `EPSG_4326`, `EPSG_5243`
- `skip_layers`: names of layers that are never downloaded
- `join_layers` (optional, default `false`): join the per-state files of each layer into one file

The same is available from Python. Output is written through the standard `logging` module under the `nefino_geosync` logger, so it ends up in the application's logging:

```python
from nefino_geosync import SyncOptions, sync

result = sync(SyncOptions(wait=False, app_dir='/data/nefino'))
for analysis in result.failed:
    print(f'Analysis {analysis.pk} for {analysis.state} failed')
```

`sync()` always runs non-interactively: it never prompts and raises errors instead of exiting. A `GraphQLError` carries the raw `errors` list of the response in `errors`, e.g. to tell an invalid API key (`extensions.nefino_type == 'AuthTokenInvalid'`) from a server error.

The result lists the analyses this run started and downloaded, and which of the analyses of this run and of earlier runs not downloaded yet are still pending or have failed.

`sync()` uses process-wide state (the options, the configuration and the journal), so do not call it from two threads at the same time. Analyses that stay `PENDING` or `RUNNING` are not timed out by the client.

## Layer changelog

Nefino records each change of a layer: renamed, added and removed attributes, changed data types, a changed geometry type, a renamed layer and more. The changelog command shows these changes for a time range. It only reads the changelog: it starts and downloads no analyses and changes none of the files that the sync uses to track its state.

```bash
nefino-geosync --changelog --since 2026-11-01
```

| Flag | Meaning |
| --- | --- |
| `--changelog` | Only fetch and show the layer changelog. No sync. |
| `--since ISO_TIME` | Start of the time range, e.g. `2026-11-01` or `2026-11-01T08:00:00+01:00`. A time without an offset is UTC. Default: the last successful sync run; without one, `--since` is required. |
| `--until ISO_TIME` | End of the time range. Default: now. |
| `--breaking-only` | Only entries with a breaking change. |
| `--kinds KIND [KIND ...]` | Only entries with a change of these kinds (see below). Not case-sensitive. |
| `--layer-ids ID [ID ...]` | Only entries of the layers with these IDs. |

`--app-dir`, `--non-interactive` and `--verbose` work as in a sync. The filters select entries: an entry that matches is shown with all its changes, also with the changes that do not match the filter.

```
📋 Found 2 layer change(s) since 2026-11-01T00:00:00+00:00 (2 with breaking changes):
  📦 Layer 'wind_suitable_areas_wind_power_density' (ID 18935, cluster: soil)
      Timestamp: 2026-11-12 09:15:02.120000+00:00
      ⚠️  BREAKING  LAYER_RENAMED: 'wind_suitable_areas_wind_power_density_ge_215_w_m2' → 'wind_suitable_areas_wind_power_density'

  📦 Layer 'civil_radar' (ID 360, cluster: aviation)
      Timestamp: 2026-11-10 14:00:00+00:00
      ⚠️  BREAKING  ATTRIBUTE_RENAMED 'radar_type': 'type' → 'radar_type'
      ⚠️  BREAKING  ATTRIBUTE_TYPE_CHANGED 'range_km': string → float
      ATTRIBUTE_ADDED 'name' (string)
```

### Changes

Each entry of the changelog belongs to one layer and has a list of changes. Each change has a kind:

| Kind | Breaking | `attribute` | `before` | `after` |
| --- | --- | --- | --- | --- |
| `LAYER_ADDED` | no | | | |
| `LAYER_REMOVED` | yes | | | |
| `LAYER_RENAMED` | yes | | old layer name | new layer name |
| `CLUSTER_CHANGED` | no | | old cluster name | new cluster name |
| `ATTRIBUTE_ADDED` | no | attribute name | | data type |
| `ATTRIBUTE_REMOVED` | yes | removed attribute name | data type | |
| `ATTRIBUTE_RENAMED` | yes | new attribute name | old attribute name | new attribute name |
| `ATTRIBUTE_TYPE_CHANGED` | yes, except `text` ↔ `string` | attribute name | old data type | new data type |
| `GEOMETRY_TYPE_CHANGED` | yes | | old geometry type | new geometry type |
| `DATA_UPDATED` | no | | | |
| `REGIONS_ADDED` | no | | | added places |
| `REGIONS_REMOVED` | yes | | removed places | |

- A change is **breaking** when it can break an import of the layer data, e.g. into your own database. The Nefino API decides this.
- `replaced_by` of an `ATTRIBUTE_REMOVED` change names the attributes that replace the removed attribute, e.g. when `adresse` was split into `strasse` and `ort`.
- `LAYER_ADDED` and `LAYER_REMOVED` also occur when your account gets or loses access to a layer.
- The **layer ID** never changes, also when the layer is renamed. Use it to match a layer across renames.
- For some entries, mostly older ones, the changes are unknown (`changes` is `null` in the JSON file). These entries are shown as before, with their changed fields, when the attributes, the name or the cluster of the layer changed.

### Files

When there are entries, the command writes two files with the same content to the output folder: `layer_changelog_<YYYYmmdd_HHMMSS>.csv` and `layer_changelog_<YYYYmmdd_HHMMSS>.json`. The entries are sorted from newest to oldest.

The CSV file has one row for each change, so an entry with three changes gives three rows. An entry with unknown changes gives one row with empty values in the columns from `kind` on. The columns are:

`timestamp, layer_name, cluster_name, action, changed_fields, attributes, layer_id, kind, breaking, attribute, before, after, replaced_by`

`breaking` is `true` or `false`. `changed_fields`, `attributes` and `replaced_by` hold their values separated by `, `. `layer_name`, `cluster_name` and `attributes` are the state of the layer after the change.

The JSON file is a list of entries:

```json
[
  {
    "timestamp": "2026-11-10T14:00:00+00:00",
    "layer_id": 360,
    "layer_name": "civil_radar",
    "cluster_id": 3,
    "cluster_name": "aviation",
    "action": "updated",
    "changed_fields": ["attributes", "last_update"],
    "attributes": ["name", "radar_type", "range_km"],
    "update_type": "attribute_datatype",
    "region_action": null,
    "affected_places": null,
    "changes": [
      {"kind": "ATTRIBUTE_RENAMED", "breaking": true, "attribute": "radar_type", "before": "type", "after": "radar_type", "replaced_by": null},
      {"kind": "ATTRIBUTE_TYPE_CHANGED", "breaking": true, "attribute": "range_km", "before": "string", "after": "float", "replaced_by": null}
    ]
  }
]
```

### Changelog in a sync

Each sync also checks the changelog since the last successful sync run, logs the changes and writes the same two files. It does not show entries that only have `DATA_UPDATED` changes, because the sync downloads updated data itself.

The CSV file of a sync had one row for each entry and the columns `timestamp` to `attributes`. It now has one row for each change, and the new columns follow at the end. `changed_fields` now holds all changed fields of the entry.

When a layer was renamed, the sync downloads it again under its new name and logs a warning with the layer ID, the old name and the new name. The files of the old name are kept; the warning lists them, so you can delete them once you no longer need them. If the old name is in `skip_layers` of your configuration, put the new name there to keep skipping the layer.

### From Python

```python
from datetime import datetime, timezone
from nefino_geosync import fetch_layer_changelog

entries = fetch_layer_changelog(since=datetime(2026, 11, 1, tzinfo=timezone.utc), breaking_only=True)
for entry in entries:
    for change in entry['changes'] or []:
        if change['kind'] == 'ATTRIBUTE_RENAMED':
            print(f"Layer {entry['layer_id']}: rename column {change['before']} to {change['after']}")
```

`fetch_layer_changelog(since, until, breaking_only, kinds, layer_ids, app_dir)` takes the same options as the command and returns the entries as a list of dicts with the keys of the JSON file; `timestamp` is a `datetime`. It writes no file, never prompts and raises errors instead of exiting. Like `sync()`, it uses process-wide state.

## Requirements

- Python 3.11 or newer (3.11, 3.12 and 3.13 are tested)
- Active Nefino.LI API contract
- Sufficient disk space for geodata storage

> **Note**: To conserve resources and prevent conflicts, run `nefino-geosync` on only one computer.

## Links

- [Nefino](https://nefino.de)
- [Nefino.LI](https://nefino.li)
- [Nefino.LI Documentation](https://docs.nefino.li)

## Help

- Open an [issue](https://github.com/nefino/geosync-py/issues) for bug reports or feature requests
- Contact [Nefino](https://www.nefino.de/kontakt) for account-related inquiries
