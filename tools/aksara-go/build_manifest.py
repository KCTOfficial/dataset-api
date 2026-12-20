"""Rebuild aksara-go/manifest.json (and manifest-N.json per client level) from the files on disk and each
game's review records."""

import argparse
import os
import sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS_DIR)

from lib import jsonio, manifest, validator  # noqa: E402

DEFAULT_ROOT = os.path.normpath(os.path.join(TOOLS_DIR, "..", "..", "aksara-go"))


def build_and_write(root, version=None, **flags):
    """Validate, then write every manifest. Returns (level-1 manifest, report)."""
    report, built = write_all(root, version, **flags)
    return built[1], report


def write_all(root, version=None, **flags):
    """Validate (without the manifest check), then write one manifest per client level and delete manifests
    for levels no game needs any more. Returns (report, {level: manifest})."""
    report = validator.validate(root, check_manifest=False, **flags)
    invalid = {path for path, _, _ in report.violations}
    version = version or manifest.existing_version(root)
    top = manifest.max_level(root)
    built = {}
    for level in range(1, top + 1):
        built[level] = manifest.build(root, invalid, version=version, level=level)
        jsonio.write(os.path.join(root, manifest.manifest_name(level)), built[level])
    for name in os.listdir(root):
        match = manifest.MANIFEST_NAME.match(name)
        if match and match.group(1) and int(match.group(1)) > top:
            os.remove(os.path.join(root, name))
    return report, built


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Rebuild aksara-go/manifest.json.")
    parser.add_argument("--root", default=DEFAULT_ROOT, help="dataset root (default: aksara-go/)")
    parser.add_argument("--version", help="datasetVersion to write (default: keep the current one, else 1.0.0)")
    args = parser.parse_args(argv)
    if args.version and not manifest.SEMVER.match(args.version):
        parser.error("--version must look like 1.2.3")

    report, built = write_all(args.root, args.version)
    for level, data in built.items():
        files = [f for g in data["games"] for f in g["files"]]
        print(f"{manifest.manifest_name(level)}: {len(data['games'])} games, {len(files)} files, "
              f"{sum(f['questionCount'] for f in files)} questions, datasetVersion {data['datasetVersion']}")
    data = built[max(built)]
    files = [f for g in data["games"] for f in g["files"]]
    drafts = [f["path"] for f in files if f["status"] == "draft"]
    if drafts:
        print(f"{len(drafts)} draft file(s): {', '.join(drafts)}")
    if report.violations:
        print(f"warning: {len(report.violations)} violation(s); run validate.py for details")
    return 0


if __name__ == "__main__":
    sys.exit(main())
