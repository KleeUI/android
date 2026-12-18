#!/usr/bin/env python3
#
# Copyright (C) 2026 The KleeUI Project
#
# SPDX-License-Identifier: Apache-2.0

"""Extract the optional Android 17 Google core overlay into a new directory."""

import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile


# MindTheGapps-17.0.0-arm64-20261127_104311.zip and the sha256sum receipt
# of the 14 files used for the Cupid core integration.
ARCHIVE_SHA256 = "3e4cbb79d9b5caf74ebbbfaacf2097a59c48ad9432eaeff4c879842fda3bbd75"
RECEIPT_SHA256 = "1708d734abac35651927d2e046b60960551cc3e1806fd3d5ae8b79d6f9257554"

COPY = (
    "PRODUCT/apex/com.google.android.gmssystem.prodvic.apex",
    "PRODUCT/priv-app/Phonesky/Phonesky.apk",
    "PRODUCT/priv-app/GooglePartnerSetup/GooglePartnerSetup.apk",
    "PRODUCT/app/GoogleContactsSyncAdapter/GoogleContactsSyncAdapter.apk",
    "PRODUCT/app/GoogleCalendarSyncAdapter/GoogleCalendarSyncAdapter.apk",
    "SYSTEM_EXT/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk",
    "PRODUCT/etc/security/fsverity/gms_fsverity_cert.der",
    "PRODUCT/etc/sysconfig/allowed_apex_com.google.android.gmssystem.xml",
)
PACKAGES = {"com.google.android.gms", "com.android.vending", "com.google.android.partnersetup"}
POLICIES = {
    "allow-in-power-save",
    "allow-in-data-usage-save",
    "allow-in-power-save-except-idle",
    "app-link",
    "update-ownership",
    "rollback-whitelisted-app",
}
FEATURES = {"com.google.android.feature.GOOGLE_BUILD", "com.google.android.feature.GOOGLE_EXPERIENCE"}
INIT = "PRODUCT/etc/init/gapps.rc"
GMS_VERSION = b"setprop ro.com.google.gmsversion 17_202606"


def is_gsf(node):
    return node.get("package") == "com.google.android.gsf"


def keep_policy(node):
    return node.tag == "allow-implicit-broadcast" or (
        node.get("package") in PACKAGES and node.tag in POLICIES
    )


FILTER = {
    "PRODUCT/etc/permissions/privapp-permissions-google-product.xml":
        lambda node: node.get("package") in PACKAGES,
    "SYSTEM_EXT/etc/permissions/privapp-permissions-google-system_ext.xml": is_gsf,
    "PRODUCT/etc/sysconfig/google-hiddenapi-package-allowlist.xml": is_gsf,
    "PRODUCT/etc/sysconfig/sysconfig-mtg.xml": lambda node: node.get("name") in FEATURES,
    "PRODUCT/etc/sysconfig/google.xml": keep_policy,
}


def digest(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(block)
    return result.hexdigest()


def write_member(archive, directory, name):
    # Only build paths from the fixed allowlist. Do not run the ZIP installer.
    partition, relative = name.split("/", 1)
    member = f"system/{partition.lower()}/{relative}"
    target = directory / name
    target.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(member) as source, target.open("xb") as output:
        if name in FILTER:
            root = ET.parse(source).getroot()
            root[:] = [child for child in root if FILTER[name](child)]
            if not len(root):
                raise ValueError(f"Empty policy after filtering {name}")
            ET.indent(root, space="    ")
            output.write(ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n")
        elif name == INIT:
            if GMS_VERSION not in source.read():
                raise ValueError("Unexpected Google services version")
            output.write(b"on init\n    " + GMS_VERSION + b"\n")
        else:
            shutil.copyfileobj(source, output, 1024 * 1024)
    with target.open("rb") as result:
        return f"{digest(result)}  {name}\n"


def extract(package, destination):
    with package.open("rb") as stream:
        if digest(stream) != ARCHIVE_SHA256:
            raise ValueError("Archive SHA-256 mismatch. See docs/google-core.md for the supported ZIP.")
        with ZipFile(stream) as archive:
            destination.mkdir(mode=0o700)
            try:
                names = sorted((*COPY, *FILTER, INIT))
                records = "".join(write_member(archive, destination, name) for name in names)
                receipt = records.encode("ascii")
                if hashlib.sha256(receipt).hexdigest() != RECEIPT_SHA256:
                    raise ValueError("Overlay differs from the tested 14-file set")
                return receipt
            except (Exception, KeyboardInterrupt):
                # The directory was created by this invocation, never supplied pre-populated.
                shutil.rmtree(destination)
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="verified MindTheGapps ARM64 ZIP")
    parser.add_argument("destination", type=Path, help="new overlay directory outside the source tree")
    args = parser.parse_args()
    try:
        sys.stdout.buffer.write(extract(args.archive, args.destination))
    except (BadZipFile, ET.ParseError, KeyError, OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
