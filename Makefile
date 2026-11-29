PREFIX ?= /usr/local
BINDIR ?= $(PREFIX)/bin
SHAREDIR ?= $(PREFIX)/share/pumimask

.PHONY: all check test install uninstall

all: check

check:
	perl -c pumimask
	perl -I. -c RepeatMasker
	perl -I. -c ProcessRepeats
	perl -I. -c RMBlastSearchEngine.pm
	perl -I. -c NCBIBlastSearchEngine.pm
	perl -I. -c RepeatMaskerConfig.pm

test: check
	python3 tests/ci_pumimask_test.py

# Clean side-by-side install: installs PumiMask under $(SHAREDIR) and places
# only the `pumimask` entry point in $(BINDIR) without overwriting any stock
# `RepeatMasker` installation.
install:
	install -d "$(DESTDIR)$(BINDIR)" "$(DESTDIR)$(SHAREDIR)"
	cp -R RepeatMasker ProcessRepeats DateRepeats DupMasker RepeatProteinMask \
	      addRepBase.pl configure pumimask *.pm Matrices Libraries util \
	      LICENSE repeatmasker.help "$(DESTDIR)$(SHAREDIR)/"
	chmod 0755 "$(DESTDIR)$(SHAREDIR)/pumimask" "$(DESTDIR)$(SHAREDIR)/RepeatMasker" "$(DESTDIR)$(SHAREDIR)/ProcessRepeats"
	ln -sf "$(SHAREDIR)/pumimask" "$(DESTDIR)$(BINDIR)/pumimask"

uninstall:
	rm -f "$(DESTDIR)$(BINDIR)/pumimask"
	rm -rf "$(DESTDIR)$(SHAREDIR)"
