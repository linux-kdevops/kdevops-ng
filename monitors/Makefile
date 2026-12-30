# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Installs kmon, kmon-pagetypeinfo, monitor units and capability-bearing
# copies of ebpf-syscall, nvme, dmidecode, perf and lspci under ~/.local
# (UAPI.9) unless prefix says otherwise:
#
#   make --directory=monitors install
#   make --directory=monitors install-ebpf
#   make --directory=monitors install-nvme
#   make --directory=monitors install-dmidecode
#   make --directory=monitors install-perf
#   make --directory=monitors install-lspci
#   sudo make --directory=monitors install-caps

SUDO_HOME := $(if $(filter-out root,$(SUDO_USER)),$(shell getent passwd -- "$(SUDO_USER)" 2>/dev/null | cut --delimiter=: --fields=6))
USER_HOME := $(or $(SUDO_HOME),$(HOME))

prefix ?= $(USER_HOME)/.local
bindir ?= $(prefix)/bin
libdir ?= $(prefix)/lib
userunitdir ?= $(prefix)/share/systemd/user
ebpfdir ?= $(libdir)/ebpf-syscall/bin
nvmedir ?= $(libdir)/nvme-cli/bin
dmidecodedir ?= $(libdir)/dmidecode/bin
perfdir ?= $(libdir)/perf/bin
lspcidir ?= $(libdir)/pciutils/bin
EBPF_OUT ?= $(USER_HOME)/.local/state/knix/build/ebpf-syscall
NVME_SRC ?= $(shell printf '%s\n' "$$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/run/current-system/sw/bin" | tr ':' '\n' | grep -Fxv "$(bindir)" | grep -Fxv "$(nvmedir)" | while IFS= read -r d; do [ -x "$$d/nvme" ] && printf '%s\n' "$$d/nvme" && break; done)
DMIDECODE_SRC ?= $(shell printf '%s\n' "$$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/run/current-system/sw/bin" | tr ':' '\n' | grep -Fxv "$(bindir)" | grep -Fxv "$(dmidecodedir)" | while IFS= read -r d; do [ -x "$$d/dmidecode" ] && printf '%s\n' "$$d/dmidecode" && break; done)
PERF_SRC ?= $(shell printf '%s\n' "$$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/run/current-system/sw/bin" | tr ':' '\n' | grep -Fxv "$(bindir)" | grep -Fxv "$(perfdir)" | while IFS= read -r d; do [ -x "$$d/perf" ] && printf '%s\n' "$$d/perf" && break; done)
LSPCI_SRC ?= $(shell printf '%s\n' "$$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/run/current-system/sw/bin" | tr ':' '\n' | grep -Fxv "$(bindir)" | grep -Fxv "$(lspcidir)" | while IFS= read -r d; do [ -x "$$d/lspci" ] && printf '%s\n' "$$d/lspci" && break; done)

CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra
INSTALL ?= install
SETCAP ?= $(or $(shell PATH="$$PATH:/usr/sbin:/sbin" command -v setcap 2>/dev/null),setcap)

EBPF_BINS := syscall_monitor mmap_readamp iouring_monitor nvme_tp_monitor nvme_uring_cmd_monitor
EBPF_USER_BINS := syscall_replayer kvio
UNITS := $(wildcard ../units/monitors/*@.service)

.DELETE_ON_ERROR:

all: kmon-pagetypeinfo

kmon-pagetypeinfo: kmon-pagetypeinfo.c
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

install: all
	$(INSTALL) --directory --verbose "$(DESTDIR)$(bindir)" "$(DESTDIR)$(userunitdir)"
	$(INSTALL) --verbose --mode=0755 --target-directory="$(DESTDIR)$(bindir)" \
		kmon kmon-pagetypeinfo
	$(if $(UNITS),$(INSTALL) --verbose --mode=0644 --target-directory="$(DESTDIR)$(userunitdir)" $(UNITS))

install-ebpf:
	@test -d "$(EBPF_OUT)/bin" || { \
		echo "EBPF_OUT=$(EBPF_OUT) has no bin/: build ebpf-syscall first" >&2; \
		exit 1; \
	}
	$(INSTALL) --directory --verbose "$(DESTDIR)$(bindir)" \
		"$(DESTDIR)$(ebpfdir)" "$(DESTDIR)$(libdir)/ebpf-syscall"
	set -e; for bin in $(EBPF_BINS) $(EBPF_USER_BINS); do \
		$(INSTALL) --verbose --mode=0755 --target-directory="$(DESTDIR)$(ebpfdir)" \
			"$(EBPF_OUT)/bin/$$bin"; \
		ln --symbolic --force --verbose "$(ebpfdir)/$$bin" \
			"$(DESTDIR)$(bindir)/$$bin"; \
	done
	realpath "$(EBPF_OUT)" >"$(DESTDIR)$(libdir)/ebpf-syscall/version"

install-nvme:
	@test -x "$(NVME_SRC)" || { \
		echo "NVME_SRC=$(NVME_SRC) is not executable: install nvme-cli first" >&2; \
		exit 1; \
	}
	$(INSTALL) --directory --verbose "$(DESTDIR)$(bindir)" \
		"$(DESTDIR)$(nvmedir)" "$(DESTDIR)$(libdir)/nvme-cli"
	$(INSTALL) --verbose --mode=0755 --target-directory="$(DESTDIR)$(nvmedir)" \
		"$(NVME_SRC)"
	ln --symbolic --force --verbose "$(nvmedir)/nvme" \
		"$(DESTDIR)$(bindir)/nvme"
	src=$$(realpath "$(NVME_SRC)"); \
	case "$$src" in \
	/nix/store/*) printf '%s\n' "$$src" | cut --delimiter=/ --fields=1-4 >"$(DESTDIR)$(libdir)/nvme-cli/version" ;; \
	*) printf '%s\n' "$$src" >"$(DESTDIR)$(libdir)/nvme-cli/version" ;; \
	esac

install-dmidecode:
	@test -x "$(DMIDECODE_SRC)" || { \
		echo "DMIDECODE_SRC=$(DMIDECODE_SRC) is not executable: install dmidecode first" >&2; \
		exit 1; \
	}
	$(INSTALL) --directory --verbose "$(DESTDIR)$(bindir)" \
		"$(DESTDIR)$(dmidecodedir)" "$(DESTDIR)$(libdir)/dmidecode"
	$(INSTALL) --verbose --mode=0755 --target-directory="$(DESTDIR)$(dmidecodedir)" \
		"$(DMIDECODE_SRC)"
	ln --symbolic --force --verbose "$(dmidecodedir)/dmidecode" \
		"$(DESTDIR)$(bindir)/dmidecode"
	src=$$(realpath "$(DMIDECODE_SRC)"); \
	case "$$src" in \
	/nix/store/*) printf '%s\n' "$$src" | cut --delimiter=/ --fields=1-4 >"$(DESTDIR)$(libdir)/dmidecode/version" ;; \
	*) printf '%s\n' "$$src" >"$(DESTDIR)$(libdir)/dmidecode/version" ;; \
	esac

install-perf:
	@test -x "$(PERF_SRC)" || { echo "PERF_SRC=$(PERF_SRC) is not executable: install perf first" >&2; exit 1; }
	src=$$(realpath "$(PERF_SRC)"); \
	dir=$$(dirname "$$src"); \
	[ ! -x "$$dir/.perf-wrapped" ] || src="$$dir/.perf-wrapped"; \
	test "$$(head --bytes=4 "$$src" | od --address-radix=n --format=x1 | tr --delete ' \n')" = 7f454c46 || { \
		echo "PERF_SRC=$(PERF_SRC) is not an ELF binary: set PERF_SRC to the ELF binary" >&2; exit 1; }; \
	$(INSTALL) --directory --verbose "$(DESTDIR)$(bindir)" "$(DESTDIR)$(perfdir)" "$(DESTDIR)$(libdir)/perf"; \
	$(INSTALL) --verbose --mode=0755 "$$src" "$(DESTDIR)$(perfdir)/perf"; \
	ln --symbolic --force --verbose "$(perfdir)/perf" "$(DESTDIR)$(bindir)/perf"; \
	case "$$src" in \
	/nix/store/*) printf '%s\n' "$$src" | cut --delimiter=/ --fields=1-4 >"$(DESTDIR)$(libdir)/perf/version" ;; \
	*) printf '%s\n' "$$src" >"$(DESTDIR)$(libdir)/perf/version" ;; \
	esac

install-lspci:
	@test -x "$(LSPCI_SRC)" || { echo "LSPCI_SRC=$(LSPCI_SRC) is not executable: install pciutils first" >&2; exit 1; }
	$(INSTALL) --directory --verbose "$(DESTDIR)$(bindir)" "$(DESTDIR)$(lspcidir)" "$(DESTDIR)$(libdir)/pciutils"
	$(INSTALL) --verbose --mode=0755 --target-directory="$(DESTDIR)$(lspcidir)" "$(LSPCI_SRC)"
	ln --symbolic --force --verbose "$(lspcidir)/lspci" "$(DESTDIR)$(bindir)/lspci"
	src=$$(realpath "$(LSPCI_SRC)"); \
	case "$$src" in \
	/nix/store/*) printf '%s\n' "$$src" | cut --delimiter=/ --fields=1-4 >"$(DESTDIR)$(libdir)/pciutils/version" ;; \
	*) printf '%s\n' "$$src" >"$(DESTDIR)$(libdir)/pciutils/version" ;; \
	esac

install-caps:
	$(SETCAP) cap_dac_read_search=ep "$(DESTDIR)$(bindir)/kmon-pagetypeinfo"
	if [ -d "$(DESTDIR)$(ebpfdir)" ]; then \
		set -e; \
		$(SETCAP) cap_bpf,cap_perfmon,cap_dac_read_search=ep "$(DESTDIR)$(ebpfdir)/syscall_monitor"; \
		$(SETCAP) cap_bpf,cap_perfmon,cap_dac_read_search=ep "$(DESTDIR)$(ebpfdir)/mmap_readamp"; \
		$(SETCAP) cap_bpf,cap_perfmon=ep "$(DESTDIR)$(ebpfdir)/iouring_monitor"; \
		$(SETCAP) cap_bpf,cap_perfmon,cap_sys_admin=ep "$(DESTDIR)$(ebpfdir)/nvme_tp_monitor"; \
		$(SETCAP) cap_bpf,cap_perfmon,cap_sys_admin=ep "$(DESTDIR)$(ebpfdir)/nvme_uring_cmd_monitor"; \
	fi
	if [ -x "$(DESTDIR)$(nvmedir)/nvme" ]; then $(SETCAP) cap_dac_read_search,cap_sys_admin=ep "$(DESTDIR)$(nvmedir)/nvme"; fi
	if [ -x "$(DESTDIR)$(dmidecodedir)/dmidecode" ]; then $(SETCAP) cap_dac_read_search=ep "$(DESTDIR)$(dmidecodedir)/dmidecode"; fi
	if [ -x "$(DESTDIR)$(perfdir)/perf" ]; then $(SETCAP) cap_perfmon,cap_dac_read_search=ep "$(DESTDIR)$(perfdir)/perf"; fi
	if [ -x "$(DESTDIR)$(lspcidir)/lspci" ]; then $(SETCAP) cap_sys_admin=ep "$(DESTDIR)$(lspcidir)/lspci"; fi

uninstall-ebpf:
	set -e; for bin in $(EBPF_BINS) $(EBPF_USER_BINS); do \
		rm --force --verbose "$(DESTDIR)$(bindir)/$$bin" "$(DESTDIR)$(ebpfdir)/$$bin"; \
	done
	rm --force --verbose "$(DESTDIR)$(libdir)/ebpf-syscall/version"
	rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(ebpfdir)" \
		"$(DESTDIR)$(libdir)/ebpf-syscall" 2>/dev/null || true

uninstall-nvme:
	rm --force --verbose "$(DESTDIR)$(bindir)/nvme" "$(DESTDIR)$(nvmedir)/nvme" \
		"$(DESTDIR)$(libdir)/nvme-cli/version"
	rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(nvmedir)" \
		"$(DESTDIR)$(libdir)/nvme-cli" 2>/dev/null || true

uninstall-dmidecode:
	rm --force --verbose "$(DESTDIR)$(bindir)/dmidecode" "$(DESTDIR)$(dmidecodedir)/dmidecode" \
		"$(DESTDIR)$(libdir)/dmidecode/version"
	rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(dmidecodedir)" \
		"$(DESTDIR)$(libdir)/dmidecode" 2>/dev/null || true

uninstall-perf:
	rm --force --verbose "$(DESTDIR)$(bindir)/perf" "$(DESTDIR)$(perfdir)/perf" \
		"$(DESTDIR)$(libdir)/perf/version"
	rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(perfdir)" \
		"$(DESTDIR)$(libdir)/perf" 2>/dev/null || true

uninstall-lspci:
	rm --force --verbose "$(DESTDIR)$(bindir)/lspci" "$(DESTDIR)$(lspcidir)/lspci" \
		"$(DESTDIR)$(libdir)/pciutils/version"
	rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(lspcidir)" \
		"$(DESTDIR)$(libdir)/pciutils" 2>/dev/null || true

uninstall: uninstall-ebpf uninstall-nvme uninstall-dmidecode uninstall-perf uninstall-lspci
	rm --force --verbose "$(DESTDIR)$(bindir)/kmon" \
		"$(DESTDIR)$(bindir)/kmon-pagetypeinfo"
	set -e; for unit in $(notdir $(UNITS)); do \
		rm --force --verbose "$(DESTDIR)$(userunitdir)/$$unit"; \
	done

clean:
	rm --force kmon-pagetypeinfo

.PHONY: all install install-ebpf install-nvme install-dmidecode install-perf install-lspci install-caps uninstall uninstall-ebpf uninstall-nvme uninstall-dmidecode uninstall-perf uninstall-lspci clean
