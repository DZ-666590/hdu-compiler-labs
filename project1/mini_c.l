%option noyywrap
%{
#include <stdio.h>
%}
%%
int|if|while { printf("KW: %s\n",yytext); }
[a-zA-Z_][a-zA-Z0-9_]* { printf("ID: %s\n",yytext); }
[0-9]+ { printf("INT: %s\n",yytext); }
[ \t\r\n]+ { }
. { printf("UNHANDLED: %s\n",yytext); }
%%
int main(void) { yylex(); return 0; }
