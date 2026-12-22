%nonterm E T F E_r T_r
%token ( ) * + - / id
%start E
F -> ( E )
F -> id
E_r -> + T E_r
E_r -> - T E_r
E -> T E_r
E_r -> ε
T_r -> * F T_r
T_r -> / F T_r
T -> F T_r
T_r -> ε
