#!/bin/sh
# Roda DENTRO do container debian:trixie armhf (runner arm do GHA).
# Kodi do Debian (versao fixa) + arquivos aml/ + patches/ deste repo.
set -eux
VER=2:21.2+dfsg-4
R=/w
export DEBIAN_FRONTEND=noninteractive
sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources
apt-get update -q
apt-get install -y -q --no-install-recommends ccache dpkg-dev devscripts quilt fakeroot ca-certificates curl
apt-get build-dep -y -q "kodi=$VER"

# libamcodec (artefato do workflow libamcodec, mesma glibc/abi)
if [ -d $R/libamcodec-armhf ]; then
  cp -a $R/libamcodec-armhf/usr/. /usr/
fi

mkdir -p /b && cd /b
apt-get source -q "kodi=$VER"
cd kodi-*/

# 1) arquivos intocados do CoreELEC (kodi/ce) e compat novos (kodi/compat)
cp -a $R/kodi/ce/xbmc/. xbmc/
cp -a $R/kodi/compat/xbmc/. xbmc/
# 2) adaptacoes desses arquivos ao S805 e 3) ganchos no Kodi do Debian
for p in $R/kodi/ce-patches/*.patch $R/kodi/patches/*.patch; do
  [ -f "$p" ] || continue
  echo "== $p"; patch -p1 --no-backup-if-mismatch < "$p"
done

if [ "${MODO:-deb}" = check ]; then
  # so configura e compila os objetos do AML (iteracao rapida)
  export DEB_BUILD_OPTIONS="nocheck"
  debian/rules override_dh_auto_configure > /tmp/conf.log 2>&1 || { grep -n -A12 "CMake Error" /tmp/conf.log | head -n 80; ls xbmc/utils/AML*; exit 1; }
  B=$(ls -d obj-*)
  rc=0
  for o in AMLCodec DVDVideoCodecAmlogic RendererAML AMLUtils ScreenshotAML WinSystemGbmGLESContext DVDSubtitlesLibass OverlayRenderer RenderManager DRMAtomic; do
    mk=$(cd $B && grep -rl --include=build.make "/$o.cpp.o:" . | head -1)
    t=$(cd $B && grep -o "^[^ ]*/$o.cpp.o:" "$mk" | head -1 | tr -d :)
    echo "=== $o ($mk $t)"
    make -C $B -f "$mk" "$t" > /tmp/$o.log 2>&1 && echo OK || { rc=1; grep -E "error|Error" /tmp/$o.log | head -n 60; }
  done
  mkdir -p $R/out && cp /tmp/*.log $R/out/ 2>/dev/null || true
  exit $rc
fi

export PATH=/usr/lib/ccache:$PATH CCACHE_DIR=$R/.ccache CCACHE_MAXSIZE=3G
ccache -z || true
export DEB_BUILD_OPTIONS="nocheck parallel=$(nproc)"
dch -l +aml "AMLCodec (libamcodec) para S805" -D trixie 2>/dev/null || true
dpkg-buildpackage -B -uc -us 2>&1 | tail -n 400
ccache -s || true
mkdir -p $R/out && cp ../*.deb $R/out/ && ls -la $R/out
