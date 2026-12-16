"""Module for querying, logging and saving layer changelog information."""

import csv
import json
import logging
import os
from .access_rule_filter import accessible_clusters
from .api_client import GeneralAvailabilityResult, get_client, layer_changelog_operation
from .config import Config
from .graphql_errors import check_errors
from .journal import Journal, _as_aware
from .layer_files import JOINED_DIR_NAME, parse_file_name, state_dirs
from .options import SyncOptions, set_options
from datetime import datetime
from sgqlc.endpoint.http import HTTPEndpoint
from typing import Any, List, Optional, Set

log = logging.getLogger(__name__)

LayerChangelogResult = Any

# Change kinds after which the files of a layer must be downloaded again
SCHEMA_CHANGE_KINDS = {
    'ATTRIBUTE_ADDED',
    'ATTRIBUTE_REMOVED',
    'ATTRIBUTE_RENAMED',
    'ATTRIBUTE_TYPE_CHANGED',
    'GEOMETRY_TYPE_CHANGED',
    'LAYER_RENAMED',
    'CLUSTER_CHANGED',
}
# Change kinds whose before and after values are both set and shown as "before → after"
TRANSITION_KINDS = {
    'LAYER_RENAMED',
    'CLUSTER_CHANGED',
    'ATTRIBUTE_RENAMED',
    'ATTRIBUTE_TYPE_CHANGED',
    'GEOMETRY_TYPE_CHANGED',
}
# Change kinds whose before and after values are names, which are shown in quotes
NAME_KINDS = {'LAYER_RENAMED', 'CLUSTER_CHANGED', 'ATTRIBUTE_RENAMED'}
# Changed fields that count for an entry without typed changes
FALLBACK_FIELDS = ('attributes', 'name', 'cluster')

CSV_HEADERS = [
    'timestamp', 'layer_name', 'cluster_name', 'action', 'changed_fields', 'attributes',
    'layer_id', 'kind', 'breaking', 'attribute', 'before', 'after', 'replaced_by',
]  # fmt: skip


def api_time(timestamp: datetime) -> str:
    """Formats a time for the API. A time without timezone info is UTC."""
    return _as_aware(timestamp).isoformat()


def query_layer_changelog(
    client: HTTPEndpoint,
    timestamp_start: Optional[str] = None,
    timestamp_end: Optional[str] = None,
    layer_ids: Optional[List[int]] = None,
    breaking_only: bool = False,
    kinds: Optional[List[str]] = None,
) -> LayerChangelogResult:
    """Queries the layer changelog from the GraphQL API."""
    changelog_op = layer_changelog_operation(timestamp_start, timestamp_end, layer_ids, breaking_only, kinds)
    changelog_data = client(changelog_op)
    check_errors(changelog_data, 'Failed to fetch layer changelog')
    try:
        return changelog_op + changelog_data
    except ValueError as e:
        # sgqlc cannot parse a response with an enum value that the generated schema does not have
        raise ValueError(
            'The Nefino API sent a layer change that this version of nefino-geosync does not know. '
            'Update it with: pip install -U nefino-geosync'
        ) from e


def entry_to_dict(entry: Any) -> dict:
    """Converts a changelog entry of the API to a plain dict, for the files and the library result."""
    changes = getattr(entry, 'changes', None)
    return {
        'timestamp': getattr(entry, 'timestamp', None),
        'layer_id': getattr(entry, 'layer_id', None),
        'layer_name': getattr(entry, 'layer_name', None),
        'cluster_id': getattr(entry, 'cluster_id', None),
        'cluster_name': getattr(entry, 'cluster_name', None),
        'action': getattr(entry, 'action', None),
        'changed_fields': list(getattr(entry, 'changed_fields', None) or []),
        'attributes': list(getattr(entry, 'attributes', None) or []),
        'update_type': getattr(entry, 'update_type', None),
        'region_action': getattr(entry, 'region_action', None),
        'affected_places': _list_or_none(getattr(entry, 'affected_places', None)),
        # None = the typed changes are unknown, [] = no change that is relevant for customers
        'changes': None
        if changes is None
        else [
            {
                'kind': str(change.kind),
                'breaking': bool(change.breaking),
                'attribute': getattr(change, 'attribute', None),
                'before': getattr(change, 'before', None),
                'after': getattr(change, 'after', None),
                'replaced_by': _list_or_none(getattr(change, 'replaced_by', None)),
            }
            for change in changes
        ],
    }


def _list_or_none(value: Any) -> Optional[list]:
    return None if value is None else list(value)


def _entries(changelog_result: LayerChangelogResult) -> List[dict]:
    """Returns the entries of a changelog result as dicts, in API order (newest first)."""
    return [entry_to_dict(entry) for entry in getattr(changelog_result, 'layer_changelog', None) or []]


def _fallback_fields(entry: dict) -> List[str]:
    """Returns the changed fields that count for an entry without typed changes."""
    return [field for field in entry['changed_fields'] if field in FALLBACK_FIELDS]


def is_shown(entry: dict) -> bool:
    """Checks if an entry is shown: it has typed changes, or no typed changes but a relevant changed field."""
    if entry['changes'] is None:
        return bool(_fallback_fields(entry))
    return bool(entry['changes'])


def needs_new_download(entry: dict) -> bool:
    """Checks if an entry changes the layer in a way that its files must be downloaded again."""
    if entry['changes'] is None:
        return bool(_fallback_fields(entry))
    return any(change['kind'] in SCHEMA_CHANGE_KINDS for change in entry['changes'])


def _is_shown_in_sync(entry: dict, accessible_cluster_names: Set[str]) -> bool:
    """A sync shows an entry if it is shown at all, is not only a data update (the sync downloads the data
    itself), and belongs to an accessible cluster or moved out of one."""
    changes = entry['changes']
    if not is_shown(entry) or (changes and all(change['kind'] == 'DATA_UPDATED' for change in changes)):
        return False
    if not accessible_cluster_names or entry['cluster_name'] in accessible_cluster_names:
        return True
    return any(
        change['kind'] == 'CLUSTER_CHANGED' and change['before'] in accessible_cluster_names
        for change in changes or []
    )


def record_layer_changes_since_last_run(
    client: HTTPEndpoint, general_availability: GeneralAvailabilityResult
) -> LayerChangelogResult:
    """Logs all layer changes since the last successful geosync run and returns the changelog data."""
    journal = Journal.singleton()

    # Get the timestamp of the last successful run
    if not journal.last_geosync_run:
        log.info('No previous geosync run found, skipping changelog check')
        return None
    timestamp_start = api_time(journal.last_geosync_run)
    log.info(f'Checking for layer changes since last geosync run: {timestamp_start}')

    # Get available clusters to filter changelog results
    try:
        if general_availability is None:  # fetching it failed while resuming
            raise ValueError('the layer availability is unknown')
        # Get all places from access rules to check against
        all_places = {place for rule in general_availability.access_rules for place in rule.places}
        accessible_cluster_names = {
            cluster.name for place in all_places for cluster in accessible_clusters(general_availability, place)
        }
        log.info(f'Accessible clusters: {accessible_cluster_names}')

    except Exception as e:
        log.warning(f'Failed to determine accessible clusters, showing all changelog entries: {e}')
        accessible_cluster_names = set()  # Empty set means show all

    # Query the changelog
    try:
        changelog_result = query_layer_changelog(client, timestamp_start)
        entries = _entries(changelog_result)
        record_relevant_changes(entries)
        handle_layer_renames(entries)
        shown = [entry for entry in entries if _is_shown_in_sync(entry, accessible_cluster_names)]
        log_changelog_entries(shown, f'for accessible clusters since {timestamp_start}')
    except Exception as e:
        log.warning(f'Failed to retrieve layer changelog: {e}')
        return None
    try:
        write_changelog_files(shown)
    except Exception as e:
        log.warning(f'⚠️  Failed to save the layer changelog: {e}')
    return changelog_result


def record_relevant_changes(entries: List[dict]) -> None:
    """Records the relevant changes of all entries in the journal, so that each state requests the changed layers
    until it has newer files, also when this run does not process that state."""
    journal = Journal.singleton()
    for entry in entries:
        if needs_new_download(entry) and entry['timestamp'] is not None:
            journal.record_layer_change(entry['layer_name'], entry['timestamp'])


def handle_layer_renames(entries: List[dict]) -> None:
    """Forgets the old name of each renamed layer in the journal and tells the user about the rename.

    The journal and the output files use the layer name. The journal does not know the new name, so the layer is
    downloaded again under it. The files of the old name are kept: the user deletes them.
    """
    journal = Journal.singleton()
    config = Config.singleton()
    for entry in reversed(entries):  # oldest first, so a layer that was renamed twice ends with its last name
        for change in entry['changes'] or []:
            old_name = change['before']
            if change['kind'] != 'LAYER_RENAMED' or not old_name:
                continue
            new_name = change['after'] or entry['layer_name']
            journal.forget_layer(old_name)
            message = (
                f"⚠️  Layer {entry['layer_id']} was renamed from '{old_name}' to '{new_name}'. "
                'It is downloaded again under its new name.'
            )
            old_files = _files_of_layer(config.output_path, old_name)
            if old_files:
                message += (
                    ' The files of the old name are kept, delete them yourself once you no longer need them: '
                    + ', '.join(old_files)
                )
            if old_name in config.skip_layers:
                message += (
                    f" '{old_name}' is in skip_layers of your configuration: put '{new_name}' into skip_layers "
                    'to keep skipping this layer.'
                )
            log.warning(message)


def _files_of_layer(output_path: str, layer: str) -> List[str]:
    """Returns the files of a layer in the federal state folders and in the folder of the joined files."""
    directories = list(state_dirs(output_path).values()) + [os.path.join(output_path, JOINED_DIR_NAME)]
    files = []
    for directory in directories:
        if not os.path.isdir(directory):
            continue
        for file_name in sorted(os.listdir(directory)):
            parsed = parse_file_name(file_name)
            if parsed and parsed[0] == layer:
                files.append(os.path.join(directory, file_name))
    return files


def log_changelog_entries(entries: List[dict], period: str) -> None:
    """Logs the given changelog entries with their typed changes. period describes the time range, e.g.
    'since 2026-12-01T00:00:00+00:00'."""
    if not entries:
        log.info(f'✅ No layer changes found {period}')
        return

    breaking = sum(1 for entry in entries if any(change['breaking'] for change in entry['changes'] or []))
    log.info(f'📋 Found {len(entries)} layer change(s) {period} ({breaking} with breaking changes):')
    for entry in entries:
        _log_entry_details(entry)


def _log_entry_details(entry: dict) -> None:
    """Log details for a single changelog entry."""
    layer_name = entry['layer_name'] or 'Unknown'
    cluster_name = entry['cluster_name'] or 'Unknown'
    log.info(f"  📦 Layer '{layer_name}' (ID {entry['layer_id']}, cluster: {cluster_name})")

    if entry['changes'] is None:
        # an entry without typed changes: only the changed fields are known
        changed_fields = _fallback_fields(entry)
        log.info(f'      Action: {entry["action"] or "Unknown"}')
        log.info(f'      Changed fields: {", ".join(changed_fields)}')
        log.info(f'      Timestamp: {entry["timestamp"]}')
        if 'attributes' in changed_fields and entry['attributes']:
            log.info(f'      New attributes: {", ".join(entry["attributes"])}')
    else:
        log.info(f'      Timestamp: {entry["timestamp"]}')
        for change in entry['changes']:
            log.info(f'      {format_change(change)}')

    log.info('')  # Empty line for readability


def format_change(change: dict) -> str:
    """Formats a typed change as one line, e.g. "⚠️  BREAKING  ATTRIBUTE_RENAMED 'radar_type': 'type' → 'radar_type'"."""
    kind, before, after = change['kind'], change['before'], change['after']
    text = kind
    if change['attribute']:
        text += f" '{change['attribute']}'"
    if kind in TRANSITION_KINDS:
        quote = "'" if kind in NAME_KINDS else ''
        text += ': ' + ' → '.join(f'{quote}{value}{quote}' if value is not None else 'unknown' for value in (before, after))
    elif before is not None or after is not None:
        # the data type of an added or removed attribute, or the places of added or removed regions
        text += f' ({before if before is not None else after})'
    if change['replaced_by']:
        text += ', replaced by ' + ', '.join(f"'{name}'" for name in change['replaced_by'])
    return ('⚠️  BREAKING  ' if change['breaking'] else '') + text


def write_changelog_files(entries: List[dict]) -> List[str]:
    """Saves the given changelog entries to a CSV file and a JSON file in the output directory. Returns the paths
    of the files; without entries, it writes no file."""
    if not entries:
        return []

    config = Config.singleton()
    # Ensure output directory exists
    os.makedirs(config.output_path, exist_ok=True)
    base = os.path.join(config.output_path, f'layer_changelog_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
    csv_path, json_path = base + '.csv', base + '.json'

    with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_HEADERS)
        writer.writeheader()
        for entry in entries:
            # one row for each change; an entry without typed changes gives one row with empty typed columns
            for change in entry['changes'] or [None]:
                writer.writerow(_csv_row(entry, change))

    with open(json_path, 'w', encoding='utf-8') as jsonfile:
        json.dump(entries, jsonfile, indent=2, ensure_ascii=False, default=lambda x: x.isoformat())

    log.info(f'📊 Changelog saved to {csv_path} and {json_path}')
    return [csv_path, json_path]


def _csv_row(entry: dict, change: Optional[dict]) -> dict:
    row = {
        'timestamp': entry['timestamp'],
        'layer_name': entry['layer_name'],
        'cluster_name': entry['cluster_name'],
        'action': entry['action'],
        'changed_fields': ', '.join(entry['changed_fields']),
        'attributes': ', '.join(entry['attributes']),
        'layer_id': entry['layer_id'],
    }
    if change is not None:
        row.update(
            kind=change['kind'],
            breaking='true' if change['breaking'] else 'false',
            attribute=change['attribute'],
            before=change['before'],
            after=change['after'],
            replaced_by=', '.join(change['replaced_by'] or []),
        )
    return row


def fetch_layer_changelog(
    since: Optional[datetime] = None,
    until: Optional[datetime] = None,
    breaking_only: bool = False,
    kinds: Optional[List[str]] = None,
    layer_ids: Optional[List[int]] = None,
    app_dir: Optional[str] = None,
) -> List[dict]:
    """Fetches the layer changelog. Read-only: writes no journal file and no output file.

    Call it to read the changelog from Python, without starting or downloading analyses. since and until limit the
    time range (a time without timezone info is UTC); without since, the range starts at the last successful sync
    run. breaking_only, kinds and layer_ids are the filters of the Nefino API. It never prompts and raises errors
    instead of exiting, so it needs an existing configuration in app_dir, or in the default app directory.

    Returns the entries, newest first. Each entry is a dict with the layer ID, which stays the same when the layer
    is renamed, and with its typed changes in 'changes'; None there means that the changes are unknown.
    """
    set_options(SyncOptions(app_dir=app_dir, interactive=False))
    # the configuration and the journal are read from the app directory of these options
    Config._instance = None
    Journal._instance = None
    return fetch_changelog_entries(since, until, breaking_only, kinds, layer_ids)


def changelog_start(since: Optional[datetime]) -> datetime:
    """Returns the start of the time range: the given time, or else the last successful sync run."""
    since = since or Journal.singleton().last_geosync_run
    if since is None:
        raise ValueError(
            'No previous successful sync run found, so the start of the time range is unknown. '
            'Pass it with since (command line: --since), e.g. --since 2026-01-01.'
        )
    return since


def fetch_changelog_entries(
    since: Optional[datetime] = None,
    until: Optional[datetime] = None,
    breaking_only: bool = False,
    kinds: Optional[List[str]] = None,
    layer_ids: Optional[List[int]] = None,
) -> List[dict]:
    """Fetches the shown entries of the layer changelog with the options of the current run. It only reads the
    journal and sends only the changelog query."""
    timestamp_start = api_time(changelog_start(since))
    timestamp_end = api_time(until) if until else None
    client = get_client(api_host=os.getenv('NEFINO_API_HOST', default='https://api.nefino.li'))
    changelog_result = query_layer_changelog(client, timestamp_start, timestamp_end, layer_ids, breaking_only, kinds)
    return [entry for entry in _entries(changelog_result) if is_shown(entry)]


def show_layer_changelog(options: SyncOptions) -> List[dict]:
    """Runs the changelog command of the command line: fetches the layer changelog for the given options, logs the
    entries and saves them to a CSV file and a JSON file. It starts, checks and downloads no analyses."""
    since = changelog_start(options.since)
    entries = fetch_changelog_entries(since, options.until, options.breaking_only, options.kinds, options.layer_ids)
    period = f'since {api_time(since)}'
    if options.until:
        period = f'between {api_time(since)} and {api_time(options.until)}'
    log_changelog_entries(entries, period)
    write_changelog_files(entries)
    return entries


def record_successful_geosync_completion(start_time: datetime) -> None:
    """Records that a geosync run completed successfully."""
    journal = Journal.singleton()
    journal.record_successful_geosync_run(start_time)
    log.info('✅ Geosync completed successfully')
