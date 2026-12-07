/* amctest: toca H.264 Annex-B (stdin) ou MPEG-2/MPEG-4 ES pela libamcodec,
 * como o AMLCodec do Kodi 18: codec_init (ES video) + codec_write.
 * Com AMCTEST_AMLVIDEO=1: cadeia vfm "decoder amlvideo amvideo",
 * freerun_mode=3 e uma thread em /dev/video10 que faz DQBUF e devolve
 * (QBUF) cada quadro, como o CAMLCodec::DequeueBuffer/ReleaseFrame.
 * Uso: ... | amctest h264|mpeg2|mpeg4 LARGURA ALTURA FPS [param] [espera_s] */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/ioctl.h>
#include <linux/videodev2.h>
#include <codec.h>

static int fd10 = -1, fim;
static long nq;
static useconds_t intervalo_us = 41667;

static void sysw(const char *f, const char *v)
{
	int fd = open(f, O_WRONLY);
	if (fd < 0 || write(fd, v, strlen(v)) < 0)
		fprintf(stderr, "falhou %s <- %s: %s\n", f, v, strerror(errno));
	if (fd >= 0) close(fd);
}

static void *laco(void *a)
{
	(void)a;
	while (!fim) {
		struct v4l2_buffer b;
		memset(&b, 0, sizeof b);
		b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
		if (ioctl(fd10, VIDIOC_DQBUF, &b) < 0) {
			if (errno != EAGAIN) { perror("DQBUF"); usleep(100000); }
			usleep(10000);
			continue;
		}
		if (nq < 5 || nq % 100 == 0)
			printf("dq #%ld idx %u ts %ld.%06ld\n", nq, b.index,
			       (long)b.timestamp.tv_sec, (long)b.timestamp.tv_usec);
		/* como o render do Kodi: um quadro por intervalo de exibicao */
		usleep(intervalo_us);
		if (ioctl(fd10, VIDIOC_QBUF, &b) < 0)
			perror("QBUF");
		nq++;
	}
	return NULL;
}

int main(int argc, char **argv)
{
	if (argc < 5) { fprintf(stderr, "uso: amctest h264|mpeg2|mpeg4 w h fps\n"); return 2; }
	int aml = getenv("AMCTEST_AMLVIDEO") != NULL;
	pthread_t th;
	codec_para_t p;
	memset(&p, 0, sizeof p);
	p.stream_type = STREAM_TYPE_ES_VIDEO;
	p.has_video = 1;
	p.noblock = 0;
	p.video_pid = 0;
	if (!strcmp(argv[1], "h264")) {
		p.video_type = VFORMAT_H264;
		p.am_sysinfo.format = VIDEO_DEC_FORMAT_H264;
	} else if (!strcmp(argv[1], "mpeg2")) {
		p.video_type = VFORMAT_MPEG12;
		p.am_sysinfo.format = VIDEO_DEC_FORMAT_UNKNOW;
	} else {
		p.video_type = VFORMAT_MPEG4;
		p.am_sysinfo.format = VIDEO_DEC_FORMAT_MPEG4_5;
	}
	p.am_sysinfo.width = atoi(argv[2]);
	p.am_sysinfo.height = atoi(argv[3]);
	intervalo_us = (useconds_t)(1e6 / atof(argv[4]));
	p.am_sysinfo.rate = (unsigned)(96000.0 / atof(argv[4]) + 0.5);
	p.am_sysinfo.param = (void *)(argc > 5 ? strtoul(argv[5], 0, 0) : 0x02UL);

	if (aml) {
		fd10 = open("/dev/video10", O_RDONLY | O_NONBLOCK);
		if (fd10 < 0) { perror("/dev/video10"); return 1; }
		sysw("/sys/class/vfm/map", "rm default");
		sysw("/sys/class/vfm/map", "add default decoder amlvideo amvideo");
		sysw("/sys/module/amvdecw/parameters/freerun_mode", "3");
		sysw("/sys/class/video/freerun_mode", "1");
	}

	int r = codec_init(&p);
	printf("codec_init=%d handle=%d\n", r, p.handle);
	if (r) return 1;
	printf("init_cntl=%d\n", codec_init_cntl(&p));
	printf("syncenable=%d\n", codec_set_syncenable(&p, 0));
	if (aml)
		pthread_create(&th, NULL, laco, NULL);

	static char buf[65536];
	long total = 0;
	ssize_t n;
	while ((n = read(0, buf, sizeof buf)) > 0) {
		char *q = buf;
		while (n > 0) {
			int w = codec_write(&p, q, n);
			if (w < 0) {
				if (errno == EAGAIN) { usleep(10000); continue; }
				perror("codec_write"); goto fim;
			}
			q += w; n -= w; total += w;
		}
	}
	printf("escritos %ld bytes; esperando drenar\n", total);
	fflush(stdout);
	sleep(argc > 6 ? atoi(argv[6]) : 25);
fim:
	fim = 1;
	if (aml) {
		pthread_join(th, NULL);
		printf("quadros pelo amlvideo: %ld\n", nq);
	}
	codec_close(&p);
	if (aml) {
		sysw("/sys/module/amvdecw/parameters/freerun_mode", "0");
		sysw("/sys/class/video/freerun_mode", "0");
		sysw("/sys/class/vfm/map", "rm default");
		sysw("/sys/class/vfm/map", "add default decoder amvideo");
		close(fd10);
	}
	printf("fechado\n");
	return 0;
}
