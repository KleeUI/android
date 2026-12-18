#!/usr/bin/env bash
# Run from the Android source root, with this script and GridCheck.kt in the same folder.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -f -- "$work/Grid.kt" "$work/test.jar"; rmdir "$work"' EXIT
src=frameworks/base/packages/SystemUI/src/com/android/systemui/qs/panels/ui/compose/infinitegrid/InfiniteGridLayout.kt
sed -n '/^package /p; /^internal fun balanceKleeLastRow(/,/^}/p' "$src" > "$work/Grid.kt"
export JAVA_HOME="$PWD/prebuilts/jdk/jdk21/linux-x86"
external/kotlinc/bin/kotlinc "$work/Grid.kt" "$here/GridCheck.kt" -d "$work/test.jar"
"$JAVA_HOME/bin/java" -cp "$work/test.jar:external/kotlinc/lib/kotlin-stdlib.jar" \
    com.android.systemui.qs.panels.ui.compose.infinitegrid.GridCheckKt
