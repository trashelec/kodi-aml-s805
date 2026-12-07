/* amctest: toca H.264 Annex-B (stdin) ou MPEG-2/MPEG-4 ES pela libamcodec,
 * como o AMLCodec do Kodi 18: codec_init (ES video) + codec_write.
 * Sem PTS: tsync desligado, o VD1 mostra na cadencia do decodificador.
 * Uso: ... | amctest h264|mpeg2|mpeg4 LARGURA ALTURA FPS */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <codec.h>

int main(int argc, char **argv)
{
	if (argc < 5) { fprintf(stderr, "uso: amctest h264|mpeg2|mpeg4 w h fps\n"); return 2; }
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
	p.am_sysinfo.rate = (unsigned)(96000.0 / atof(argv[4]) + 0.5);
	p.am_sysinfo.param = (void *)(argc > 5 ? strtoul(argv[5], 0, 0) : 0x02UL);

	int r = codec_init(&p);
	printf("codec_init=%d handle=%d\n", r, p.handle);
	if (r) return 1;
	printf("init_cntl=%d\n", codec_init_cntl(&p));
	printf("syncenable=%d\n", codec_set_syncenable(&p, 0));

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
	codec_close(&p);
	printf("fechado\n");
	return 0;
}
