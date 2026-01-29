# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),  
and this project does not currently use version tags, but may adopt them in the future.

---

## [Unreleased]

---

## [2025-07-18] Manual Installation Fixes for Compatibility

### Added
- `requirements.txt` with the main packages installed and this CHANGELOG.md file

### Fixed
- Compatibility issues that prevented the app from running with the default dependency versions.

```
INFO: pip is looking at multiple versions of aequitas to determine which version is compatible with other requirements. This could take a while.
ERROR: Cannot install -r requirements.txt (line 1) and triage because these package versions have conflicting dependencies.

The conflict is caused by:
    dash 3.1.1 depends on Flask<3.2 and >=1.0.4
    aequitas 0.42.0 depends on Flask==0.12.2

To fix this you could try to:
1. loosen the range of package versions you've specified
2. remove package versions to allow pip to attempt to solve the dependency conflict

ERROR: ResolutionImpossible: for help visit https://pip.pypa.io/en/latest/topics/dependency-resolution/#dealing-with-dependency-conflicts
``` 

### Details

- Load a virtual environment:
  ```bash
  direnv allow
  ```
- Installed a specific version of `triage` manually to match internal tooling:
  ```bash
  pip install triage==5.5.1
  ```
- Updated Flask to meet Dash’s version requirements:
  ```bash
  pip install "Flask>=2.0,<3.2"
  ```
- Installed a compatible version of Dash:
  ```bash
  pip install dash==3.1.1
  ```
- Installed Dash Bootstrap Components for UI support:
  ```bash
  pip install dash-bootstrap-components==2.0.3
  ```
- Upgraded psycopg2 for compatibility:
  ```bash
  pip install --upgrade psycopg2-binary
  ```
### Notes
- We still need to fix this for general compatibility #TODO
