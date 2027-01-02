# Hero maker

These scripts make the detailed heroes in `vercel-upload/assets/heroes`.

1. `pip install bpy numpy scipy pillow scikit-image numba trimesh embreex xatlas meshoptimizer`
2. Clone https://github.com/makehumancommunity/mpfb2 as `mpfb`. Its human body is free for every use (CC0).
3. Set the folder in `body.py` and `make.py`, then run `python3 make.py duelist captain`.

Each hero has its own file with its clothes (`captain.py`, `duelist.py`). The website does not serve this folder.
