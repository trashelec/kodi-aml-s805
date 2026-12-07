#!/usr/bin/env python3
"""Gera kodi/ce-patches/*.patch: adaptacoes dos arquivos intocados do CoreELEC
(kodi/ce, Kodi 21.3, kernel 4.9) para o S805 (kernel 3.10 + amvdecw, libamcodec
2015 do LibreELEC-AML). Cada troca exige casar exatamente o texto esperado,
para o gerador falhar se o original mudar."""
import difflib, os, re, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CE = os.path.join(RAIZ, "ce")
SAIDA = os.path.join(RAIZ, "ce-patches")
VID = "xbmc/cores/VideoPlayer/DVDCodecs/Video/"
REN = "xbmc/cores/VideoPlayer/VideoRenderers/HwDecRender/"
INC = '#include "utils/AMLCompatSettings.h"\n'


def troca(s, a, b, n=1):
    c = s.count(a)
    if c != n:
        sys.exit(f"esperava {n}x, achei {c}x: {a[:70]!r}")
    return s.replace(a, b)


def configuracoes(s):
    """CSettings::SETTING_COREELEC_* / USEAMCODEC* -> aml_compat:: (valores fixos)."""
    pad = re.compile(r"CServiceBroker::GetSettingsComponent\(\)->GetSettings\(\)->Get(?:Bool|Int)\(\s*"
                     r"CSettings::(SETTING_(?:COREELEC_AMLOGIC|VIDEOPLAYER_USEAMCODEC)\w*)\)")
    s, n = pad.subn(r"aml_compat::\1", s)
    if n == 0:
        sys.exit("nenhuma configuracao trocada")
    return s


def inclui(s, depois):
    return troca(s, depois, depois + INC)


def amlcodec(s):
    # AV1: o S805 nao tem; o CoreELEC liga a libobu_util, que nao existe aqui
    s = troca(s, '#include "aom_integer.h"\n#include "obu_util.h"\n', "")
    s = troca(s, "char obu_type_name[16][32] = {", "#ifdef HAS_AML_AV1\nchar obu_type_name[16][32] = {")
    s = troca(s, "  free(dst_data);\n\n  return PLAYER_SUCCESS;\n}\n\nint vp9_update_frame_header",
              "  free(dst_data);\n\n  return PLAYER_SUCCESS;\n}\n#else\n"
              "static int av1_add_frame_dec_info(am_private_t *) { return PLAYER_SUCCESS; }\n#endif\n\n"
              "int vp9_update_frame_header")
    # codec_para_t de 2015 nao tem dec_mode/video_path/dv_enable/config: o modo fica so no gcodec
    s = troca(s, "    p_out->dec_mode           = p_in->dec_mode;\n"
                 "    p_out->video_path         = p_in->video_path;\n"
                 "    p_out->dv_enable          = p_in->dv_enable;\n", "")
    s = s.replace("am_private->vcodec.dec_mode", "am_private->gcodec.dec_mode")
    s = s.replace("para->vcodec.dec_mode", "para->gcodec.dec_mode")
    s = troca(s, """  std::string config_data = GetHDRStaticMetadata();
  if (!config_data.empty())
  {
    am_private->vcodec.config_len = static_cast<int>(config_data.size());
    am_private->vcodec.config = (char*)malloc(config_data.size() + 1);
    config_data.copy(am_private->vcodec.config, config_data.size());
    am_private->vcodec.config[am_private->vcodec.config_len] = '\\0';
  }
""", "  // S805: sem HDR (o codec_para_t de 2015 nao tem config/config_len)\n")
    s = troca(s, "  if (am_private->vcodec.config)\n    free(am_private->vcodec.config);\n", "")
    # 3.10: so o modo SINGLE (cadeia vfm decoder -> amlvideo -> amvideo)
    s = troca(s, "  am_private->gcodec.dec_mode    = STREAM_TYPE_FRAME;",
                 "  am_private->gcodec.dec_mode    = STREAM_TYPE_SINGLE;")
    s = troca(s, '  if (am_private->gcodec.dec_mode == STREAM_TYPE_SINGLE)\n'
                 '    SetVfmMap("default", "decoder ppmgr amlvideo deinterlace amvideo");\n',
              '  if (am_private->gcodec.dec_mode == STREAM_TYPE_SINGLE)\n'
              '    SetVfmMap("default", "decoder amlvideo amvideo"); // S805: sem ppmgr nem di\n'
              '  // S805: amlvideo devolve indice + PTS no DQBUF (como no Kodi 18 do LibreELEC-AML)\n'
              '  CSysfsPath("/sys/module/amvdecw/parameters/freerun_mode", 3);\n')
    # amlvideo do 3.10 devolve PTS de 32 bits em 90 kHz no tv_usec
    s = troca(s, """    m_cur_pts =  static_cast<uint64_t>(static_cast<uint32_t>(vbuf.timestamp.tv_sec)) << 32;
    m_cur_pts += static_cast<uint32_t>(vbuf.timestamp.tv_usec);
""", """    // S805 (3.10): PTS de 32 bits em 90 kHz no tv_usec
    m_cur_pts = static_cast<uint64_t>(static_cast<uint32_t>(vbuf.timestamp.tv_usec)) * DVD_TIME_BASE / PTS_FREQ;
""")
    s = configuracoes(s)
    return inclui(s, '#include "AMLCodec.h"\n')


def dvdamlogic(s):
    return inclui(configuracoes(s), '#include "DVDVideoCodecAmlogic.h"\n')


def renderer(s):
    return inclui(configuracoes(s), '#include "RendererAML.h"\n')


def amlutils(s):
    return inclui(configuracoes(s), '#include "AMLUtils.h"\n')


ARQS = [
    (VID + "AMLCodec.cpp", amlcodec),
    (VID + "DVDVideoCodecAmlogic.cpp", dvdamlogic),
    (REN + "RendererAML.cpp", renderer),
    ("xbmc/utils/AMLUtils.cpp", amlutils),
]

os.makedirs(SAIDA, exist_ok=True)
for i, (rel, fn) in enumerate(ARQS, 1):
    a = open(os.path.join(CE, rel)).read()
    b = fn(a)
    d = difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + rel, "b/" + rel)
    nome = f"{i:04d}-s805-{os.path.basename(rel).replace('.', '-')}.patch"
    with open(os.path.join(SAIDA, nome), "w") as f:
        f.writelines(d)
    print(nome)
