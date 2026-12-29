"""JEE-style problems written out as plans by hand, with answers from standard results.

They measure the solving engine only. They do not measure how well a language
model reads a photo or writes the plan.
"""

JEE_PLANS = [
    # (question, level, plan, answer)
    ("Limit of (1 - cos 2x)/x^2 as x -> 0", "Main", [{"op": "limit", "expr": "(1-cos(2x))/x^2", "point": "0"}], "2"),
    ("Limit of (x^3 - 1)/(x - 1) as x -> 1", "Main", [{"op": "limit", "expr": "(x^3-1)/(x-1)", "point": "1"}], "3"),
    ("Limit of (1 + 2/x)^x as x -> infinity", "Main", [{"op": "limit", "expr": "(1+2/x)^x", "point": "oo"}], "e^2"),
    ("Limit of (tan x - sin x)/x^3 as x -> 0", "Advanced", [{"op": "limit", "expr": "(tan(x)-sin(x))/x^3", "point": "0"}], "1/2"),
    ("Integral of x e^x from 0 to 1", "Main", [{"op": "integrate", "expr": "x e^x", "lower": "0", "upper": "1"}], "1"),
    ("Integral of sin x/(sin x + cos x) from 0 to pi/2", "Main", [{"op": "integrate", "expr": "sin(x)/(sin(x)+cos(x))", "lower": "0", "upper": "pi/2"}], "pi/4"),
    ("Integral of |x - 1| from 0 to 3", "Main", [{"op": "integrate", "expr": "|x-1|", "lower": "0", "upper": "3"}], "5/2"),
    ("Integral of floor(x^2) from 0 to 2", "Advanced", [{"op": "integrate", "expr": "floor(x^2)", "lower": "0", "upper": "2"}], "5-sqrt(2)-sqrt(3)"),
    ("Integral of ln(1 + tan x) from 0 to pi/4", "Advanced", [{"op": "integrate", "expr": "ln(1+tan(x))", "lower": "0", "upper": "pi/4"}], "pi ln(2)/8"),
    ("Integral of x^2/(1 + e^x) from -2 to 2", "Advanced", [{"op": "integrate", "expr": "x^2/(1+e^x)", "lower": "-2", "upper": "2"}], "8/3"),
    ("Derivative of x^x at x = 1", "Main", [{"op": "differentiate", "expr": "x^x", "at": "1"}], "1"),
    ("Second derivative of x^3 ln x at x = 1", "Main", [{"op": "differentiate", "expr": "x^3 ln(x)", "order": 2, "at": "1"}], "5"),
    ("Greatest value of x e^(-x)", "Main", [{"op": "maximum", "expr": "x e^(-x)"}], "1/e"),
    ("Greatest value of 3 sin x + 4 cos x on [0, 2pi]", "Main", [{"op": "maximum", "expr": "3sin(x)+4cos(x)", "lower": "0", "upper": "2pi"}], "5"),
    ("Least value of x^2 + 16/x for x in [1, 5]", "Main", [{"op": "minimum", "expr": "x^2+16/x", "lower": "1", "upper": "5"}], "12"),
    ("Sum of 1/(k(k+1)) from 1 to infinity", "Main", [{"op": "sum", "expr": "1/(k(k+1))", "var": "k", "lower": "1", "upper": "oo"}], "1"),
    ("Sum of k^2 for k = 1 to 20", "Main", [{"op": "sum", "expr": "k^2", "var": "k", "lower": "1", "upper": "20"}], "2870"),
    ("Sum of k/2^k from 1 to infinity", "Advanced", [{"op": "sum", "expr": "k/2^k", "var": "k", "lower": "1", "upper": "oo"}], "2"),
    ("x + y = 5 and xy = 6: find x^3 + y^3", "Main", [{"op": "solve", "equations": ["x+y=5", "x y=6"], "unknowns": ["x", "y"], "report": "x^3+y^3"}], "35"),
    ("Sum of roots of |x - 2|^2 + |x - 2| - 2 = 0", "Main", [{"op": "solve", "equations": ["|x-2|^2+|x-2|-2=0"], "pick": "sum"}], "4"),
    ("Number of solutions of 2 sin^2 x + 3 sin x - 2 = 0 in [0, 2pi]", "Main", [{"op": "solve", "equations": ["2sin(x)^2+3sin(x)-2=0"], "lower": "0", "upper": "2pi", "pick": "count"}], "2"),
    ("Solve sqrt(x + 2) = x", "Main", [{"op": "solve", "equations": ["sqrt(x+2)=x"]}], "2"),
    ("Solve log_2 x + log_2 (x - 2) = 3", "Main", [{"op": "solve", "equations": ["log_2(x)+log_2(x-2)=3"]}], "4"),
    ("Number of integers with x^2 - 7x + 10 <= 0", "Main", [{"op": "inequality", "expr": "x^2-7x+10<=0", "pick": "count_integers"}], "4"),
    ("Number of integers with (x - 1)/(x - 5) < 0", "Main", [{"op": "inequality", "expr": "(x-1)/(x-5)<0", "pick": "count_integers"}], "3"),
    ("Determinant of [[1,2,3],[4,5,6],[7,8,10]]", "Main", [{"op": "determinant", "matrix": [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "10"]]}], "-3"),
    ("k that makes [[1,2,3],[2,k,1],[3,1,2]] singular", "Main", [{"op": "determinant", "matrix": [["1", "2", "3"], ["2", "k", "1"], ["3", "1", "2"]]}, {"op": "solve", "equations": ["r_1=0"], "var": "k"}], "3/7"),
    ("Area between y = x^2 and y = x + 2", "Main", [{"op": "integrate", "expr": "x+2-x^2", "lower": "-1", "upper": "2"}], "9/2"),
    ("Slope of the tangent to y = x^3 - 3x at its x-intercept with x > 0", "Main", [{"op": "solve", "equations": ["x^3-3x=0", "x>0"], "pick": "max"}, {"op": "differentiate", "expr": "x^3-3x", "at": "r_1"}], "6"),
    ("|z| for z = (3 + 4i)/(1 - 2i)", "Main", [{"op": "evaluate", "expr": "|(3+4i)/(1-2i)|"}], "sqrt(5)"),
]
