PYTHON ?= python3
CLANG ?= clang
CC ?= cc

.PHONY: all check reference learn45 clean
all:
	$(PYTHON) -B sysyc.py --help

check:
	$(PYTHON) -B testbench/check_project.py --clang "$(CLANG)" --cc "$(CC)"

reference:
	$(MAKE) -C course check PYTHON="$(PYTHON)" CC="$(CC)"

learn45:
	$(MAKE) -C course learn45 PYTHON="$(PYTHON)" CC="$(CC)"

clean:
	rm -rf build course/build
