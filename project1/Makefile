CC ?= cc
FLEX ?= flex
CFLAGS ?= -std=c11 -Wall -Wextra
PROGRAMS = check hello bug_fixed warn_fixed test loop
SCANNERS = demo numbers mini_c mini_c_id_first
BINS = $(addprefix build/,$(PROGRAMS) $(SCANNERS) two_files test_debug)

.PHONY: all check clean
all: $(BINS)

build:
	mkdir -p $@

$(addprefix build/,$(PROGRAMS)): build/%: %.c | build
	$(CC) $(CFLAGS) $< -o $@

build/test_debug: test.c | build
	$(CC) $(CFLAGS) -DDEBUG -g $< -o $@

build/two_files: main.c add.c | build
	$(CC) $(CFLAGS) $^ -o $@

$(addprefix build/,$(SCANNERS)): build/%: %.l | build
	$(FLEX) -o build/$*_lex.c $<
	$(CC) -std=gnu11 build/$*_lex.c -o $@

check: all
	@sh verify.sh

clean:
	rm -rf build
