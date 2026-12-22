#!/bin/sh
set -eu
check_output() {
    program=$1
    expected=$2
    input=${3:-}
    actual=$(printf '%s\n' "$input" | "./build/$program")
    if [ "$actual" != "$expected" ]; then
        printf '%s expected [%s], got [%s]\n' "$program" "$expected" "$actual" >&2
        exit 1
    fi
}
check_output check 'add(2,3)=5'
check_output hello 'Hello, Compiler! 2 + 3 = 5'
check_output bug_fixed 'hello'
check_output warn_fixed 'wrong type'
check_output two_files '3 + 5 = 8'
check_output test 'answer = 42'
check_output test_debug '[DEBUG] x = 42
answer = 42'
check_output demo 'INT: 123' 'x123'
check_output numbers 'DEC: 42
OCT: 077
HEX: 0xF
FLOAT: 1.5' '42 077 0xF 1.5'
check_output mini_c 'KW: int
ID: integer
INT: 2' 'int integer 2'
check_output mini_c_id_first 'ID: int' 'int'
result=$(./build/loop)
printf '%s\n' "$result" | grep -qx 'sum = 100000000000000'
echo 'PASS: 12 C and Flex programs'
