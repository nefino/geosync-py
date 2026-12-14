import sgqlc.types
import sgqlc.types.datetime


schema = sgqlc.types.Schema()



########################################################################
# Scalars and Enumerations
########################################################################
Boolean = sgqlc.types.Boolean

class CRSType(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('EPSG_25832', 'EPSG_25833', 'EPSG_3035', 'EPSG_4326', 'EPSG_5243')


Date = sgqlc.types.datetime.Date

DateTime = sgqlc.types.datetime.DateTime

class Decimal(sgqlc.types.Scalar):
    __schema__ = schema


Float = sgqlc.types.Float

class Formula(sgqlc.types.Scalar):
    __schema__ = schema


class GeoAnalysisOperationType(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('EXCLUSION_CRITERIA', 'POSITIVE_CRITERIA', 'RESTRICTION_CRITERIA', 'SCENARIO_UNION')


class GeoLayerFilterOperator(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('CONTAINS', 'EQ', 'GT', 'GTE', 'LT', 'LTE', 'NEQ')


ID = sgqlc.types.ID

Int = sgqlc.types.Int

class LayerChangeAction(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('CREATED', 'DELETED', 'REGIONS_CHANGED', 'UPDATED')


class LayerChangeKind(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('ATTRIBUTE_ADDED', 'ATTRIBUTE_REMOVED', 'ATTRIBUTE_RENAMED', 'ATTRIBUTE_TYPE_CHANGED', 'CLUSTER_CHANGED', 'DATA_UPDATED', 'GEOMETRY_TYPE_CHANGED', 'LAYER_ADDED', 'LAYER_REMOVED', 'LAYER_RENAMED', 'REGIONS_ADDED', 'REGIONS_REMOVED')


class OutputObjectType(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('GPKG', 'QGIS_PRJ', 'SHP')


class PlaceTypeGeo(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('ADMINISTRATIVE_UNIT_GEO', 'COUNTRY', 'COUNTY_GEO', 'FEDERAL_STATE_GEO', 'LOCAL_ADMINISTRATIVE_UNITS_GEO', 'PLANNING_REGIONS_GEO')


class PlaceTypeNews(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('ADMINISTRATIVE_UNIT', 'COUNTRY', 'COUNTY', 'FEDERAL_STATE', 'LOCAL_ADMINISTRATIVE_UNITS', 'PLANNING_REGIONS')


class ScopeType(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('ADMINISTRATIVE_UNIT', 'COUNTY', 'FEDERAL_STATE', 'LOCAL_ADMINISTRATIVE_UNIT', 'PLANNING_REGION', 'POLYGON', 'RADIUS', 'SQUARE')


class Status(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('ERROR', 'PENDING', 'RUNNING', 'SUCCESS')


String = sgqlc.types.String

class TemplateEnergyType(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('BATTERY_STORAGE', 'DATA_CENTER', 'HYDROGEN', 'NOT_DEFINED', 'SOLAR', 'WIND')


class TemplatePlanStatus(sgqlc.types.Enum):
    __schema__ = schema
    __choices__ = ('APPROVED', 'NOT_DEFINED', 'PLANNED')


class UUID(sgqlc.types.Scalar):
    __schema__ = schema



########################################################################
# Input Objects
########################################################################
class CoordinateInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('lon', 'lat')
    lon = sgqlc.types.Field(sgqlc.types.non_null(Float), graphql_name='lon')
    lat = sgqlc.types.Field(sgqlc.types.non_null(Float), graphql_name='lat')


class GeoAnalysisBufferInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('formula',)
    formula = sgqlc.types.Field(sgqlc.types.non_null(Formula), graphql_name='formula')


class GeoAnalysisInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('name', 'specs')
    name = sgqlc.types.Field(String, graphql_name='name')
    specs = sgqlc.types.Field(sgqlc.types.non_null('GeoAnalysisObjectInput'), graphql_name='specs')


class GeoAnalysisLayerFilterInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('attribute', 'operator', 'value')
    attribute = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='attribute')
    operator = sgqlc.types.Field(sgqlc.types.non_null(GeoLayerFilterOperator), graphql_name='operator')
    value = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='value')


class GeoAnalysisLayerInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('layer_name', 'buffers', 'filter_key', 'filters', 'buffer_m')
    layer_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='layerName')
    buffers = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisBufferInput)), graphql_name='buffers')
    filter_key = sgqlc.types.Field(String, graphql_name='filterKey')
    filters = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisLayerFilterInput)), graphql_name='filters')
    buffer_m = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(Int)), graphql_name='bufferM')


class GeoAnalysisObjectInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('coordinate', 'scope', 'requests', 'operations', 'output', 'variables', 'variants', 'sources', 'legal_basis_date', 'template_id')
    coordinate = sgqlc.types.Field(CoordinateInput, graphql_name='coordinate')
    scope = sgqlc.types.Field(sgqlc.types.non_null('GeoAnalysisScopeInput'), graphql_name='scope')
    requests = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisRequestInput'))), graphql_name='requests')
    operations = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisOperationInput'))), graphql_name='operations')
    output = sgqlc.types.Field(sgqlc.types.non_null('GeoAnalysisOutputFormatInput'), graphql_name='output')
    variables = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisVariableInput')), graphql_name='variables')
    variants = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisVariantInput')), graphql_name='variants')
    sources = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null('SourceInput')), graphql_name='sources')
    legal_basis_date = sgqlc.types.Field(Date, graphql_name='legalBasisDate')
    template_id = sgqlc.types.Field(Int, graphql_name='templateId')


class GeoAnalysisOperandInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('cluster_name', 'layer_name', 'filter_key', 'formula', 'source_refs', 'justification')
    cluster_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='clusterName')
    layer_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='layerName')
    filter_key = sgqlc.types.Field(String, graphql_name='filterKey')
    formula = sgqlc.types.Field(sgqlc.types.non_null(Formula), graphql_name='formula')
    source_refs = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(Int)), graphql_name='sourceRefs')
    justification = sgqlc.types.Field(String, graphql_name='justification')


class GeoAnalysisOperationInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('operation_name', 'operands', 'scenario_inputs', 'operation_type')
    operation_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='operationName')
    operands = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisOperandInput)), graphql_name='operands')
    scenario_inputs = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(String)), graphql_name='scenarioInputs')
    operation_type = sgqlc.types.Field(GeoAnalysisOperationType, graphql_name='operationType')


class GeoAnalysisOutputFormatInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('template_name', 'type', 'crs')
    template_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='templateName')
    type = sgqlc.types.Field(sgqlc.types.non_null(OutputObjectType), graphql_name='type')
    crs = sgqlc.types.Field(sgqlc.types.non_null(CRSType), graphql_name='crs')


class GeoAnalysisRequestInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('cluster_name', 'layers')
    cluster_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='clusterName')
    layers = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisLayerInput))), graphql_name='layers')


class GeoAnalysisScopeInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('type', 'radius', 'sides', 'polygon', 'place')
    type = sgqlc.types.Field(sgqlc.types.non_null(ScopeType), graphql_name='type')
    radius = sgqlc.types.Field(Float, graphql_name='radius')
    sides = sgqlc.types.Field(Float, graphql_name='sides')
    polygon = sgqlc.types.Field(String, graphql_name='polygon')
    place = sgqlc.types.Field(String, graphql_name='place')


class GeoAnalysisVariableInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('name', 'label', 'expression')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    label = sgqlc.types.Field(String, graphql_name='label')
    expression = sgqlc.types.Field(Formula, graphql_name='expression')


class GeoAnalysisVariantInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('name', 'values')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    values = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisVariantValueInput'))), graphql_name='values')


class GeoAnalysisVariantValueInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('name', 'value')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    value = sgqlc.types.Field(sgqlc.types.non_null(Float), graphql_name='value')


class LayerChangelogInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('layer_id', 'cluster_id', 'layer_name', 'cluster_name', 'timestamp_start', 'timestamp_end', 'changed_field', 'action', 'layer_ids', 'breaking_only', 'kinds')
    layer_id = sgqlc.types.Field(Int, graphql_name='layerId')
    cluster_id = sgqlc.types.Field(Int, graphql_name='clusterId')
    layer_name = sgqlc.types.Field(String, graphql_name='layerName')
    cluster_name = sgqlc.types.Field(String, graphql_name='clusterName')
    timestamp_start = sgqlc.types.Field(DateTime, graphql_name='timestampStart')
    timestamp_end = sgqlc.types.Field(DateTime, graphql_name='timestampEnd')
    changed_field = sgqlc.types.Field(String, graphql_name='changedField')
    action = sgqlc.types.Field(LayerChangeAction, graphql_name='action')
    layer_ids = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(Int)), graphql_name='layerIds')
    breaking_only = sgqlc.types.Field(Boolean, graphql_name='breakingOnly')
    kinds = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(LayerChangeKind)), graphql_name='kinds')


class SourceInput(sgqlc.types.Input):
    __schema__ = schema
    __field_names__ = ('url', 'name', 'missing_criteria')
    url = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='url')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    missing_criteria = sgqlc.types.Field(String, graphql_name='missingCriteria')



########################################################################
# Output Objects and Interfaces
########################################################################
class Coordinate(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('lon', 'lat')
    lon = sgqlc.types.Field(sgqlc.types.non_null(Float), graphql_name='lon')
    lat = sgqlc.types.Field(sgqlc.types.non_null(Float), graphql_name='lat')


class FormValues(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('operations', 'requests')
    operations = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisOperation'))), graphql_name='operations')
    requests = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisRequest'))), graphql_name='requests')


class GeoAnalysisBuffer(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('formula', 'buffer_m', 'variants')
    formula = sgqlc.types.Field(sgqlc.types.non_null(Formula), graphql_name='formula')
    buffer_m = sgqlc.types.Field(Decimal, graphql_name='bufferM')
    variants = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(String))), graphql_name='variants')


class GeoAnalysisLayer(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('layer_name', 'buffers', 'filter_key', 'filters', 'display_name')
    layer_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='layerName')
    buffers = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisBuffer))), graphql_name='buffers')
    filter_key = sgqlc.types.Field(String, graphql_name='filterKey')
    filters = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisLayerFilter'))), graphql_name='filters')
    display_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='displayName')


class GeoAnalysisLayerFilter(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('attribute', 'operator', 'value')
    attribute = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='attribute')
    operator = sgqlc.types.Field(sgqlc.types.non_null(GeoLayerFilterOperator), graphql_name='operator')
    value = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='value')


class GeoAnalysisOperand(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('cluster_name', 'layer_name', 'filter_key', 'formula', 'source_refs', 'justification', 'buffer_m')
    cluster_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='clusterName')
    layer_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='layerName')
    filter_key = sgqlc.types.Field(String, graphql_name='filterKey')
    formula = sgqlc.types.Field(sgqlc.types.non_null(Formula), graphql_name='formula')
    source_refs = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(Int))), graphql_name='sourceRefs')
    justification = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='justification')
    buffer_m = sgqlc.types.Field(Decimal, graphql_name='bufferM')


class GeoAnalysisOperation(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('operation_name', 'variant', 'operands', 'scenario_inputs', 'expression', 'operation_type', 'operation_layers')
    operation_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='operationName')
    variant = sgqlc.types.Field(String, graphql_name='variant')
    operands = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisOperand))), graphql_name='operands')
    scenario_inputs = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(String))), graphql_name='scenarioInputs')
    expression = sgqlc.types.Field(String, graphql_name='expression')
    operation_type = sgqlc.types.Field(sgqlc.types.non_null(GeoAnalysisOperationType), graphql_name='operationType')
    operation_layers = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('OperationLayerResultType'))), graphql_name='operationLayers')


class GeoAnalysisOutputFormat(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('template_name', 'type', 'crs')
    template_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='templateName')
    type = sgqlc.types.Field(sgqlc.types.non_null(OutputObjectType), graphql_name='type')
    crs = sgqlc.types.Field(sgqlc.types.non_null(CRSType), graphql_name='crs')


class GeoAnalysisRequest(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('cluster_name', 'layers')
    cluster_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='clusterName')
    layers = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisLayer))), graphql_name='layers')


class GeoAnalysisScope(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('type', 'radius', 'sides', 'polygon', 'place')
    type = sgqlc.types.Field(sgqlc.types.non_null(ScopeType), graphql_name='type')
    radius = sgqlc.types.Field(Float, graphql_name='radius')
    sides = sgqlc.types.Field(Float, graphql_name='sides')
    polygon = sgqlc.types.Field(String, graphql_name='polygon')
    place = sgqlc.types.Field(String, graphql_name='place')


class GeoAnalysisSpecs(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('coordinate', 'scope', 'operations', 'output', 'variables', 'variants', 'sources', 'template_id', 'template_title', 'requests', 'legal_basis_date')
    coordinate = sgqlc.types.Field(Coordinate, graphql_name='coordinate')
    scope = sgqlc.types.Field(sgqlc.types.non_null(GeoAnalysisScope), graphql_name='scope')
    operations = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisOperation))), graphql_name='operations')
    output = sgqlc.types.Field(sgqlc.types.non_null(GeoAnalysisOutputFormat), graphql_name='output')
    variables = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisVariable'))), graphql_name='variables')
    variants = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisVariant'))), graphql_name='variants')
    sources = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('SourceType'))), graphql_name='sources')
    template_id = sgqlc.types.Field(Int, graphql_name='templateId')
    template_title = sgqlc.types.Field(String, graphql_name='templateTitle')
    requests = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisRequest))), graphql_name='requests')
    legal_basis_date = sgqlc.types.Field(Date, graphql_name='legalBasisDate')


class GeoAnalysisVariable(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('name', 'expression', 'label', 'value')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    expression = sgqlc.types.Field(Formula, graphql_name='expression')
    label = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='label')
    value = sgqlc.types.Field(Decimal, graphql_name='value')


class GeoAnalysisVariant(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('name', 'values')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    values = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('GeoAnalysisVariantValue'))), graphql_name='values')


class GeoAnalysisVariantValue(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('name', 'value')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    value = sgqlc.types.Field(sgqlc.types.non_null(Decimal), graphql_name='value')


class LayerChange(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('kind', 'breaking', 'attribute', 'before', 'after', 'replaced_by')
    kind = sgqlc.types.Field(sgqlc.types.non_null(LayerChangeKind), graphql_name='kind')
    breaking = sgqlc.types.Field(sgqlc.types.non_null(Boolean), graphql_name='breaking')
    attribute = sgqlc.types.Field(String, graphql_name='attribute')
    before = sgqlc.types.Field(String, graphql_name='before')
    after = sgqlc.types.Field(String, graphql_name='after')
    replaced_by = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(String)), graphql_name='replacedBy')


class MinimalAnalysis(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('pk', 'started_at', 'status', 'url', 'specs')
    pk = sgqlc.types.Field(sgqlc.types.non_null(ID), graphql_name='pk')
    started_at = sgqlc.types.Field(DateTime, graphql_name='startedAt')
    status = sgqlc.types.Field(sgqlc.types.non_null(Status), graphql_name='status')
    url = sgqlc.types.Field(String, graphql_name='url')
    specs = sgqlc.types.Field(GeoAnalysisSpecs, graphql_name='specs')


class MinimalAreasEnabled(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('all_areas_enabled', 'enabled_states')
    all_areas_enabled = sgqlc.types.Field(sgqlc.types.non_null(Boolean), graphql_name='allAreasEnabled')
    enabled_states = sgqlc.types.Field(sgqlc.types.list_of('PlaceIdentifier'), graphql_name='enabledStates')


class MinimalCluster(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('id', 'name', 'layers', 'localized_title', 'has_access')
    id = sgqlc.types.Field(sgqlc.types.non_null(Int), graphql_name='id')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    layers = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null('MinimalLayer'))), graphql_name='layers')
    localized_title = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='localizedTitle')
    has_access = sgqlc.types.Field(Boolean, graphql_name='hasAccess')


class MinimalGeoAccessRule(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('all_clusters_enabled', 'clusters', 'places')
    all_clusters_enabled = sgqlc.types.Field(sgqlc.types.non_null(Boolean), graphql_name='allClustersEnabled')
    clusters = sgqlc.types.Field(sgqlc.types.list_of(String), graphql_name='clusters')
    places = sgqlc.types.Field(sgqlc.types.list_of(String), graphql_name='places')


class MinimalLayer(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('id', 'name', 'last_update', 'is_regional', 'localized_title', 'pre_buffer')
    id = sgqlc.types.Field(sgqlc.types.non_null(Int), graphql_name='id')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    last_update = sgqlc.types.Field(DateTime, graphql_name='lastUpdate')
    is_regional = sgqlc.types.Field(sgqlc.types.non_null(Boolean), graphql_name='isRegional')
    localized_title = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='localizedTitle')
    pre_buffer = sgqlc.types.Field(sgqlc.types.non_null(Int), graphql_name='preBuffer')


class MinimalLayerChangelog(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('id', 'layer_id', 'action', 'timestamp', 'layer_name', 'cluster_id', 'cluster_name', 'geometry_type', 'attributes', 'last_update', 'is_regional', 'regional_places', 'changed_fields', 'update_type', 'region_action', 'affected_places', 'changes')
    id = sgqlc.types.Field(sgqlc.types.non_null(ID), graphql_name='id')
    layer_id = sgqlc.types.Field(sgqlc.types.non_null(Int), graphql_name='layerId')
    action = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='action')
    timestamp = sgqlc.types.Field(sgqlc.types.non_null(DateTime), graphql_name='timestamp')
    layer_name = sgqlc.types.Field(String, graphql_name='layerName')
    cluster_id = sgqlc.types.Field(Int, graphql_name='clusterId')
    cluster_name = sgqlc.types.Field(String, graphql_name='clusterName')
    geometry_type = sgqlc.types.Field(String, graphql_name='geometryType')
    attributes = sgqlc.types.Field(sgqlc.types.list_of(String), graphql_name='attributes')
    last_update = sgqlc.types.Field(DateTime, graphql_name='lastUpdate')
    is_regional = sgqlc.types.Field(Boolean, graphql_name='isRegional')
    regional_places = sgqlc.types.Field(sgqlc.types.list_of(String), graphql_name='regionalPlaces')
    changed_fields = sgqlc.types.Field(sgqlc.types.list_of(String), graphql_name='changedFields')
    update_type = sgqlc.types.Field(String, graphql_name='updateType')
    region_action = sgqlc.types.Field(String, graphql_name='regionAction')
    affected_places = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(String)), graphql_name='affectedPlaces')
    changes = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null(LayerChange)), graphql_name='changes')


class MinimalTemplate(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('pk', 'last_update', 'additional_info', 'title', 'legal_basis_date', 'energy_type', 'plan_status', 'sources', 'variables', 'place_type', 'place_name', 'form_values')
    pk = sgqlc.types.Field(sgqlc.types.non_null(ID), graphql_name='pk')
    last_update = sgqlc.types.Field(sgqlc.types.non_null(DateTime), graphql_name='lastUpdate')
    additional_info = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='additionalInfo')
    title = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='title')
    legal_basis_date = sgqlc.types.Field(Date, graphql_name='legalBasisDate')
    energy_type = sgqlc.types.Field(sgqlc.types.non_null(TemplateEnergyType), graphql_name='energyType')
    plan_status = sgqlc.types.Field(sgqlc.types.non_null(TemplatePlanStatus), graphql_name='planStatus')
    sources = sgqlc.types.Field(sgqlc.types.list_of(sgqlc.types.non_null('SourceType')), graphql_name='sources')
    variables = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(sgqlc.types.non_null(GeoAnalysisVariable))), graphql_name='variables')
    place_type = sgqlc.types.Field(sgqlc.types.non_null(PlaceTypeGeo), graphql_name='placeType')
    place_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='placeName')
    form_values = sgqlc.types.Field(sgqlc.types.non_null(FormValues), graphql_name='formValues')


class Mutation(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('start_analysis',)
    start_analysis = sgqlc.types.Field(MinimalAnalysis, graphql_name='startAnalysis', args=sgqlc.types.ArgDict((
        ('inputs', sgqlc.types.Arg(sgqlc.types.non_null(GeoAnalysisInput), graphql_name='inputs', default=None)),
))
    )


class OperationLayerResultType(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('cluster_name', 'layer_name', 'filter_key', 'formula', 'buffer', 'tile_source_layer_id')
    cluster_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='clusterName')
    layer_name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='layerName')
    filter_key = sgqlc.types.Field(String, graphql_name='filterKey')
    formula = sgqlc.types.Field(Formula, graphql_name='formula')
    buffer = sgqlc.types.Field(Decimal, graphql_name='buffer')
    tile_source_layer_id = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='tileSourceLayerId')


class PlaceIdentifier(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('place_id', 'place_type')
    place_id = sgqlc.types.Field(sgqlc.types.non_null(ID), graphql_name='placeId')
    place_type = sgqlc.types.Field(sgqlc.types.non_null(PlaceTypeNews), graphql_name='placeType')


class Query(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('analysis_metadata', 'allowed_analysis_areas', 'clusters', 'regional_layers', 'access_rules', 'analysis_templates', 'layer_changelog')
    analysis_metadata = sgqlc.types.Field(sgqlc.types.list_of(MinimalAnalysis), graphql_name='analysisMetadata', args=sgqlc.types.ArgDict((
        ('analysis_id', sgqlc.types.Arg(UUID, graphql_name='analysisId', default=None)),
))
    )
    allowed_analysis_areas = sgqlc.types.Field(MinimalAreasEnabled, graphql_name='allowedAnalysisAreas')
    clusters = sgqlc.types.Field(sgqlc.types.list_of(MinimalCluster), graphql_name='clusters')
    regional_layers = sgqlc.types.Field(sgqlc.types.list_of(MinimalLayer), graphql_name='regionalLayers', args=sgqlc.types.ArgDict((
        ('place_id', sgqlc.types.Arg(sgqlc.types.non_null(String), graphql_name='placeId', default=None)),
        ('place_type', sgqlc.types.Arg(PlaceTypeGeo, graphql_name='placeType', default=None)),
))
    )
    access_rules = sgqlc.types.Field(sgqlc.types.list_of(MinimalGeoAccessRule), graphql_name='accessRules')
    analysis_templates = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(MinimalTemplate)), graphql_name='analysisTemplates')
    layer_changelog = sgqlc.types.Field(sgqlc.types.non_null(sgqlc.types.list_of(MinimalLayerChangelog)), graphql_name='layerChangelog', args=sgqlc.types.ArgDict((
        ('inputs', sgqlc.types.Arg(LayerChangelogInput, graphql_name='inputs', default=None)),
))
    )


class SourceType(sgqlc.types.Type):
    __schema__ = schema
    __field_names__ = ('url', 'name', 'missing_criteria')
    url = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='url')
    name = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='name')
    missing_criteria = sgqlc.types.Field(sgqlc.types.non_null(String), graphql_name='missingCriteria')



########################################################################
# Unions
########################################################################

########################################################################
# Schema Entry Points
########################################################################
schema.query_type = Query
schema.mutation_type = Mutation
schema.subscription_type = None

