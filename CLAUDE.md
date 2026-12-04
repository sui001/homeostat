# Working in this repo

- Commit and push straight to `main`. No branches or pull requests unless asked: GitHub Pages builds
  from `main`, and that is how pages go live.
- Read `REPO_MAP.md` first. Everything homeostat lives here: no new top-level folders, no separate repos.
- Every page gets `version.js`; firmware gets a `flash.ps1` version line. Commit before the final flash.
- No Liquid tags (double curly braces, or a curly brace with a percent sign) in any `.md` file: they break the Pages build.
