# kodi-aml-s805

Kodi do Debian (trixie, 21.x) com o decodificador Amlogic (`AMLCodec`,
libamcodec -> /dev/amstream -> VD1) para o S805 com kernel mainline:
tela pelo meson-drm (GBM), vídeo pelo amports 3.10 encapsulado (amvdecw).

Referência: LibreELEC-AML 9.2.8 (dtechsrv), mesmo kernel/amports do S805:
- `libamcodec` = dtechsrv/libamcodec @ 5e23a81 (arm)
- Kodi 18.9 Leia com `-DCORE_PLATFORM_NAME=aml` + `projects/S805/patches/kodi`

Builds no GitHub Actions (nada é compilado localmente).
