#!/bin/sh
set -eu
# Arguments are the pinned Zstandard and HTSlib source/build directories and output.
zstd=$1
hts=$2
output=$3
case "$(uname -s)" in
  Darwin) link=-dynamiclib ;;
  Linux) link=-shared ;;
  *) echo "Discovery build supports macOS and Linux" >&2; exit 1 ;;
esac
seek=$zstd/contrib/seekable_format
# Direct references force both static libraries' relevant objects into the library.
cc "$link" -fPIC -O3 -I"$zstd/lib" -I"$zstd/lib/common" -I"$hts" \
  "$seek/zstdseek_compress.c" "$seek/zstdseek_decompress.c" \
  "$(dirname "$0")/codecs.c" "$zstd/lib/libzstd.a" "$hts/libhts.a" \
  -lz -lm -lpthread -o "$output"
