/*
 * AMLCompat.h: o que os arquivos do CoreELEC (kodi/ce) esperam do fork
 * CoreELEC/xbmc e nao existe no Kodi 21 do Debian. Incluido por patch
 * (kodi/ce-patches). S805: sem Dolby Vision, MVC, HDR nem 3D de quadro.
 */
#pragma once

#include "platform/linux/SysfsPath.h"
#include "utils/log.h"

#include <cstdint>
#include <fstream>
#include <iterator>
#include <optional>
#include <type_traits>
#include <string>

#include <sys/ioctl.h>

/* configuracoes do CoreELEC: valores fixos (amcodec sempre para os formatos
 * de hardware: largura <= 0 nunca casa com "desligar"; DV desligado) */
namespace aml_compat
{
constexpr bool SETTING_VIDEOPLAYER_USEAMCODEC = true;
constexpr int SETTING_VIDEOPLAYER_USEAMCODECMPEG2 = 0;
constexpr int SETTING_VIDEOPLAYER_USEAMCODECMPEG4 = 0;
constexpr int SETTING_VIDEOPLAYER_USEAMCODECH264 = 0;
constexpr int SETTING_VIDEOPLAYER_USEAMCODECVC1 = 0;
constexpr bool SETTING_COREELEC_AMLOGIC_DV_DISABLE = true;
constexpr int SETTING_COREELEC_AMLOGIC_DV_LED = 0;
constexpr bool SETTING_COREELEC_AMLOGIC_DOVIZEROLEVEL5 = false;
constexpr bool SETTING_COREELEC_AMLOGIC_DISABLEGUISCALING = false;
constexpr int VIDEO_DECODER_TIMEOUT = 5; /* s (m_videoDecoderTimeout do CE) */
} // namespace aml_compat

/* CSysfsPath do CoreELEC tambem escreve (construtor com valor e Set) */
class CSysfsPathW : public CSysfsPath
{
public:
  CSysfsPathW(const std::string& path) : CSysfsPath(path), m_wpath(path) {}
  template<typename T>
  CSysfsPathW(const std::string& path, const T& value) : CSysfsPath(path), m_wpath(path)
  {
    Set(value);
  }
  /* o Get<std::string> do Kodi 21 le so a 1a palavra; o do CoreELEC le o
   * arquivo todo (GetVfmMap depende disso) */
  template<typename T>
  std::optional<T> Get()
  {
    if constexpr (std::is_same_v<T, std::string>)
    {
      std::ifstream file(m_wpath);
      if (!file.is_open())
        return std::nullopt;
      std::string s((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
      while (!s.empty() && (s.back() == '\n' || s.back() == ' '))
        s.pop_back();
      return s;
    }
    else
      return CSysfsPath::Get<T>();
  }
  template<typename T>
  bool Set(const T& value)
  {
    std::ofstream file(m_wpath);
    if (!file.is_open())
    {
      CLog::Log(LOGDEBUG, "CSysfsPathW: cannot open '{}'", m_wpath);
      return false;
    }
    file << value;
    file.flush();
    if (file.bad())
    {
      CLog::Log(LOGDEBUG, "CSysfsPathW: error writing to '{}'", m_wpath);
      return false;
    }
    return true;
  }

private:
  std::string m_wpath;
};

/* Dolby Vision (camada de melhoria): nunca usado no S805 */
enum ELType
{
  TYPE_NONE = 0,
  TYPE_FEL,
  TYPE_MEL
};

/* opcoes de codec e tags do fork */
#ifndef CODEC_INTERLACED
#define CODEC_INTERLACED 0
#endif
#ifndef CODEC_UNKNOWN_I_P
#define CODEC_UNKNOWN_I_P 0
#endif
#define CODEC_TAG_AMVC (0x43564d41)
#define CODEC_TAG_MVC1 (0x3143564d)
#ifndef D3DPRESENTFLAG_MODE3DFP
#define D3DPRESENTFLAG_MODE3DFP 0
#endif
/* amstream.h do 3.10 (S805) */
#ifndef AMSTREAM_IOC_SET_3D_TYPE
#define AMSTREAM_IOC_SET_3D_TYPE _IOW('S', 0x3c, unsigned int)
#endif

/* troca de aspecto no meio do H.264 (parser do fork): desligada */
struct h264_sequence
{
  int width;
  int height;
  double ratio;
};
namespace aml_compat
{
inline bool h264_sequence_header(const uint8_t*, uint32_t, h264_sequence*)
{
  return false;
}
} // namespace aml_compat
