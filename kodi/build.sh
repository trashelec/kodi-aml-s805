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

# arquivos novos (copias intocadas do Kodi 18.9 + adaptacoes) e patches
if [ -d $R/kodi/aml ]; then cp -a $R/kodi/aml/. ./; fi
for p in $R/kodi/patches/*.patch; do
  [ -f "$p" ] || continue
  echo "== $p"; patch -p1 --no-backup-if-mismatch < "$p"
done

export PATH=/usr/lib/ccache:$PATH CCACHE_DIR=$R/.ccache CCACHE_MAXSIZE=3G
ccache -z || true
export DEB_BUILD_OPTIONS="nocheck parallel=$(nproc)"
dch -l +aml "AMLCodec (libamcodec) para S805" -D trixie 2>/dev/null || true
dpkg-buildpackage -B -uc -us 2>&1 | tail -n 400
ccache -s || true
mkdir -p $R/out && cp ../*.deb $R/out/ && ls -la $R/out
