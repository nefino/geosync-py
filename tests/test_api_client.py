from nefino_geosync.api_client import local_availability_operation
from types import SimpleNamespace


def test_regional_layers_are_queried_by_place_id_only():
    availability = SimpleNamespace(allowed_analysis_areas=SimpleNamespace(
        all_areas_enabled=False, enabled_states=[SimpleNamespace(place_id='DE1'), SimpleNamespace(place_id='DEG')]))  # fmt: skip

    query = str(local_availability_operation(availability))

    # the API ignores the deprecated placeType, and a schema generated from the API does not have it
    assert 'regionalLayers_DE1: regionalLayers(placeId: "DE1") {' in query
    assert 'regionalLayers_DEG: regionalLayers(placeId: "DEG") {' in query
    assert 'placeType' not in query
