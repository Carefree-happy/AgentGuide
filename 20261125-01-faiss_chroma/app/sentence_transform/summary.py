"""
error: Distribution `torch==2.15.0 @ registry+https://pypi.org/simple` can't be installed because it doesn't have
a source distribution or wheel for the current platform

uv add "sentence-transformers<5.2"


                                                                              
error: A module that was compiled using NumPy 1.x cannot be run in
NumPy 2.4.6 as it may crash. To support both 1.x and 2.x
versions of NumPy, modules must be compiled with NumPy 2.0.
Some module may need to rebuild instead e.g. with 'pybind11>=2.12'.

If you are a user of the module, the easiest solution will be to
downgrade to 'numpy<2' or try to upgrade the affected module.
We expect that some modules will need time to support NumPy 2.

uv add "numpy<2"




uv add transformers
"""
