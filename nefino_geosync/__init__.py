"""Nefino GeoSync: download geodata from the Nefino API, from the command line or from Python."""

import logging
from .graphql_errors import GraphQLError
from .layer_changelog import fetch_layer_changelog
from .options import AnalysisInfo, SyncOptions, SyncResult
from .run import sync

__all__ = ['AnalysisInfo', 'GraphQLError', 'SyncOptions', 'SyncResult', 'fetch_layer_changelog', 'sync']

# a library leaves logging to the application; the command line sets up its own console output
logging.getLogger(__name__).addHandler(logging.NullHandler())
