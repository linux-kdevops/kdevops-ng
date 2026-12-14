/* SPDX-License-Identifier: copyleft-next-0.3.1 */
/*
 * kmon-pagetypeinfo -- copy /proc/pagetypeinfo to stdout and nothing else.
 *
 * /proc/pagetypeinfo is mode 0400 root:root. Installing a root-owned copy
 * of this binary with cap_dac_read_search=ep lets members of one group
 * read it without sudo or broader file-read privileges.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>

int main(void)
{
	int fd = open("/proc/pagetypeinfo", O_RDONLY | O_CLOEXEC);
	char buf[8192];
	ssize_t n;

	if (fd < 0) {
		perror("/proc/pagetypeinfo");
		return 1;
	}
	while ((n = read(fd, buf, sizeof(buf))) > 0) {
		ssize_t off = 0;

		while (off < n) {
			ssize_t w = write(STDOUT_FILENO, buf + off,
					  (size_t)(n - off));

			if (w < 0) {
				if (errno == EINTR)
					continue;
				perror("write");
				close(fd);
				return 1;
			}
			off += w;
		}
	}
	if (n < 0) {
		perror("read");
		close(fd);
		return 1;
	}
	close(fd);
	return 0;
}
