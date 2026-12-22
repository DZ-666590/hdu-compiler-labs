CC = cc
CFLAGS = -std=c11 -Wall -Wextra -Wpedantic -Werror -O0 -g
PYTHON = python3
CORE = leftrec.c leftfactor.c firstfollow.c ll1.c
.PHONY: all check test clean
all: lab check_environment
lab: demo.c grammar.c lab.h transform.h $(CORE)
	$(CC) $(CFLAGS) demo.c grammar.c $(CORE) -o $@
check_environment: check_environment.c grammar.c lab.h
	$(CC) $(CFLAGS) check_environment.c grammar.c -o $@
check: check_environment
	./check_environment
test_api: ../tests/test_api.c grammar.c lab.h transform.h $(CORE)
	$(CC) $(CFLAGS) -I. ../tests/test_api.c grammar.c $(CORE) -o $@
test: lab check test_api
	./test_api
	$(PYTHON) ../tests/test_lab.py --lab ./lab
clean:
	rm -f lab check_environment test_api
