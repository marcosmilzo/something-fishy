#!/bin/sh
# Compresses a large file as .zst. Does the packed copy unpack to exactly the same file?
#
#   sh scripts/pack_checked.sh FILE             packs and compares, keeps the original
#   sh scripts/pack_checked.sh FILE --remove    compares again, and removes the original only if both checksums are equal
#
# FILE.zst goes next to FILE. An existing FILE.zst is never written over, only checked.
set -eu
F=$1; Z=$F.zst
[ -f "$F" ] || { echo "no such file: $F"; exit 1; }
if [ ! -f "$Z" ]; then
  zstd -q -10 -T2 "$F" -o "$Z.part"   # two cores: other jobs may be running
  mv "$Z.part" "$Z"
fi
A=$(shasum -a 256 < "$F" | cut -d' ' -f1)
B=$(zstd -dc "$Z" | shasum -a 256 | cut -d' ' -f1)
echo "original $(stat -f %z "$F") bytes  $A"
echo "unpacked from $(stat -f %z "$Z") bytes  $B"
[ "$A" = "$B" ] || { echo "DIFFERENT: the original stays"; exit 1; }
echo "IDENTICAL"
if [ "${2:-}" = "--remove" ]; then rm "$F"; echo "original removed"; fi
