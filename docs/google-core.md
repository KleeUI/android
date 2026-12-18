# Optional Google core overlay for Cupid

The default Klee build does not bundle Google services. For a private
Android 17 ARM64 build, [extract_google_core.py](../tools/extract_google_core.py)
reproduces the 14 files used in the Cupid Google core integration. It reads a
local archive, preserves signed binaries and filters policy files. It leaves
the Android checkout, target files, images and device untouched.

## Extract and check the files

Use Linux with Python 3.9 or newer. Supply an authorized copy of
[MindTheGapps-17.0.0-arm64-20261127_104311.zip](https://github.com/MindTheGapps/17.0.0-arm64/releases/tag/MindTheGapps-17.0.0-arm64-20261127_104311).
Verify the archive signature against a trusted release key before extraction.
The tool checks the exact input SHA-256
`3e4cbb79d9b5caf74ebbbfaacf2097a59c48ad9432eaeff4c879842fda3bbd75`.
It does not run the recovery installer or verify the signing key.

From the Android source root, set `GAPPS_ZIP` to the archive path and run

```bash
work=$(mktemp -d)
python3 .repo/manifests/tools/extract_google_core.py "$GAPPS_ZIP" "$work/overlay" \
    > "$work/google-core.sha256" &&
    (cd "$work/overlay" && sha256sum -c ../google-core.sha256)
```

In a standalone manifest checkout use `tools/extract_google_core.py`.
Choose a new destination each time. The tool rejects a mismatched ZIP or
existing destination. It checks the sorted 14-file checksum list against
the tested SHA-256
`1708d734abac35651927d2e046b60960551cc3e1806fd3d5ae8b79d6f9257554`
before printing it to standard output.

- `PRODUCT/` contains the Google services APEX, Play Store, Google Partner
  Setup, contacts and calendar sync adapters, fs-verity certificate,
  selected permissions, system configuration and the GMS version init rule.
- `SYSTEM_EXT/` contains Google Services Framework and its privileged permissions.

Keep the archive and extracted binaries outside public source repositories.
The overlay excludes the Google setup wizard and unrelated applications.

## Integrate in a private build

1. Work on a fresh copy of compatible Cupid target files. Check for existing
   Google packages, APEXes and conflicting policy entries before merging the
   matching `PRODUCT/` and `SYSTEM_EXT/` trees. Stop on conflicts. The overlay
   alone cannot be installed or flashed.
2. Update both partition filesystem configs in `META/`. Use root ownership,
   0755 for new directories and 0644 for new regular files, with the correct
   SELinux labels. Keep the five APKs `PRESIGNED` in `META/apkcerts.txt` and
   preserve both APEX signatures in `META/apexkeys.txt`.
3. Regenerate affected images, APEX metadata and chained AVB metadata
   with the matching Android releasetools and your own authorized keys.
   Verify partition capacity, signatures and file hashes in the rebuilt
   images before creating a signed OTA. Do not reuse stale images.
4. Test boot, package resolution, permission enforcement, NFC host card
   emulation and account linking on a test device. Extraction alone does
   not establish device certification, Play Integrity or payment support.
