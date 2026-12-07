/*
 * AMLCompatSettings.h: valores fixos no lugar das configuracoes do CoreELEC
 * (SETTING_COREELEC_AMLOGIC_*, SETTING_VIDEOPLAYER_USEAMCODEC*), que nao
 * existem no Kodi 21 do Debian. S805: amcodec sempre ligado para os formatos
 * de hardware (largura <= 0 nunca casa com "desligar"), sem Dolby Vision.
 */
#pragma once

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
} // namespace aml_compat
