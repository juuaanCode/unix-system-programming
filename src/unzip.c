#include "io.h"
#include <string.h>

static int decode(FILE *input) {
	unsigned char buffer[BUFSIZ];
	for (;;) {
		int count;
		size_t n = fread(&count, 1, sizeof count, input);
		if (ferror(input))
			return fail("UVaunzip", "read error");
		if (!n)
			return 0;
		if (n != sizeof count || count <= 0)
			return fail("UVaunzip", "invalid RLE record");
		int byte = getc(input);
		if (byte == EOF)
			return fail("UVaunzip",
			            ferror(input) ? "read error" : "invalid RLE record");

		size_t chunk = count < BUFSIZ ? count : BUFSIZ;
		memset(buffer, byte, chunk);
		while (count > 0) {
			if (count < BUFSIZ)
				chunk = count;
			if (fwrite(buffer, 1, chunk, stdout) != chunk)
				return fail("UVaunzip", "write error");
			count -= (int)chunk;
		}
	}
}

int main(int argc, char **argv) {
	if (argc < 2)
		return fail("UVaunzip", "file1 [file2 ...]");
	for (int i = 1; i < argc; ++i) {
		FILE *input = fopen(argv[i], "rb");
		if (!input)
			return fail("UVaunzip", "cannot open file");
		int status = decode(input);
		if (fclose(input) && !status)
			return fail("UVaunzip", "read error");
		if (status)
			return status;
	}
	return finish_output("UVaunzip");
}
