CC ?= cc
CLANG ?= clang
PYTHON ?= python3
FLEX ?= flex
export PYTHONUTF8 = 1

.PHONY: check doctor lab1 lab2 lab3 lab4 clean
check: doctor lab1 lab2 lab3 lab4
	@echo "PASS: all four labs"

doctor:
	@for tool in "$(CC)" "$(CLANG)" "$(PYTHON)" "$(FLEX)"; do \
		command -v "$$tool" >/dev/null || { echo "Missing $$tool. See README.md"; exit 1; }; \
	done
	@$(PYTHON) -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else "Python 3.9+ required")'
	@printf 'define i32 @read(ptr %%p) { %%v = load i32, ptr %%p ret i32 %%v }\n' | \
		$(CLANG) -Wno-override-module -x ir -c -o /dev/null - || { echo "Clang must support LLVM opaque pointers"; exit 1; }

lab1:
	$(MAKE) -C project1 check

lab2:
	$(MAKE) -C project2/C all check test
	$(PYTHON) project2/工具/独立正则参照.py
	$(PYTHON) project2/工具/核对状态图.py

lab3:
	$(MAKE) -C project3/C test
	./project3/C/lab check project3/C/GRAMMAR

lab4:
	$(MAKE) -C project4 check reference learn45

clean:
	$(MAKE) -C project1 clean
	$(MAKE) -C project2/C clean
	$(MAKE) -C project3/C clean
	$(MAKE) -C project4 clean
