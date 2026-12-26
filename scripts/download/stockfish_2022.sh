#!/bin/sh
# Stockfish 15 (April 2022), the newest version when Chess.com wrote its report. Built here, next to the current one, which stays as it is.
#
#   sh scripts/download/stockfish_2022.sh
#
# Source code (GitHub, tag sf_15, GPL-3.0) and its neural network (26 MB download). The network's name is the start of its SHA-256: checked.
# Result: data/external/stockfish15/stockfish
set -eu
NET=nn-6877cd24400e.nnue
DIR=data/external/stockfish15
mkdir -p "$DIR/source"
curl -fsSL https://github.com/official-stockfish/Stockfish/archive/refs/tags/sf_15.tar.gz -o "$DIR/sf_15.tar.gz"
tar -xzf "$DIR/sf_15.tar.gz" -C "$DIR/source" --strip-components 1
curl -fsSL --compressed "https://tests.stockfishchess.org/api/nn/$NET" -o "$DIR/source/src/$NET"
SUM=$(shasum -a 256 "$DIR/source/src/$NET" | cut -c1-12)
[ "nn-$SUM.nnue" = "$NET" ] || { echo "network checksum differs: $SUM"; exit 1; }
# Today's compiler no longer knows this option (it became the default); removing it does not change how the engine plays.
sed -i '' 's/-fexperimental-new-pass-manager//' "$DIR/source/src/Makefile"
make -C "$DIR/source/src" -j2 build ARCH=apple-silicon COMP=clang > "$DIR/build.log" 2>&1 || { tail -20 "$DIR/build.log"; exit 1; }
cp "$DIR/source/src/stockfish" "$DIR/stockfish"
printf 'uci\nquit\n' | "$DIR/stockfish" | grep "id name"
du -sh "$DIR"
