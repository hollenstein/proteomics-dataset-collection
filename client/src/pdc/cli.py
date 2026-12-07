"""Command-line interface: ``pdc list`` and ``pdc fetch ID [PATH]``."""

import argparse

from pdc.fetch import fetch_dataset, fetch_file, list_datasets, resolve


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="pdc", description="Proteomics Dataset Collection client (prototype)."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="print the identifiers of all datasets")
    fetch = commands.add_parser(
        "fetch", help="download a dataset, or one file of it, and print its path"
    )
    fetch.add_argument(
        "id", metavar="ID", help="dataset identifier, collection/dataset@version"
    )
    fetch.add_argument(
        "path",
        nargs="?",
        metavar="PATH",
        help="target path of one file, as listed in the manifest",
    )
    args = parser.parse_args(argv)

    if args.command == "list":
        for identifier in list_datasets():
            print(identifier)
    else:
        ds = resolve(args.id)
        print(fetch_dataset(ds) if args.path is None else fetch_file(ds, args.path))
