#!/system/bin/sh
# Install a CA into the Android 14+ *runtime* trust store.
#
# The store Conscrypt actually reads is the APEX copy at
# /apex/com.android.conscrypt/cacerts, and Android mounts each APEX in a
# per-process mount namespace. adb shell has its own namespace, so a tmpfs
# mounted there is invisible to every app. Apps are forked from zygote and
# inherit zygote's namespace - so the mount has to happen inside zygote's.
#
# Result is lost on emulator reboot. Rerun after every restart.
#
# Usage: tools/setup_emulator.ps1 does all of this. By hand:
#   adb root
#   adb push %USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem /data/local/tmp/c8750f0d.0
#        (c8750f0d: the OpenSSL subject hash of mitmproxy's CA, the same for every install)
#   adb push tools/android_ca.sh /data/local/tmp/
#   adb shell sh /data/local/tmp/android_ca.sh c8750f0d.0
#   adb shell am force-stop <package>   # then relaunch so the app re-forks
set -e

CERT="$1"
STAGE=/data/local/tmp/cacerts
STORE=/apex/com.android.conscrypt/cacerts

if [ -z "$CERT" ]; then echo "usage: sh android_ca.sh <hash>.0 [zygote_pid]"; exit 2; fi
if [ ! -f "/data/local/tmp/$CERT" ]; then echo "missing /data/local/tmp/$CERT"; exit 3; fi

ZP="$2"
if [ -z "$ZP" ]; then ZP=$(pidof zygote64 2>/dev/null || pidof zygote 2>/dev/null); fi
if [ -z "$ZP" ]; then echo "could not determine zygote pid"; exit 4; fi

NS=nsenter
command -v nsenter >/dev/null 2>&1 || NS="toybox nsenter"

# stage the full existing set plus ours
mkdir -p "$STAGE"
cp "$STORE"/* "$STAGE"/ 2>/dev/null || true
cp "/data/local/tmp/$CERT" "$STAGE"/
chmod 644 "$STAGE"/*

# mount and populate strictly inside zygote's namespace
$NS -t "$ZP" -m -- sh -c "mount -t tmpfs tmpfs $STORE && cp $STAGE/* $STORE/ && chmod 644 $STORE/*"

echo "zygote=$ZP total=$($NS -t "$ZP" -m -- sh -c "ls $STORE | wc -l")"
$NS -t "$ZP" -m -- sh -c "ls $STORE | grep $CERT"
echo "next: adb shell am force-stop <package> ; relaunch the app"
