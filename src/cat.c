#include "io.h"

int main(int argc, char **argv) {
	unsigned char buffer[BUFSIZ];
	for (int i = 1; i < argc; ++i) {
		FILE *input = fopen(argv[i], "rb");
		if (!input)
			return fail("UVacat", "cannot open file");

		size_t n;
		while ((n = fread(buffer, 1, sizeof buffer, input)) > 0) {
			if (fwrite(buffer, 1, n, stdout) != n) {
				fclose(input);
				return fail("UVacat", "write error");
			}
		}
		int error = ferror(input);
		if (fclose(input) || error)
			return fail("UVacat", "read error");
	}
	return finish_output("UVacat");
}
