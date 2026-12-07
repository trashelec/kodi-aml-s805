/*
 * codec_compat.c: codec_checkin_pts_us64 e codec_get_vdec_info (libamcodec
 * 2017) sobre a libamcodec 2015 e o amports 3.10 do S805.
 */
#include <string.h>
#include <sys/ioctl.h>
#include <codec.h>
#include "codec_h_ctrl.h"

/* do amstream.h do kernel 3.10 do S805 (o header da lib de 2015 nao tem) */
#ifndef AMSTREAM_IOC_TSTAMP_uS64
#define AMSTREAM_IOC_TSTAMP_uS64 _IOW(AMSTREAM_IOC_MAGIC, 0x95, unsigned long)
#endif

/* o amstream do 3.10 ja tem o ioctl de PTS em us de 64 bits (le um u64) */
int codec_checkin_pts_us64(codec_para_t *pcodec, unsigned long long pts)
{
	int r = codec_h_control(pcodec->handle, AMSTREAM_IOC_TSTAMP_uS64,
				(unsigned long)&pts);
	return r < 0 ? r : 0;
}

int codec_get_vdec_info(codec_para_t *pcodec, struct vdec_info *vdec)
{
	struct vdec_status st;
	int r;

	memset(vdec, 0, sizeof(*vdec));
	memset(&st, 0, sizeof(st));
	r = codec_get_vdec_state(pcodec, &st);
	if (r != 0)
		return r;
	strncpy(vdec->vdec_name, "amvdec", sizeof(vdec->vdec_name) - 1);
	vdec->frame_width = st.width;
	vdec->frame_height = st.height;
	vdec->frame_rate = st.fps;
	vdec->frame_dur = st.fps ? 96000 / st.fps : 0;
	vdec->error_count = st.error_count;
	vdec->status = st.status;
	return 0;
}
