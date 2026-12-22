"""Stage-specific fixtures and the course's 13 semantic error classes."""

LEXICAL = [
    ("L01", "int main(){return 0;}", "int IDENT ( ) { return INTEGER ; }"),
    ("L02", "const int N=10; int a[N];", "const int IDENT = INTEGER ; int IDENT [ IDENT ] ;"),
    ("L03", "if(x>0)y=1;else y=-1;", "if ( IDENT > INTEGER ) IDENT = INTEGER ; else IDENT = - INTEGER ;"),
    ("L04", "while(i<100)i=i+1;", "while ( IDENT < INTEGER ) IDENT = IDENT + INTEGER ;"),
    ("L05", "int fact(int n){if(n<=1)return 1;return n*fact(n-1);}",
     "int IDENT ( int IDENT ) { if ( IDENT <= INTEGER ) return INTEGER ; return IDENT * IDENT ( IDENT - INTEGER ) ; }"),
    ("L06", "float p=3.14,q=1e2,r=0x1.8p+1;", "float IDENT = FLOAT , IDENT = FLOAT , IDENT = FLOAT ;"),
    ("L07", "int x[10];x[0]=1;x[9]=100;", "int IDENT [ INTEGER ] ; IDENT [ INTEGER ] = INTEGER ; IDENT [ INTEGER ] = INTEGER ;"),
    ("L08", "// one\r\n/* two\r\n */ 0x1e+2 077 .25 1. 0x.Ap-2 != && ||",
     "INTEGER + INTEGER INTEGER FLOAT FLOAT FLOAT != && ||"),
]

SYNTAX = [
    ("S01", "int main(){return 0;}", "return"),
    ("S02", "int main(){int a,b;a=1;b=2;return a+b;}", "assign"),
    ("S03", "int main(){int x=1,y;if(x>0)y=1;else y=2;return y;}", "if"),
    ("S04", "int main(){int i=0;while(i<10)i=i+1;return i;}", "while"),
    ("S05", "int fact(int n){if(n<=1)return 1;return n*fact(n-1);}", "call"),
    ("S06", "int main(){float a[2][3]={{1.5},{2.5}};return a[1][0];}", "lval"),
]

# name, stage, expected diagnostic category, line, column, source
INVALID = [
    ("E01", "llvm", "1", 2, 1, "int main(){\nz=1;return 0;}"),
    ("E02", "llvm", "2", 2, 5, "int main(){int a;\nint a;return 0;}"),
    ("E03", "llvm", "3", 2, 1, "int main(){\nf();return 0;}"),
    ("E04", "llvm", "4", 2, 5, "int f(){return 1;}\nint f(){return 0;}\nint main(){return 0;}"),
    ("E05", "llvm", "5", 2, 1, "int main(){int f;\nf();return 0;}"),
    ("E06", "llvm", "6", 2, 19, "int f(){return 0;}\nint main(){return f;}"),
    ("E07", "llvm", "7", 2, 3, "int main(){int a[3];\na[1.5]=0;return 0;}"),
    ("E08", "llvm", "8", 2, 1, "int main(){int a;\na[0]=1;return 0;}"),
    ("E09", "llvm", "9", 2, 19, "int f(int x){return x;}\nint main(){return f(1,2);}"),
    ("E10", "llvm", "10", 2, 1, "void f(){\nreturn 1;}\nint main(){return 0;}"),
    ("E11", "llvm", "11", 2, 21, "void f(){}\nint main(){int x=f()+1;return x;}"),
    ("E12", "llvm", "12", 2, 2, "int main(){int a[3];\na=2;return 0;}"),
    ("E13", "llvm", "13", 2, 1, "int main(){const int n=1;\nn=2;return 0;}"),
    ("E14_break", "llvm", "13", 1, 12, "int main(){break;return 0;}"),
    ("E15_dim", "llvm", "13", 1, 18, "int main(){int a[-1];return 0;}"),
    ("E16_global_init", "llvm", "13", 1, 15, "int x=1;int y=x;int main(){return y;}"),
    ("E17_stride", "llvm", "9", 2, 27, "void f(int a[][3]){}\nint main(){int a[2][4]; f(a[0]);return 0;}"),
    ("E18_excess_init", "llvm", "12", 1, 24, "int main(){int a[1]={1,2};return 0;}"),
    ("E19_float_mod", "llvm", "11", 1, 23, "int main(){return 1.0 % 2;}"),
    ("E20_entry", "llvm", "13", 1, 7, "float main(){return 0;}"),
    ("E21_array_float", "llvm", "12", 1, 22, "int main(){int a[1]={1.0};return 0;}"),
    ("E22_no_return_value", "llvm", "10", 1, 12, "int main(){return;}"),
    ("E23_array_const_write", "llvm", "13", 1, 31, "int main(){const int a[1]={1};a[0]=3;return 0;}"),
    ("E24_arg_scalar_type", "llvm", "9", 2, 21, "int f(int x){return x;}\nint main(){return f(1.0);}"),
    ("E25_dim_const_index", "llvm", "13", 1, 28, "const int a[1]={1};int b[a[1]];int main(){return 0;}"),
    ("E26_forward_call", "llvm", "3", 1, 19, "int main(){return f();}int f(){return 0;}"),
    ("E27_format", "llvm", "9", 1, 17, 'int main(){putf("%x",1);return 0;}'),
    ("E28_bound_int", "llvm", "13", 1, 19, "int main(){return 2147483648;}"),
    ("E29_bound_float", "llvm", "13", 1, 19, "int main(){return 0x1p128;}"),
    ("E30_infinite_init", "llvm", "13", 1, 8, "int x=1/0;int main(){return 0;}"),
    ("L09_char", "tokens", "A", 2, 1, "int x;\n~"),
    ("L10_comment", "tokens", "A", 2, 3, "int x;\n  /* unfinished"),
    ("L11_octal", "tokens", "A", 1, 1, "08"),
    ("L12_exponent", "tokens", "A", 1, 3, "  0x1p+"),
    ("S07_missing_expr", "ast", "B", 1, 18, "int main(){int x=;return 0;}"),
    ("S08_missing_bracket", "ast", "B", 1, 20, "int main(){int a[10;return 0;}"),
    ("S09_missing_semicolon", "ast", "B", 2, 1, "int main(){int i=1\nreturn 0;}"),
    ("S10_ordinary_rel", "ast", "B", 1, 20, "int main(){return 1<2;}"),
    ("S11_ordinary_not", "ast", "B", 1, 19, "int main(){return !1;}"),
    ("S12_parenthesized_cond", "ast", "B", 1, 17, "int main(){if((1<2))return 1;return 0;}"),
    ("S13_trailing_comma", "ast", "B", 1, 24, "int main(){int a[2]={1,};return 0;}"),
    ("S14_top_stmt", "ast", "B", 1, 8, "int a; a=1;"),
]

IR_ONLY = [
    ("const_shape", "", "4\n", 0, """
const int sizes[2] = {2, 3};
int sum(int p[][sizes[1]]) { return p[0][0] + p[1][1]; }
int main() {
    int a[sizes[0]][sizes[1]] = {{1}, {2, 3}};
    putint(sum(a));
    putch(10);
    return 0;
}
"""),
    ("zero_shape", "", "", 0, """
int a[2][0] = {{}, {}};
int main() { int b[0] = {}; return 0; }
"""),
    ("binary32_edges", "", "0x0p+0 -0x0p+0 0x1p-149 0x1.000002p+0 -2147483648\n", 0, """
const float single = 16777217 + -16777216.0;
float a[3] = {-0.0, 0x1p-149, 1.0000000596046448};
int main() {
    putfloat(single); putch(32);
    putfloat(a[0]); putch(32);
    putfloat(a[1]); putch(32);
    putfloat(a[2]); putch(32);
    putint(-2147483648); putch(10);
    return 0;
}
"""),
    ("function_namespace", "", "17\n", 0, """
int f(int x) { return x + 1; }
int main() { int f = 8; putint(f + f(f)); putch(10); return 0; }
"""),
    ("official_abi_fixture", "", "start=2\n7 A 1.250000 %\nstop=4\n", 0, """int main() {
starttime();
putf("%d %c %f %%\\n", 7, 65, 1.25);
stoptime();
return 0;
}
"""),
]
