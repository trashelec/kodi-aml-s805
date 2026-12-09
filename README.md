# kodi-aml-s805

Kodi do Debian (trixie, 21.2) com o decodificador Amlogic (`AMLCodec`,
libamcodec -> /dev/amstream -> amlvideo -> VD1) para o S805 com kernel
mainline: GUI pelo meson-drm (GBM, OSD ARGB por cima), vídeo pelo amports
3.10 encapsulado (amvdecw).

## Wrap first: o que é original e o que é nosso

| Onde | O quê |
|---|---|
| `kodi/ce/` | arquivos **intocados** do CoreELEC/xbmc `aml-4.9-21.3` (sha em `ORIGEM.txt`) |
| `kodi/ce-patches/` | adaptações desses arquivos ao S805 (gerados por `kodi/tools/gera_ce_patches.py`) |
| `kodi/compat/` | arquivos novos: `AMLCompat.h` (o que o fork do CE mudou no Kodi base) |
| `kodi/patches/` | ganchos mínimos no Kodi do Debian: CMake + registro no GBM (`gera_kodi_patches.py`) |
| `libamcodec/compat/` | `codec_checkin_pts_us64`/`codec_get_vdec_info` sobre a libamcodec 2015 intocada |
| `s805/` | unit de permissões do sysfs (o Kodi roda como usuário) e scripts de teste |

Adaptações principais (detalhe nos geradores):
- modo SINGLE (3.10): cadeia vfm `decoder amlvideo amvideo`, `freerun_mode=3` no amvdecw;
- PTS do DQBUF em 90 kHz (3.10) convertido para µs;
- sem gatilho de nível do buffer de stream (como o Kodi 18);
- `NUM_BUFFERS` do Kodi 21 (6) no renderizador (o CE usa 8; estourava o OverlayRenderer);
- `CSysfsPathW`: o sysfs do CE escreve e lê o arquivo inteiro;
- sem Dolby Vision, AV1, VP9, HDR, MVC (o S805 não tem).

## Referências

- LibreELEC-AML 9.2.8 (dtechsrv), S805: `libamcodec` @ 5e23a81, Kodi 18.9 Leia
- CoreELEC/xbmc `aml-4.9-21.3`: AMLCodec já portado para as APIs do Kodi 21

## Build

GitHub Actions (nada é compilado localmente):
- `libamcodec.yml`: cross armhf, artefato `libamcodec-armhf`;
- `kodi-check.yml` (push em `kodi/**`): configura e compila só os objetos AML;
- `kodi.yml` (manual): `.deb` completo no runner arm (armhf nativo, ~35 min com ccache).

## Instalação na caixa

- `libamcodec.so` em `/usr/local/lib/aml` (755) + links em
  `/usr/lib/arm-linux-gnueabihf/` e `/usr/lib/arm-linux-gnueabihf/kodi/system/`;
- `kodi.bin` do `kodi-bin_*+aml1` (o original fica em `kodi.bin.debian`);
- `s805/aml-kodi-sysfs.{sh,service}` em `/usr/local/sbin` e `/etc/systemd/system`.

Pacote `tvbox-s805-kodi` (`pacote.yml`): tudo isso mais o `kodi.service` (Kodi
sobe no HDMI no boot como usuário de sistema `kodi`, como no LibreELEC), regra
do polkit para desligar/reiniciar pelo menu e as fontes do skin como dependência.
`0006`: os `glBlendFunc` que sobraram no GLES misturam o alpha como cor; com o
plano só ARGB do S805 (0005) isso dava contorno preto na GUI, legenda e vídeo.

## Estado (07/12/2026)

H.264 (1080p 23,976): toca, ~24 fps no amvideo, kodi.bin ~33% de um núcleo,
A/V sem erro de sincronia, seek/pausa/retomada/stop ok, mapa vfm restaurado.
MPEG-2 (720p, TS) e MPEG-4 Part 2 (Xvid/AVI): tocando ~24 fps (amvdecw com
vmpeg12/vmpeg4/vvc1, amports-s805 501a0fe). VC-1: decoder carregado, sem amostra testada.
Obs.: reabrir o mesmo URL HTTP na mesma sessão falha também no Kodi original
do Debian (não é do AMLCodec).
