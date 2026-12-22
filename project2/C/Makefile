CC = cc
CFLAGS = -std=c11 -Wall -Wextra -Wpedantic -Werror -O0 -g
CORE = automata.c regex_parser.c thompson.c subset.c minimize.c
HEADERS = lab.h core_internal.h
.PHONY: all check test sanitize clean
all: demo check_environment visualize test_lab

demo: demo.c $(CORE) $(HEADERS)
	$(CC) $(CFLAGS) demo.c $(CORE) -o $@
visualize: visualize.c $(CORE) $(HEADERS)
	$(CC) $(CFLAGS) visualize.c $(CORE) -o $@
check_environment: check_environment.c automata.c regex_parser.c lab.h
	$(CC) $(CFLAGS) check_environment.c automata.c regex_parser.c -o $@
test_lab: test_lab.c verify.c verify.h $(CORE) $(HEADERS)
	$(CC) $(CFLAGS) test_lab.c verify.c $(CORE) -o $@
check: check_environment
	./check_environment
test: test_lab
	./test_lab
sanitize:
	$(CC) $(CFLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer test_lab.c verify.c $(CORE) -o test_lab_sanitize
	./test_lab_sanitize
clean:
	rm -f demo check_environment visualize test_lab test_lab_sanitize
