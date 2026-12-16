import argparse
from .options import SyncOptions
from .schema import LayerChangeKind
from datetime import datetime
from typing import List, Optional

# Flags that only make sense with --changelog, and flags of a sync that --changelog cannot be combined with
CHANGELOG_FILTERS = {'since': '--since', 'until': '--until', 'breaking_only': '--breaking-only', 'kinds': '--kinds', 'layer_ids': '--layer-ids'}
SYNC_ONLY_FLAGS = {'configure': '--configure', 'resume': '--resume', 'join': '--join', 'federal_states': '--federal-states'}


def parse_args(argv: Optional[List[str]] = None) -> SyncOptions:
    """Parses the command line arguments into the options of a sync run."""
    parser = argparse.ArgumentParser(
        prog="Nefino GeoSync",
        description='Download available geodata from the Nefino API.',
        epilog='If you have further questions please reach out to us! The maintainers for this tool can be found on https://github.com/nefino/geosync-py.')
    parser.add_argument('-c', '--configure', action='store_true', help='Edit your existing configuration. The first-run wizard will be shown again, with your existing configuration pre-filled.')
    parser.add_argument('-r', '--resume', action='store_true', help='Resume checking for completed analyses and downloading them. This will skip the analysis start step.')
    parser.add_argument('--join', action='store_true', help='Join the per-state files of each layer into one file in this run, even if joining is not enabled in your configuration. Requires: pip install "nefino-geosync[join]".')
    parser.add_argument('-v', '--verbose', action='store_true', help='Print more information to the console.')
    parser.add_argument('--no-wait', dest='wait', action='store_false', help='Do not wait for analyses to finish. Starts or downloads what is possible right now and exits; analyses that are still running are downloaded by a later run, e.g. with --resume.')
    parser.add_argument('--federal-states', nargs='+', metavar='NUTS_CODE', help='Only start analyses for these federal states, given as NUTS codes (e.g. DE1 DE2, see https://de.wikipedia.org/wiki/NUTS:DE).')
    parser.add_argument('--app-dir', help='Directory for the configuration and the journal of downloaded analyses, instead of the default app directory.')
    parser.add_argument('--non-interactive', dest='interactive', action='store_false', help='Never prompt and raise errors instead of printing them and exiting, e.g. when running as an automated job. Requires an existing configuration.')
    parser.add_argument('--changelog', action='store_true', help='Only fetch and show the layer changelog, and save it as CSV and JSON files in the output folder. No analyses are started or downloaded.')
    parser.add_argument('--since', type=datetime.fromisoformat, metavar='ISO_TIME', help='With --changelog: start of the time range, e.g. 2026-11-01 or 2026-11-01T08:00:00+01:00 (UTC without an offset). Default: the last successful sync run.')
    parser.add_argument('--until', type=datetime.fromisoformat, metavar='ISO_TIME', help='With --changelog: end of the time range. Default: now.')
    parser.add_argument('--breaking-only', action='store_true', help='With --changelog: only entries with a change that can break an import of the layer data.')
    parser.add_argument('--kinds', nargs='+', type=str.upper, choices=LayerChangeKind.__choices__, metavar='KIND', help=f'With --changelog: only entries with a change of these kinds (not case-sensitive): {", ".join(LayerChangeKind.__choices__)}.')
    parser.add_argument('--layer-ids', nargs='+', type=int, metavar='ID', help='With --changelog: only entries of the layers with these IDs.')
    args = parser.parse_args(argv)
    if args.changelog:
        conflicts = [flag for name, flag in SYNC_ONLY_FLAGS.items() if getattr(args, name)]
        if not args.wait:
            conflicts.append('--no-wait')
        if conflicts:
            parser.error(f'--changelog only shows the layer changelog and cannot be combined with {", ".join(conflicts)}')
    else:
        filters = [flag for name, flag in CHANGELOG_FILTERS.items() if getattr(args, name)]
        if filters:
            parser.error(f'{", ".join(filters)} can only be used together with --changelog')
    return SyncOptions(**vars(args))
