/*
 * codec_compat.h: o que o AMLCodec do Kodi 21 (CoreELEC, libamcodec 2017,
 * kernel 4.9) espera da libamcodec e nao existe na de 2015 do LibreELEC-AML
 * (kernel 3.10, S805). Incluido no fim do codec.h instalado; a libamcodec
 * original fica intocada.
 */
#ifndef CODEC_COMPAT_H
#define CODEC_COMPAT_H

#ifdef __cplusplus
extern "C" {
#endif

/* modos de decodificacao do 4.9; o 3.10 so tem o SINGLE (cadeia vfm) */
typedef enum {
	STREAM_TYPE_SINGLE,
	STREAM_TYPE_STREAM,
	STREAM_TYPE_FRAME,
} dec_mode_t;

enum FRAME_BASE_VIDEO_PATH {
	FRAME_BASE_PATH_IONVIDEO = 0,
	FRAME_BASE_PATH_AMLVIDEO_AMVIDEO,
	FRAME_BASE_PATH_AMLVIDEO1_AMVIDEO2,
	FRAME_BASE_PATH_DI_AMVIDEO,
	FRAME_BASE_PATH_AMVIDEO,
	FRAME_BASE_PATH_AMVIDEO2,
	FRAME_BASE_PATH_V4L_VIDEO,
	FRAME_BASE_PATH_TUNNEL_MODE,
	FRAME_BASE_PATH_MAX
};

/* VP9 e AV1 nao existem no S805 */
#ifndef VFORMAT_AV1
#define VFORMAT_AV1 VFORMAT_UNSUPPORT
#endif

/* subconjunto da vdec_info do 4.9; preenchida a partir do VDECSTAT do 3.10 */
struct vdec_info {
	char vdec_name[16];
	unsigned int ver;
	unsigned int frame_width;
	unsigned int frame_height;
	unsigned int frame_rate;
	unsigned int bit_rate;
	unsigned int frame_dur;		/* 96000 / fps (unidade do amports) */
	unsigned int frame_data;
	unsigned int error_count;
	unsigned int status;
	unsigned int frame_count;
	unsigned int error_frame_count;
	unsigned int drop_frame_count;
	unsigned long long total_data;
	unsigned int samp_cnt;
	unsigned int offset;
	unsigned int ratio_control;	/* 0: o Kodi fica com o aspecto do container */
	char reserved[32];
};

int codec_checkin_pts_us64(codec_para_t *pcodec, unsigned long long pts);
int codec_get_vdec_info(codec_para_t *pcodec, struct vdec_info *vdec);

#ifdef __cplusplus
}
#endif

#endif
