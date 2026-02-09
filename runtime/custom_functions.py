"""
This file stores custom functions added by the agent.
"""



import sys
import inspect

module = sys.modules['runtime.custom_functions']
functions = inspect.getmembers(
    module, 
    predicate=lambda x: inspect.isfunction(x) and not (
        x.__name__.startswith('_') or 
        x.__name__.startswith('is')
    )
)

functions_dict = {}
for func in functions:
    functions_dict[func[0]] = func[1]

def calculate_integral():
    import sympy
    from sympy import symbols, integrate
    x = symbols('x')
    expression = x**2 * sympy.log(x)
    integral = integrate(expression, x)
    return str(integral)
