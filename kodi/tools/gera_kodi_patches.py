#!/usr/bin/env python3
"""Gera kodi/patches/*.patch: ganchos minimos no Kodi 21 do Debian para
compilar e registrar o AMLCodec (arquivos do CoreELEC em kodi/ce + compat).
Uso: gera_kodi_patches.py <arvore do kodi 21.2+dfsg (apt-get source)>"""
import difflib, os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, "patches")
K = sys.argv[1]


def troca(s, a, b):
    if s.count(a) != 1:
        sys.exit(f"esperava 1x: {a[:70]!r}")
    return s.replace(a, b)


GBM = 'if("gbm" IN_LIST CORE_PLATFORM_NAME_LC)\n'


def cmake_video(s):
    return troca(s, "core_add_library(dvdvideocodecs)",
                 GBM + "  list(APPEND SOURCES AMLCodec.cpp DVDVideoCodecAmlogic.cpp)\n"
                 "  list(APPEND HEADERS AMLCodec.h DVDVideoCodecAmlogic.h)\nendif()\n\n"
                 "core_add_library(dvdvideocodecs)")


def cmake_render(s):
    return troca(s, "  core_add_library(videorenderers_hwdec)",
                 "  " + GBM + "    list(APPEND SOURCES RendererAML.cpp)\n"
                 "    list(APPEND HEADERS RendererAML.h)\n  endif()\n\n"
                 "  core_add_library(videorenderers_hwdec)")


def cmake_utils(s):
    return troca(s, "core_add_library(utils)",
                 GBM + "  list(APPEND SOURCES AMLUtils.cpp ScreenshotAML.cpp)\n"
                 "  list(APPEND HEADERS AMLUtils.h ScreenshotAML.h AMLCompatSettings.h)\nendif()\n\n"
                 "core_add_library(utils)")


def winsys(s):
    s = troca(s, '#include "cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecDRMPRIME.h"\n',
              '#include "cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecDRMPRIME.h"\n'
              '#include "cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecAmlogic.h"\n'
              '#include "cores/VideoPlayer/VideoRenderers/HwDecRender/RendererAML.h"\n')
    return troca(s, "  CDVDVideoCodecDRMPRIME::Register();\n",
                 "  CDVDVideoCodecDRMPRIME::Register();\n"
                 "  // S805: amcodec (/dev/amstream -> VD1), por baixo da GUI\n"
                 "  CDVDVideoCodecAmlogic::Register();\n"
                 "  CRendererAML::Register();\n")


ARQS = [
    ("xbmc/cores/VideoPlayer/DVDCodecs/Video/CMakeLists.txt", cmake_video),
    ("xbmc/cores/VideoPlayer/VideoRenderers/HwDecRender/CMakeLists.txt", cmake_render),
    ("xbmc/utils/CMakeLists.txt", cmake_utils),
    ("xbmc/windowing/gbm/WinSystemGbmGLESContext.cpp", winsys),
]

os.makedirs(SAIDA, exist_ok=True)
for i, (rel, fn) in enumerate(ARQS, 1):
    a = open(os.path.join(K, rel)).read()
    b = fn(a)
    d = difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + rel, "b/" + rel)
    nome = f"{i:04d}-aml-{rel.split('/')[-2].lower()}-{os.path.basename(rel).replace('.', '-')}.patch"
    with open(os.path.join(SAIDA, nome), "w") as f:
        f.writelines(d)
    print(nome)
