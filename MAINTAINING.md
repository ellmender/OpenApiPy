# Maintaining OpenApiPy

This MIT fork tracks [Spotware OpenApiPy](https://github.com/spotware/OpenApiPy) for dependency and packaging maintenance. The fork publishes as `ellmender-openapipy` and imports as `ctrader_open_api`. Both distributions own that import path, so they should be installed in separate environments. Keep the upstream notices and identify the fork as unofficial in the package and documentation.

Use the upstream default branch as the baseline for protocol updates. The upstream 0.9.3 tag includes message changes reverted on the default branch. Release 0.9.4 starts from that revert. The security dependency ranges build on [upstream PR #44](https://github.com/spotware/OpenApiPy/pull/44). The explicit cryptography and urllib3 floors cascade security fixes through pyOpenSSL and Requests.

Review advisories for the locked environment and the allowed dependency floors before a release. Regenerate `poetry.lock` with `poetry lock --regenerate` after updating the floors. Exercise the installed wheel against the lowest and latest allowed protobuf versions and run `python -m unittest discover -s tests` for the offline SDK checks. The tests cover framing and API compatibility without a cTrader account.

Set the version in `pyproject.toml` before tagging the tested commit. Build its wheel and sdist and publish them through the Ellmender release tooling.

The GitHub App lacks permission to edit workflows. The inherited quality workflow targets Python 3.8 and needs replacing with wheel tests on supported versions. The inherited GitHub Release triggers use Spotware's publishing setup. Use a plain Git tag for the Ellmender build and release.
