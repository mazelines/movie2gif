#!/usr/bin/env bash
# Build a slim, statically-linked ffmpeg.exe for movie2gif and copy it to tools/.
#
# Prerequisites (MSYS2 UCRT64 shell):
#   pacman -S --needed --noconfirm base-devel \
#     mingw-w64-ucrt-x86_64-toolchain \
#     mingw-w64-ucrt-x86_64-nasm \
#     mingw-w64-ucrt-x86_64-yasm \
#     mingw-w64-ucrt-x86_64-pkgconf \
#     git diffutils make
#
# Run from MSYS2 UCRT64 shell:
#   bash scripts/build-slim-ffmpeg.sh
#
# Produces:
#   tools/ffmpeg.exe   (~5 MB, fully static)

set -euo pipefail

FFMPEG_VERSION="${FFMPEG_VERSION:-n7.1.2}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${BUILD_DIR:-$REPO_ROOT/.ffmpeg-build}"
SRC_DIR="$BUILD_DIR/FFmpeg-${FFMPEG_VERSION}"

mkdir -p "$BUILD_DIR"

if [ ! -d "$SRC_DIR" ]; then
  echo ">> Downloading ffmpeg $FFMPEG_VERSION source"
  cd "$BUILD_DIR"
  curl -L -o "ffmpeg-${FFMPEG_VERSION}.tar.gz" \
    "https://github.com/FFmpeg/FFmpeg/archive/refs/tags/${FFMPEG_VERSION}.tar.gz"
  tar xzf "ffmpeg-${FFMPEG_VERSION}.tar.gz"
fi

cd "$SRC_DIR"
make distclean 2>/dev/null || true

echo ">> Configuring ffmpeg (slim, static)"
./configure \
  --prefix="$BUILD_DIR/prefix" \
  --arch=x86_64 \
  --target-os=mingw64 \
  --enable-small \
  --enable-static --disable-shared \
  --pkg-config-flags=--static \
  --extra-ldflags="-static -static-libgcc" \
  --disable-everything --disable-autodetect \
  --enable-zlib \
  --disable-doc --disable-htmlpages --disable-manpages --disable-podpages --disable-txtpages \
  --disable-network --disable-debug \
  --disable-postproc --disable-avdevice --disable-swresample \
  --disable-ffplay --disable-ffprobe \
  --enable-protocol=file,pipe \
  --enable-demuxer=mov,matroska,avi,image2,png_pipe \
  --enable-decoder=h264,hevc,vp8,vp9,av1,mpeg4,mjpeg,png,rawvideo,gif \
  --enable-parser=h264,hevc,vp9,vp8,av1,mpeg4video,mjpeg,png \
  --enable-filter=fps,scale,palettegen,paletteuse,split,format,setpts,null,trim \
  --enable-encoder=gif,png,rawvideo \
  --enable-muxer=gif,image2 \
  --enable-bsf=h264_mp4toannexb,hevc_mp4toannexb

echo ">> Building (parallel)"
make -j"$(nproc)"

mkdir -p "$REPO_ROOT/tools"
cp -v ffmpeg.exe "$REPO_ROOT/tools/ffmpeg.exe"

echo ""
echo ">> Done. Slim ffmpeg copied to tools/ffmpeg.exe"
ls -lh "$REPO_ROOT/tools/ffmpeg.exe"
