#!/usr/bin/env bash
# Builds an APK for Sony's camera app platform (Android 2.3.7, API 10) without Gradle.
# Run in the sony-app-build image:
#   build-apk.sh <app dir> <out.apk> [extra jars to bundle...]
# <app dir> holds AndroidManifest.xml, src/ (Java), res/ and optionally libs/ (more jars to bundle)
# and jni/ (C sources: built with the NDK as armeabi .so files, see Android.mk there).
# Signed with a debug key (v1 JAR signature, the only one Android 2.3 reads), kept in
# /keys/debug.keystore so every build is signed the same and the camera accepts updates.
set -euo pipefail
APP=$(cd "$1" && pwd); OUT=$2; shift 2
EXTRA=("$@")
W=$(mktemp -d)
BT=$BUILD_TOOLS
STUBS=/opt/omf/stubs.jar FRAMEWORK=/opt/omf/framework.jar
mkdir -p "$W/gen" "$W/classes" "$W/apk"

# resources -> R.java
RES=(); [ -d "$APP/res" ] && RES=(-S "$APP/res")
"$BT/aapt" package -f -m -J "$W/gen" -M "$APP/AndroidManifest.xml" "${RES[@]}" -I "$ANDROID_JAR"

# Java -> classes (against Android 2.3; Sony's APIs from the stubs, which the camera provides)
JARS=("$FRAMEWORK" "${EXTRA[@]}")
[ -d "$APP/libs" ] && JARS+=($(find "$APP/libs" -name '*.jar'))
CP=$(IFS=:; echo "$STUBS:${JARS[*]}")
find "$APP/src" "$W/gen" -name '*.java' > "$W/sources"
javac -nowarn -Xlint:-options -source 1.6 -target 1.6 -encoding UTF-8 -bootclasspath "$ANDROID_JAR" -cp "$CP" \
      -d "$W/classes" @"$W/sources"

# classes + bundled jars -> classes.dex (the stubs are not bundled: the camera has the real ones)
"$BT/dx" --dex --output="$W/apk/classes.dex" "$W/classes" "${JARS[@]}"

# native code (optional): jni/ -> lib/armeabi/*.so
if [ -d "$APP/jni" ]; then
    "$NDK/ndk-build" -s -C "$APP" NDK_PROJECT_PATH="$APP" NDK_OUT="$W/ndk-obj" NDK_LIBS_OUT="$W/apk/lib" \
        APP_PLATFORM=android-9 APP_ABI=armeabi NDK_TOOLCHAIN_VERSION=4.9
fi

# package (assets/ as they are), align, sign
ASSETS=(); [ -d "$APP/assets" ] && ASSETS=(-A "$APP/assets")
"$BT/aapt" package -f -M "$APP/AndroidManifest.xml" "${RES[@]}" "${ASSETS[@]}" -I "$ANDROID_JAR" -F "$W/unaligned.apk"
(cd "$W/apk" && "$BT/aapt" add -k "$W/unaligned.apk" classes.dex > /dev/null \
    && if [ -d lib ]; then find lib -type f | xargs "$BT/aapt" add "$W/unaligned.apk" > /dev/null; fi)
"$BT/zipalign" -f 4 "$W/unaligned.apk" "$W/aligned.apk"
mkdir -p /keys
[ -f /keys/debug.keystore ] || keytool -genkeypair -keystore /keys/debug.keystore -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US" > /dev/null 2>&1
"$BT/apksigner" sign --ks /keys/debug.keystore --ks-pass pass:android --key-pass pass:android \
    --v1-signing-enabled true --v2-signing-enabled false --min-sdk-version 10 --out "$OUT" "$W/aligned.apk"
"$BT/apksigner" verify --min-sdk-version 10 "$OUT"
ls -la "$OUT"
rm -rf "$W"
