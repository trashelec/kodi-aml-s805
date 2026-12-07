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
INC = '#include "utils/AMLCompat.h"\n'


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
    # 3.10 (SINGLE): o nivel do buffer de stream nao serve de gatilho (buffer grande,
    # 5% nunca chega em 720p); como no Kodi 18: DQBUF sempre
    s = troca(s, "    m_buffer_level_ready = (streambuffer ? (new_buffer_level > 90.0f) : (new_buffer_level > 5.0f));\n"
                 "    m_minimum_buffer_level = (streambuffer ? 10.0f : 5.0f);\n",
                 "    m_buffer_level_ready = (streambuffer ? (new_buffer_level > 90.0f) : true);\n"
                 "    m_minimum_buffer_level = (streambuffer ? 10.0f : -1.0f);\n")
    s = troca(s, "  m_hints.pClock = hints.pClock;\n", "")
    s = troca(s, "CServiceBroker::GetSettingsComponent()->GetAdvancedSettings()->m_videoDecoderTimeout",
              "aml_compat::VIDEO_DECODER_TIMEOUT")
    s = sysfs(configuracoes(s))
    return inclui(s, '#include "AMLCodec.h"\n')


def sysfs(s):
    """CSysfsPath do fork escreve; o do Kodi 21 so le -> CSysfsPathW (compat)."""
    return re.sub(r"\bCSysfsPath\b", "CSysfsPathW", s)


def dvdamlogic(s):
    s = troca(s, "  m_hints.pClock = hints.pClock;\n", "")
    # DV: sem nivel 5 zerado nem pacotes de dupla camada (BL+EL)
    s, n = re.subn(r"m_bitstream->SetDoviZeroLevel5\([^;]*\);", "/* S805: sem DV */", s)
    assert n == 1
    s, n = re.subn(r"      if \(packet\.isDualStream && aml_dolby_vision_enabled\(\)\)\n.*?"
                   r"      else\n      \{\n(        if \(!m_bitstream->Convert\(pData, iSize\)\)\n          return true;\n)      \}\n",
                   r"      // S805: sem DV de dupla camada\n\1", s, flags=re.S)
    assert n == 1, "bloco dupla camada"
    s = troca(s, "      dovi_el_type = m_bitstream->GetDoviElType();\n", "")
    s = troca(s, "CBitstreamConverter::h264_sequence_header(", "aml_compat::h264_sequence_header(")
    return inclui(configuracoes(s), '#include "DVDVideoCodecAmlogic.h"\n')


def renderer_h(s):
    # o fork do CoreELEC subiu NUM_BUFFERS para 8 (BaseRenderer.h); no Kodi 21 sao 6
    # e o OverlayRenderer tem array fixo: indice 6/7 estoura (SIGSEGV no WaitForBuffer)
    return troca(s, "static const int m_numRenderBuffers = 8;",
                 "static const int m_numRenderBuffers = NUM_BUFFERS; // S805: Kodi 21 = 6 (CoreELEC = 8)")


def amlcodec_h(s):
    return troca(s, "#include <deque>\n", '#include "utils/AMLCompat.h"\n\n#include <deque>\n')


def renderer(s):
    return inclui(configuracoes(s), '#include "RendererAML.h"\n')


def amlutils(s):
    return inclui(sysfs(configuracoes(s)), '#include "AMLUtils.h"\n')


ARQS = [
    (VID + "AMLCodec.cpp", amlcodec),
    (VID + "DVDVideoCodecAmlogic.cpp", dvdamlogic),
    (REN + "RendererAML.cpp", renderer),
    ("xbmc/utils/AMLUtils.cpp", amlutils),
    (VID + "AMLCodec.h", amlcodec_h),
    (REN + "RendererAML.h", renderer_h),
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
