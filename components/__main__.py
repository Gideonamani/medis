"""Command-line access to the shared component library."""

import argparse
import json

from components.registry import Library


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="Check variant, release and installation references")
    variant = commands.add_parser("variant", help="Show a variant and its release pins")
    variant.add_argument("part")
    installation = commands.add_parser("installation", help="Show components in a named engine configuration")
    installation.add_argument("engine")
    installation.add_argument("configuration")
    installation.add_argument("--station")
    used_in = commands.add_parser("used-in", help="Show configurations and stations that use a part")
    used_in.add_argument("part")
    callout = commands.add_parser("callout", help="Resolve a figure callout or parts-table reference")
    callout.add_argument("part")
    callout.add_argument("figure")
    callout.add_argument("reference", type=int)
    callout.add_argument("--numbering", choices=("figure", "table"), default="figure")
    args = parser.parse_args()

    try:
        library = Library()
        if args.command == "validate":
            result = {
                "variants": len(library.variants),
                "releases": sum(map(len, library.releases.values())),
                "engine_configurations": len(library.configurations),
            }
        elif args.command == "variant":
            record = library.variant(args.part)
            result = {**record, "releases": library.releases[record["id"]]}
        elif args.command == "installation":
            result = library.installation(args.engine, args.configuration, args.station)
        elif args.command == "used-in":
            result = library.used_in(args.part)
        else:
            result = library.callout(args.part, args.figure, args.reference, args.numbering)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
