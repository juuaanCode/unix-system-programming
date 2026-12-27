#ifndef UVA_IO_H
#define UVA_IO_H

#include <stdio.h>

static int fail(const char *tool, const char *message) {
	fprintf(stderr, "%s: %s\n", tool, message);
	return 1;
}

static int finish_output(const char *tool) {
	if (fflush(stdout) == EOF || ferror(stdout))
		return fail(tool, "write error");
	return 0;
}

#endif
