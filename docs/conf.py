# Configuration file for the Sphinx documentation builder.

project = 'agent-skills-pss'
copyright = '2026, Matthew Ballance'
author = 'Matthew Ballance'

# `pss` listings are highlighted by pygments-pss, which registers itself.
extensions = ['myst_parser']
myst_heading_anchors = 3

# `examples` holds the files the pages include and link to, not pages.
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store', 'examples']

html_theme = 'furo'
html_baseurl = 'https://psstools.github.io/agent-skills-pss/'
