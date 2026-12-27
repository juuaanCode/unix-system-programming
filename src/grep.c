#include "io.h"
#include <stdlib.h>
#include <string.h>

static int search(FILE *input, const char *term) {
	char *line = NULL;
	size_t capacity = 0;
	size_t length = strlen(term);
	ssize_t n;
	while ((n = getline(&line, &capacity, input)) >= 0) {
		if (memmem(line, n, term, length) &&
		    fwrite(line, 1, n, stdout) != (size_t)n) {
			free(line);
			return fail("UVagrep", "write error");
		}
	}
	free(line);
	if (ferror(input) || !feof(input))
		return fail("UVagrep", "read error");
	return 0;
}

int main(int argc, char **argv) {
	if (argc < 2)
		return fail("UVagrep", "searchterm [file ...]");

	for (int i = argc == 2 ? 1 : 2; i < argc; ++i) {
		FILE *input = argc == 2 ? stdin : fopen(argv[i], "rb");
		if (!input)
			return fail("UVagrep", "cannot open file");
		int status = search(input, argv[1]);
		if (fclose(input) && !status)
			return fail("UVagrep", "read error");
		if (status)
			return status;
	}
	return finish_output("UVagrep");
}
