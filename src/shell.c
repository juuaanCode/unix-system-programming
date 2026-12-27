/* Juan González Arranz
 * UVash - Estructuras de Sistemas Operativos
 */

#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#define ERROR_MSG "An error has occurred\n"
#define MAX_ARGS 256 // Command name plus up to 255 arguments.
#define SPACE " \t\n"

struct command {
	char *argv[MAX_ARGS + 1];
	char *output;
	struct command *next;
};

static void cleanup(struct command *line) {
	while (line) {
		struct command *next = line->next;
		free(line);
		line = next;
	}
}

static char *word(char **text) {
	char *token;
	while ((token = strsep(text, SPACE))) {
		if (*token)
			return token;
	}
	return NULL;
}

// Tokens borrow the input buffer. The caller owns even a partially parsed list.
static bool parse(char *buffer, struct command **tail) {
	char *part;
	while ((part = strsep(&buffer, "&"))) {
		struct command *cmd = calloc(1, sizeof(*cmd));
		if (!cmd)
			return false;
		*tail = cmd;
		tail = &cmd->next;

		char *args = strsep(&part, ">");
		size_t count = 0;
		char *arg;
		while ((arg = word(&args))) {
			if (count == MAX_ARGS)
				return false;
			cmd->argv[count++] = arg;
		}
		if (!count || (!strcmp(cmd->argv[0], "exit") && count != 1) ||
		    (!strcmp(cmd->argv[0], "cd") && count != 2))
			return false;

		if (part) {
			if (strchr(part, '>'))
				return false;
			cmd->output = word(&part);
			if (!cmd->output || word(&part))
				return false;
		}
	}
	return true;
}

static int open_output(const char *path) {
	return open(path, O_WRONLY | O_CREAT | O_TRUNC, 0666);
}

static _Noreturn void child_error(void) {
	write(STDERR_FILENO, ERROR_MSG, sizeof(ERROR_MSG) - 1);
	_exit(1);
}

static _Noreturn void run_child(struct command *cmd, FILE *input) {
	if (input != stdin)
		close(fileno(input));
	if (cmd->output) {
		int fd = open_output(cmd->output);
		if (fd < 0 || dup2(fd, STDOUT_FILENO) < 0 ||
		    dup2(fd, STDERR_FILENO) < 0)
			child_error();
		if (fd != STDOUT_FILENO && fd != STDERR_FILENO)
			close(fd);
	}
	execvp(cmd->argv[0], cmd->argv);
	child_error();
}

static bool execute(struct command *cmd, FILE *input) {
	size_t children = 0;
	bool exiting = false;
	for (; cmd; cmd = cmd->next) {
		bool is_exit = !strcmp(cmd->argv[0], "exit");
		if (is_exit || !strcmp(cmd->argv[0], "cd")) {
			// Built-ins produce no output but still honor file creation.
			if (cmd->output) {
				int fd = open_output(cmd->output);
				if (fd < 0 || close(fd) < 0) {
					fputs(ERROR_MSG, stderr);
					continue;
				}
			}
			if (is_exit) {
				exiting = true;
				break;
			}
			if (chdir(cmd->argv[1]) < 0)
				fputs(ERROR_MSG, stderr);
			continue;
		}

		pid_t pid = fork();
		if (pid == 0)
			run_child(cmd, input);
		if (pid < 0)
			fputs(ERROR_MSG, stderr);
		else
			++children;
	}

	while (children) {
		if (wait(NULL) < 0) {
			if (errno == EINTR)
				continue;
			fputs(ERROR_MSG, stderr);
			break;
		}
		--children;
	}
	return exiting;
}

int main(int argc, char **argv) {
	FILE *input = stdin;
	if (argc > 2 || (argc == 2 && !(input = fopen(argv[1], "r")))) {
		fputs(ERROR_MSG, stderr);
		return 1;
	}

	char *buffer = NULL;
	size_t capacity = 0;
	int status = 0;
	bool exiting = false;
	while (!exiting) {
		if (input == stdin) {
			printf("UVash> ");
			fflush(stdout);
		}
		ssize_t length = getline(&buffer, &capacity, input);
		if (length < 0) {
			if (!feof(input)) {
				fputs(ERROR_MSG, stderr);
				status = 1;
			}
			break;
		}
		if (strspn(buffer, SPACE) == (size_t)length)
			continue;
		struct command *line = NULL;
		if (memchr(buffer, '\0', length) || !parse(buffer, &line))
			fputs(ERROR_MSG, stderr);
		else
			exiting = execute(line, input);
		cleanup(line);
	}
	free(buffer);
	if (input != stdin)
		fclose(input);
	return status;
}
