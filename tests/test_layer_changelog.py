import copy
import csv
import glob
import json
import logging
import os
import pytest
import sys
from datetime import datetime, timedelta, timezone
from nefino_geosync import api_client, compose_requests, fetch_layer_changelog, layer_changelog, run, start_analyses
from nefino_geosync.api_client import layer_changelog_operation
from nefino_geosync.journal import Journal
from nefino_geosync.options import SyncOptions
from nefino_geosync.parse_args import parse_args
from nefino_geosync.storage import get_app_directory
from types import SimpleNamespace

STARTED = datetime(2026, 11, 1, tzinfo=timezone.utc)
CHANGE = datetime(2026, 11, 10, tzinfo=timezone.utc)
DAY = timedelta(days=1)

OLD_NAME = 'wind_suitable_areas_wind_power_density_ge_215_w_m2'
NEW_NAME = 'wind_suitable_areas_wind_power_density'

# A response of the Nefino API: a renamed layer, a layer with three attribute changes, and an old entry without
# typed changes
RESPONSE = {'data': {'layerChangelog': [
    {'layerId': 18935, 'layerName': NEW_NAME, 'clusterId': 7, 'clusterName': 'soil',
     'timestamp': '2026-11-12T09:15:02.120000+00:00', 'action': 'updated', 'changedFields': ['name'],
     'attributes': ['power_density'], 'lastUpdate': '2026-10-01T08:00:00+00:00', 'updateType': 'admin_metadata',
     'regionAction': None, 'affectedPlaces': None,
     'changes': [{'kind': 'LAYER_RENAMED', 'breaking': True, 'attribute': None, 'before': OLD_NAME,
                  'after': NEW_NAME, 'replacedBy': None}]},
    {'layerId': 360, 'layerName': 'civil_radar', 'clusterId': 3, 'clusterName': 'aviation',
     'timestamp': '2026-11-10T14:00:00+00:00', 'action': 'updated', 'changedFields': ['attributes', 'last_update'],
     'attributes': ['name', 'radar_type', 'range_km'], 'lastUpdate': '2026-11-10T14:00:00+00:00',
     'updateType': 'attribute_datatype', 'regionAction': None, 'affectedPlaces': None,
     'changes': [
         {'kind': 'ATTRIBUTE_RENAMED', 'breaking': True, 'attribute': 'radar_type', 'before': 'type',
          'after': 'radar_type', 'replacedBy': None},
         {'kind': 'ATTRIBUTE_TYPE_CHANGED', 'breaking': True, 'attribute': 'range_km', 'before': 'string',
          'after': 'float', 'replacedBy': None},
         {'kind': 'ATTRIBUTE_ADDED', 'breaking': False, 'attribute': 'name', 'before': None, 'after': 'string',
          'replacedBy': None}]},
    {'layerId': 12471, 'layerName': 'planstatus_solar', 'clusterId': 9, 'clusterName': 'planstatus_solar',
     'timestamp': '2026-03-02T10:00:00+00:00', 'action': 'updated', 'changedFields': ['attributes', 'last_update'],
     'attributes': ['status'], 'lastUpdate': None, 'updateType': 'attribute_datatype', 'regionAction': None,
     'affectedPlaces': None, 'changes': None},
]}}  # fmt: skip


def change(kind, breaking=False, attribute=None, before=None, after=None, replaced_by=None):
    return SimpleNamespace(
        kind=kind, breaking=breaking, attribute=attribute, before=before, after=after, replaced_by=replaced_by
    )


def entry(changes, layer_id=360, layer_name='civil_radar', cluster_name='aviation', changed_fields=(), timestamp=CHANGE):
    return SimpleNamespace(
        layer_id=layer_id, layer_name=layer_name, cluster_id=3, cluster_name=cluster_name, timestamp=timestamp,
        action='updated', changed_fields=list(changed_fields), attributes=['name'], update_type=None,
        region_action=None, affected_places=None, changes=changes,
    )  # fmt: skip


def response_with(*entries):
    """Returns an API response with the given entries: dicts with the keys that differ from the first entry of
    RESPONSE."""
    return {'data': {'layerChangelog': [{**RESPONSE['data']['layerChangelog'][0], **e} for e in entries]}}


def fake_api(monkeypatch, response=RESPONSE):
    """Lets the changelog command talk to a fake Nefino API; returns the list of the queries that it received."""
    queries = []

    def client(operation):
        query = str(operation)
        assert query.startswith('query {\n  layerChangelog('), 'the changelog command must only send the changelog query'
        queries.append(query)
        return copy.deepcopy(response)

    monkeypatch.setattr(layer_changelog, 'get_client', lambda api_host: client)
    return queries


def run_sync_changelog(monkeypatch, entries, availability=None):
    """Runs the changelog step of a sync that finds the given entries: sgqlc entries of a response, or stand-ins."""
    Journal.singleton().record_successful_geosync_run(STARTED)
    if isinstance(entries, dict):
        entries = (layer_changelog_operation() + entries).layer_changelog
    monkeypatch.setattr(layer_changelog, 'query_layer_changelog', lambda client, start: SimpleNamespace(layer_changelog=entries))
    return layer_changelog.record_layer_changes_since_last_run(None, availability)


def run_command_line(monkeypatch, *arguments):
    """Runs the command line with the given arguments, as test_sync_options does."""
    monkeypatch.setattr(sys, 'argv', ['nefino-geosync', *arguments])
    monkeypatch.setattr(run.atexit, 'register', lambda function: None)
    package_logger = logging.getLogger('nefino_geosync')
    handlers, level = list(package_logger.handlers), package_logger.level
    try:
        run.main()
    finally:
        package_logger.handlers = handlers
        package_logger.setLevel(level)
        run.stop_session_logging()


def output_file(app, extension):
    """Returns the path of the one changelog file with the given extension in the output directory."""
    (path,) = glob.glob(os.path.join(app.output_path, f'layer_changelog_*.{extension}'))
    return path


def read_csv(app):
    with open(output_file(app, 'csv'), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def read_json(app):
    with open(output_file(app, 'json'), encoding='utf-8') as f:
        return json.load(f)


def journal_files():
    """Returns {file name: content} of all files in the app directory: the journal and the configuration."""
    directory = get_app_directory()
    files = {}
    for name in sorted(os.listdir(directory)):
        if os.path.isfile(os.path.join(directory, name)):
            with open(os.path.join(directory, name), 'rb') as f:
                files[name] = f.read()
    return files


# The query


def test_operation_selects_typed_fields_and_passes_filters():
    query = str(layer_changelog_operation(
        '2026-12-01T00:00:00+00:00', '2026-12-14T00:00:00+00:00', [1, 2], True, ['ATTRIBUTE_RENAMED']
    ))  # fmt: skip

    for expected in ['changes {', 'replacedBy', 'layerId\n', 'updateType', 'regionAction', 'affectedPlaces',
                     'timestampStart: "2026-12-01T00:00:00+00:00"', 'timestampEnd: "2026-12-14T00:00:00+00:00"',
                     'layerIds: [1, 2]', 'breakingOnly: true', 'kinds: [ATTRIBUTE_RENAMED]']:  # fmt: skip
        assert expected in query


def test_operation_without_filters_sends_no_filter_keys():
    assert 'layerChangelog(inputs: {})' in str(layer_changelog_operation())
    assert 'layerChangelog(inputs: {})' in str(layer_changelog_operation(None, None, [], False, []))


def test_unknown_change_kind_gives_an_update_hint(app, monkeypatch, caplog):
    response = response_with({'changes': [{'kind': 'FUTURE_KIND', 'breaking': True}]})
    fake_api(monkeypatch, response)

    with pytest.raises(ValueError, match='pip install -U nefino-geosync'):
        fetch_layer_changelog(since=STARTED)

    # the sync logs the hint and continues
    Journal.singleton().record_successful_geosync_run(STARTED)
    assert layer_changelog.record_layer_changes_since_last_run(lambda operation: response, None) is None
    warnings = [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING]
    assert any('pip install -U nefino-geosync' in warning for warning in warnings)


def test_null_and_empty_changes_are_kept_apart(app, monkeypatch):
    response = response_with(
        {'layerId': 1, 'changes': None, 'changedFields': ['attributes']}, {'layerId': 2, 'changes': []}
    )
    result = layer_changelog_operation() + response

    unknown, irrelevant = [layer_changelog.entry_to_dict(e) for e in result.layer_changelog]

    assert unknown['changes'] is None
    assert irrelevant['changes'] == []
    # in the JSON file, unknown changes stay null
    run_sync_changelog(monkeypatch, response)
    assert [(e['layer_id'], e['changes']) for e in read_json(app)] == [(1, None)]


# The changelog command


def test_changelog_command_runs_without_a_previous_sync_when_since_is_given(app, monkeypatch, caplog):
    queries = fake_api(monkeypatch)
    monkeypatch.setattr(run, '_run', lambda options: pytest.fail('the changelog command must not run a sync'))
    assert Journal.singleton().last_geosync_run is None

    entries = fetch_layer_changelog(since=datetime(2026, 11, 1))
    run_command_line(monkeypatch, '--changelog', '--since', '2026-11-01')

    assert [e['layer_id'] for e in entries] == [18935, 360, 12471]
    # a time without timezone info is UTC
    assert all('timestampStart: "2026-11-01T00:00:00+00:00"' in query for query in queries) and len(queries) == 2
    assert '📋 Found 3 layer change(s) since 2026-11-01T00:00:00+00:00 (2 with breaking changes):' in caplog.text
    assert [e['layer_id'] for e in read_json(app)] == [18935, 360, 12471]
    assert len(read_csv(app)) == 5


def test_changelog_command_without_since_and_without_a_previous_sync_raises(app, monkeypatch):
    queries = fake_api(monkeypatch)

    with pytest.raises(ValueError, match='--since'):
        fetch_layer_changelog()
    with pytest.raises(ValueError, match='--since'):
        run_command_line(monkeypatch, '--changelog')

    assert queries == []


def test_changelog_command_uses_the_last_sync_run_as_default_start(app, monkeypatch):
    queries = fake_api(monkeypatch)
    Journal.singleton().record_successful_geosync_run(STARTED + timedelta(hours=8, microseconds=5))

    fetch_layer_changelog()

    assert 'layerChangelog(inputs: {timestampStart: "2026-11-01T08:00:00.000005+00:00"})' in queries[0]


def test_changelog_command_changes_no_journal_file(app, monkeypatch):
    fake_api(monkeypatch)
    journal = Journal.singleton()
    journal.record_successful_geosync_run(STARTED)
    journal.record_layers_unpacked({OLD_NAME, 'civil_radar'}, 'DE1', STARTED)
    journal.record_layer_change(OLD_NAME, STARTED)
    journal.save_analysis_states()

    def fail(*args, **kwargs):
        pytest.fail('the changelog command must not query the availability or the analyses')

    for module, names in [
        (api_client, ['fetch_general_availability', 'fetch_local_availability', 'fetch_analyses', 'start_analyses_operation']),
        (run, ['fetch_general_availability', 'fetch_local_availability', 'fetch_analyses', 'start_analyses', 'download_completed_analyses', 'download_unfinished_analyses']),
        (start_analyses, ['fetch_analyses', 'start_analyses_operation']),
    ]:  # fmt: skip
        for name in names:
            monkeypatch.setattr(module, name, fail)
    before = journal_files()
    assert {'last_geosync_run.json', 'layer_last_updates.json', 'layer_changes.json', 'config.json'} <= set(before)

    fetch_layer_changelog()

    # the library function writes nothing at all
    assert journal_files() == before
    assert os.listdir(app.output_path) == []

    run_command_line(monkeypatch, '--changelog')

    # the command line writes its session log and the changelog files, but no journal file
    after = journal_files()
    assert {name: content for name, content in after.items() if name.endswith('.json')} == before
    assert all(name.endswith('.log') for name in set(after) - set(before))
    assert sorted(os.path.splitext(name)[1] for name in os.listdir(app.output_path)) == ['.csv', '.json']


def test_changelog_command_passes_the_filters_to_the_api_unchanged(app, monkeypatch):
    queries = fake_api(monkeypatch)

    entries = fetch_layer_changelog(
        since=STARTED, until=STARTED + 30 * DAY, breaking_only=True, kinds=['ATTRIBUTE_RENAMED', 'LAYER_RENAMED'],
        layer_ids=[18935, 360],
    )  # fmt: skip

    assert (
        'layerChangelog(inputs: {timestampStart: "2026-11-01T00:00:00+00:00", '
        'timestampEnd: "2026-12-01T00:00:00+00:00", layerIds: [18935, 360], breakingOnly: true, '
        'kinds: [ATTRIBUTE_RENAMED, LAYER_RENAMED]})'
    ) in queries[0]
    # the API selects the entries: an entry keeps all its changes, also the ones that do not match the filters
    assert [c['kind'] for c in entries[1]['changes']] == ['ATTRIBUTE_RENAMED', 'ATTRIBUTE_TYPE_CHANGED', 'ATTRIBUTE_ADDED']


def test_command_line_passes_its_filters_to_the_api(app, monkeypatch, caplog):
    queries = fake_api(monkeypatch)

    run_command_line(monkeypatch, '--changelog', '--since', '2026-11-01T01:00:00+01:00', '--until', '2026-12-01',
                     '--breaking-only', '--kinds', 'attribute_renamed', '--layer-ids', '360')  # fmt: skip

    assert (
        'layerChangelog(inputs: {timestampStart: "2026-11-01T01:00:00+01:00", '
        'timestampEnd: "2026-12-01T00:00:00+00:00", layerIds: [360], breakingOnly: true, kinds: [ATTRIBUTE_RENAMED]})'
    ) in queries[0]
    assert 'between 2026-11-01T01:00:00+01:00 and 2026-12-01T00:00:00+00:00' in caplog.text


def test_library_sync_does_not_run_the_changelog_command(app, monkeypatch):
    seen = []
    monkeypatch.setattr(run, '_run', lambda options: seen.append(options) or (None, set(), set(), set()))
    monkeypatch.setattr(run, 'summarize', lambda *args: None)

    run.sync(SyncOptions(changelog=True, since=STARTED, until=CHANGE, breaking_only=True, kinds=['DATA_UPDATED'], layer_ids=[1]))

    assert seen == [SyncOptions(interactive=False)]


# What is shown


def test_attribute_rename_is_shown_as_one_rename_with_old_and_new_name(app, monkeypatch, caplog):
    run_sync_changelog(monkeypatch, RESPONSE)

    assert "ATTRIBUTE_RENAMED 'radar_type': 'type' → 'radar_type'" in caplog.text
    assert 'ATTRIBUTE_REMOVED' not in caplog.text
    assert [row['kind'] for row in read_csv(app) if row['attribute'] == 'radar_type'] == ['ATTRIBUTE_RENAMED']


def test_type_change_and_geometry_type_change_show_before_and_after(app, monkeypatch, caplog):
    entries = [entry([
        change('ATTRIBUTE_TYPE_CHANGED', True, 'range_km', 'string', 'float'),
        change('GEOMETRY_TYPE_CHANGED', True, None, 'polygon', 'point'),
        change('GEOMETRY_TYPE_CHANGED', True, None, None, 'raster'),
    ])]  # fmt: skip

    run_sync_changelog(monkeypatch, entries)

    assert "ATTRIBUTE_TYPE_CHANGED 'range_km': string → float" in caplog.text
    assert 'GEOMETRY_TYPE_CHANGED: polygon → point' in caplog.text
    assert 'GEOMETRY_TYPE_CHANGED: unknown → raster' in caplog.text
    assert [(row['before'], row['after']) for row in read_csv(app)] == [('string', 'float'), ('polygon', 'point'), ('', 'raster')]


def test_removed_attribute_shows_its_replacements(app, monkeypatch, caplog):
    entries = [entry([
        change('ATTRIBUTE_REMOVED', True, 'adresse', 'string', None, ['strasse', 'ort']),
        change('ATTRIBUTE_REMOVED', True, 'fax', None, None, None),
    ])]  # fmt: skip

    run_sync_changelog(monkeypatch, entries)

    assert "⚠️  BREAKING  ATTRIBUTE_REMOVED 'adresse' (string), replaced by 'strasse', 'ort'" in caplog.text
    assert "⚠️  BREAKING  ATTRIBUTE_REMOVED 'fax'\n" in caplog.text
    assert [row['replaced_by'] for row in read_csv(app)] == ['strasse, ort', '']
    assert [c['replaced_by'] for c in read_json(app)[0]['changes']] == [['strasse', 'ort'], None]


def test_breaking_changes_are_marked_in_the_log(app, monkeypatch, caplog):
    run_sync_changelog(monkeypatch, RESPONSE)

    lines = caplog.text.splitlines()
    assert any(line.endswith("      ⚠️  BREAKING  ATTRIBUTE_TYPE_CHANGED 'range_km': string → float") for line in lines)
    assert any(line.endswith("      ATTRIBUTE_ADDED 'name' (string)") for line in lines)
    assert '(2 with breaking changes)' in caplog.text
    assert [row['breaking'] for row in read_csv(app)] == ['true', 'true', 'true', 'false', '']


def test_entry_with_null_changes_is_shown_in_the_old_format(app, monkeypatch, caplog):
    run_sync_changelog(monkeypatch, RESPONSE)

    old_format = caplog.text[caplog.text.index("Layer 'planstatus_solar'"):]  # fmt: skip
    assert "Layer 'planstatus_solar' (ID 12471, cluster: planstatus_solar)" in old_format
    assert 'Action: updated' in old_format
    assert 'Changed fields: attributes\n' in old_format
    assert 'Timestamp: 2026-03-02 10:00:00+00:00' in old_format
    assert 'New attributes: status' in old_format


def test_null_fallback_detects_name_and_cluster(app, monkeypatch, caplog):
    entries = [
        entry(None, layer_id=1, layer_name='renamed', changed_fields=['name']),
        entry(None, layer_id=2, layer_name='moved', changed_fields=['cluster', 'style']),
        entry(None, layer_id=3, layer_name='restyled', changed_fields=['style', 'last_update']),
    ]

    run_sync_changelog(monkeypatch, entries)

    assert 'Changed fields: name\n' in caplog.text
    assert 'Changed fields: cluster\n' in caplog.text
    assert 'restyled' not in caplog.text
    # all changed fields of the entry are in the file
    assert [(row['layer_id'], row['changed_fields']) for row in read_csv(app)] == [('1', 'name'), ('2', 'cluster, style')]
    assert set(Journal.singleton().layer_changes) == {'renamed', 'moved'}


def test_entry_with_empty_changes_is_not_shown(app, monkeypatch, caplog):
    fake_api(monkeypatch, response_with({'changes': [], 'changedFields': ['attributes', 'name']}))

    assert fetch_layer_changelog(since=STARTED) == []
    run_sync_changelog(monkeypatch, [entry([], changed_fields=['attributes', 'name'])])

    assert '✅ No layer changes found' in caplog.text
    assert os.listdir(app.output_path) == []
    assert Journal.singleton().layer_changes == {}


def test_sync_does_not_show_entries_with_only_data_updates(app, monkeypatch, caplog):
    data_update = {'layerId': 1, 'layerName': 'updated', 'changes': [{'kind': 'DATA_UPDATED', 'breaking': False}]}
    with_type_change = {'layerId': 2, 'layerName': 'retyped', 'changes': [
        {'kind': 'DATA_UPDATED', 'breaking': False},
        {'kind': 'GEOMETRY_TYPE_CHANGED', 'breaking': True, 'before': 'polygon', 'after': 'point'},
    ]}  # fmt: skip
    response = response_with(data_update, with_type_change)
    fake_api(monkeypatch, response)

    # the command shows them
    assert [e['layer_id'] for e in fetch_layer_changelog(since=STARTED)] == [1, 2]
    run_sync_changelog(monkeypatch, response)

    assert "Layer 'updated'" not in caplog.text
    assert [(row['layer_id'], row['kind']) for row in read_csv(app)] == [('2', 'DATA_UPDATED'), ('2', 'GEOMETRY_TYPE_CHANGED')]
    # a data update alone is no reason to download the layer again: the sync compares the update times itself
    assert set(Journal.singleton().layer_changes) == {'retyped'}


def test_sync_shows_only_entries_of_accessible_clusters_and_of_layers_that_moved_out(app, monkeypatch, caplog):
    availability = SimpleNamespace(
        access_rules=[SimpleNamespace(places=['DE1'], all_clusters_enabled=False, clusters=['aviation'])],
        clusters=[SimpleNamespace(name='aviation', has_access=True), SimpleNamespace(name='soil', has_access=True)],
    )
    entries = [
        entry([change('ATTRIBUTE_ADDED', attribute='a')], layer_id=1, cluster_name='aviation'),
        entry([change('ATTRIBUTE_ADDED', attribute='a')], layer_id=2, cluster_name='soil'),
        entry([change('CLUSTER_CHANGED', before='aviation', after='soil')], layer_id=3, cluster_name='soil'),
    ]

    run_sync_changelog(monkeypatch, entries, availability)

    assert [e['layer_id'] for e in read_json(app)] == [1, 3]
    assert "CLUSTER_CHANGED: 'aviation' → 'soil'" in caplog.text


def test_layer_id_is_in_the_log_the_csv_and_the_json(app, monkeypatch, caplog):
    run_sync_changelog(monkeypatch, RESPONSE)

    assert f"Layer '{NEW_NAME}' (ID 18935, cluster: soil)" in caplog.text
    assert "Layer 'civil_radar' (ID 360, cluster: aviation)" in caplog.text
    assert "Layer 'planstatus_solar' (ID 12471, cluster: planstatus_solar)" in caplog.text
    assert [row['layer_id'] for row in read_csv(app)] == ['18935', '360', '360', '360', '12471']
    assert [e['layer_id'] for e in read_json(app)] == [18935, 360, 12471]


def test_csv_has_one_row_for_each_change_and_keeps_the_old_columns_first(app, monkeypatch):
    run_sync_changelog(monkeypatch, RESPONSE)

    with open(output_file(app, 'csv'), newline='', encoding='utf-8') as f:
        header = next(csv.reader(f))
    rows = read_csv(app)
    assert header == ['timestamp', 'layer_name', 'cluster_name', 'action', 'changed_fields', 'attributes',
                      'layer_id', 'kind', 'breaking', 'attribute', 'before', 'after', 'replaced_by']  # fmt: skip
    assert [row['kind'] for row in rows] == ['LAYER_RENAMED', 'ATTRIBUTE_RENAMED', 'ATTRIBUTE_TYPE_CHANGED', 'ATTRIBUTE_ADDED', '']
    assert rows[1] == {
        'timestamp': '2026-11-10 14:00:00+00:00', 'layer_name': 'civil_radar', 'cluster_name': 'aviation',
        'action': 'updated', 'changed_fields': 'attributes, last_update', 'attributes': 'name, radar_type, range_km',
        'layer_id': '360', 'kind': 'ATTRIBUTE_RENAMED', 'breaking': 'true', 'attribute': 'radar_type',
        'before': 'type', 'after': 'radar_type', 'replaced_by': '',
    }  # fmt: skip
    # an entry without typed changes gives one row with empty typed columns
    assert [rows[4][column] for column in header[6:]] == ['12471', '', '', '', '', '', '']


def test_json_file_holds_the_entries_with_their_typed_changes(app, monkeypatch):
    run_sync_changelog(monkeypatch, RESPONSE)

    renamed, _, unknown = read_json(app)
    assert renamed == {
        'timestamp': '2026-11-12T09:15:02.120000+00:00', 'layer_id': 18935, 'layer_name': NEW_NAME, 'cluster_id': 7,
        'cluster_name': 'soil', 'action': 'updated', 'changed_fields': ['name'], 'attributes': ['power_density'],
        'update_type': 'admin_metadata', 'region_action': None, 'affected_places': None,
        'changes': [{'kind': 'LAYER_RENAMED', 'breaking': True, 'attribute': None, 'before': OLD_NAME,
                     'after': NEW_NAME, 'replaced_by': None}],
    }  # fmt: skip
    assert unknown['changes'] is None


# What the sync downloads again


def test_typed_schema_change_marks_the_layer_for_a_new_download(app, monkeypatch):
    kinds = ['ATTRIBUTE_ADDED', 'ATTRIBUTE_REMOVED', 'ATTRIBUTE_RENAMED', 'ATTRIBUTE_TYPE_CHANGED',
             'GEOMETRY_TYPE_CHANGED', 'LAYER_RENAMED', 'CLUSTER_CHANGED',
             'LAYER_ADDED', 'LAYER_REMOVED', 'DATA_UPDATED', 'REGIONS_ADDED', 'REGIONS_REMOVED']  # fmt: skip
    # the changed fields do not count for an entry with typed changes
    entries = [entry([change(kind)], layer_name=kind, changed_fields=['attributes']) for kind in kinds]
    journal = Journal.singleton()
    journal.record_layers_unpacked(set(kinds), 'DE1', CHANGE - DAY)

    run_sync_changelog(monkeypatch, entries)

    assert set(journal.layer_changes) == set(kinds[:7])
    assert journal.layer_changes['ATTRIBUTE_RENAMED'] == CHANGE
    assert journal.has_unsynced_change('ATTRIBUTE_RENAMED', 'DE1')
    assert not journal.has_unsynced_change('DATA_UPDATED', 'DE1')


def rename_entry(old_name='old_name', new_name='new_name', timestamp=CHANGE):
    return entry([change('LAYER_RENAMED', True, None, old_name, new_name)], layer_id=18935, layer_name=new_name,
                 changed_fields=['name'], timestamp=timestamp)  # fmt: skip


def test_layer_rename_logs_the_id_the_old_and_the_new_name(app, monkeypatch, caplog):
    run_sync_changelog(monkeypatch, RESPONSE)

    assert f"⚠️  BREAKING  LAYER_RENAMED: '{OLD_NAME}' → '{NEW_NAME}'" in caplog.text
    (warning,) = [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING and 'renamed' in record.getMessage()]
    assert f"Layer 18935 was renamed from '{OLD_NAME}' to '{NEW_NAME}'" in warning
    assert 'files of the old name' not in warning
    assert 'skip_layers' not in warning


def test_renamed_layer_is_requested_under_its_new_name_and_the_old_name_is_forgotten(app, monkeypatch):
    journal = Journal.singleton()
    journal.record_layers_unpacked({'old_name', 'other'}, 'DE1', CHANGE + DAY)
    journal.record_layer_change('old_name', CHANGE - DAY)

    run_sync_changelog(monkeypatch, [rename_entry()])

    Journal._instance = None
    journal = Journal.singleton()
    assert set(journal.layer_last_updates) == {'other'}
    assert set(journal.layer_changes) == {'new_name'}
    # the data of the layer is older than the files of its old name, so only the unknown name requests it
    layers = [SimpleNamespace(name=name, last_update=CHANGE - 2 * DAY, is_regional=False, pre_buffer=0) for name in ['new_name', 'other']]
    assert journal.is_newer_than_saved('new_name', 'DE1', CHANGE - 2 * DAY)
    assert [i.layer_name for i in compose_requests.compose_layer_inputs(layers, set(), 'DE1', 'C')] == ['new_name']


def test_layer_that_was_renamed_twice_keeps_only_its_last_name(app, monkeypatch):
    journal = Journal.singleton()
    journal.record_layers_unpacked({'first'}, 'DE1', CHANGE - 2 * DAY)

    # newest first, as the API sends them
    run_sync_changelog(monkeypatch, [rename_entry('second', 'third', CHANGE), rename_entry('first', 'second', CHANGE - DAY)])

    assert journal.layer_last_updates == {}
    assert journal.layer_changes == {'third': CHANGE}


def test_forgetting_an_unknown_layer_writes_no_journal_file(app):
    before = journal_files()

    Journal.singleton().forget_layer('unknown')

    assert journal_files() == before


def test_files_of_the_old_layer_name_are_kept_and_named_in_the_warning(app, monkeypatch, caplog):
    old_files = [
        os.path.join(app.state_dir('DE1'), 'old_name.gpkg'),
        os.path.join(app.state_dir('DE2'), 'old_name__500m.gpkg'),
        os.path.join(app.state_dir('joined'), 'old_name.gpkg'),
    ]
    other_files = [os.path.join(app.state_dir('DE1'), 'old_name_2.gpkg'), os.path.join(app.state_dir('DE1'), 'new_name.gpkg')]
    for path in old_files + other_files:
        with open(path, 'w') as f:
            f.write('data')

    run_sync_changelog(monkeypatch, [rename_entry()])

    (warning,) = [record.getMessage() for record in caplog.records if 'was renamed' in record.getMessage()]
    assert all(path in warning for path in old_files)
    assert not any(path in warning for path in other_files)
    assert all(os.path.exists(path) for path in old_files + other_files)


def test_renamed_layer_in_skip_layers_gives_a_warning(app, monkeypatch, caplog):
    app.configure(skip_layers=['old_name'])

    run_sync_changelog(monkeypatch, [rename_entry()])

    (warning,) = [record.getMessage() for record in caplog.records if 'was renamed' in record.getMessage()]
    assert "put 'new_name' into skip_layers" in warning
    # the configuration stays as it is
    with open(os.path.join(get_app_directory(), 'config.json')) as f:
        assert json.load(f)['skip_layers'] == ['old_name']


# Command line flags


def test_changelog_flags_are_parsed():
    options = parse_args(['--changelog', '--since', '2026-11-01', '--until', '2026-12-01T12:00:00+01:00',
                          '--breaking-only', '--kinds', 'attribute_renamed', 'LAYER_RENAMED',
                          '--layer-ids', '360', '18935', '--app-dir', '/data', '--non-interactive', '--verbose'])  # fmt: skip

    assert options == SyncOptions(
        changelog=True, since=datetime(2026, 11, 1), until=datetime.fromisoformat('2026-12-01T12:00:00+01:00'),
        breaking_only=True, kinds=['ATTRIBUTE_RENAMED', 'LAYER_RENAMED'], layer_ids=[360, 18935], app_dir='/data',
        interactive=False, verbose=True,
    )  # fmt: skip
    assert parse_args(['--changelog']) == SyncOptions(changelog=True)


@pytest.mark.parametrize('arguments', [
    ['--since', '2026-11-01'], ['--until', '2026-11-01'], ['--breaking-only'], ['--kinds', 'LAYER_RENAMED'],
    ['--layer-ids', '360'], ['--resume', '--breaking-only'],
])  # fmt: skip
def test_changelog_filter_without_changelog_flag_is_rejected(arguments, capsys):
    with pytest.raises(SystemExit):
        parse_args(arguments)

    assert 'can only be used together with --changelog' in capsys.readouterr().err


@pytest.mark.parametrize('arguments', [
    ['--configure'], ['--resume'], ['--join'], ['--no-wait'], ['--federal-states', 'DE1'],
])  # fmt: skip
def test_changelog_flag_cannot_be_combined_with_the_flags_of_a_sync(arguments, capsys):
    with pytest.raises(SystemExit):
        parse_args(['--changelog', *arguments])

    assert f'cannot be combined with {arguments[0]}' in capsys.readouterr().err


def test_unknown_change_kind_on_the_command_line_is_rejected(capsys):
    with pytest.raises(SystemExit):
        parse_args(['--changelog', '--kinds', 'LAYER_PAINTED'])

    assert 'invalid choice' in capsys.readouterr().err
