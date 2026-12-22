%option noyywrap
%{
#include <stdio.h>
%}

%%
[0-9]+       { printf("INT: %s\n", yytext); }
[ \t\r\n]+   { /* 跳过空白 */ }
.            { /* 跳过其他字符 */ }
%%

int main(void) {
    yylex();
    return 0;
}
