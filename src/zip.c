#include "io.h"
#include <limits.h>

static int write_run(int count, int byte) {
	return fwrite(&count, sizeof count, 1, stdout) != 1 || putchar(byte) == EOF;
}

int main(int argc, char **argv) {
	if (argc < 2)
		return fail("UVazip", "file1 [file2 ...]");

	int last = EOF;
	int count = 0;
	for (int i = 1; i < argc; ++i) {
		FILE *input = fopen(argv[i], "rb");
		if (!input)
			return fail("UVazip", "cannot open file");
		int byte;
		while ((byte = getc(input)) != EOF) {
			if (count && (byte != last || count == INT_MAX)) {
				if (write_run(count, last)) {
					fclose(input);
					return fail("UVazip", "write error");
				}
				count = 0;
			}
			last = byte;
			++count;
		}
		int error = ferror(input);
		if (fclose(input) || error)
			return fail("UVazip", "read error");
	}
	if (count && write_run(count, last))
		return fail("UVazip", "write error");
	return finish_output("UVazip");
}
