import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

project = "looper"
author = "looper contributors"
release = "0.1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx_autodoc_typehints",
    "myst_parser",
]

html_theme = "furo"

# Emit a .nojekyll file so GitHub Pages doesn't suppress _static/ directories
# if the output is ever served without the Actions-based deployment pipeline.
html_extra_path = [".nojekyll"]

# MyST: allow {eval-rst} and admonition directives inside .md files
myst_enable_extensions = ["colon_fence"]

# autodoc
autodoc_member_order = "bysource"
autodoc_typehints = "description"

# treat both .md and .rst as valid source formats (.rst kept as fallback)
source_suffix = {
    ".md": "markdown",
    ".rst": "restructuredtext",
}

# Napoleon: Google-style docstrings
napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_use_param = True
napoleon_use_rtype = True
