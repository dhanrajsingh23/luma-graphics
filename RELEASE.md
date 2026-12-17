# Publish Luma to PyPI

The public source repository is [dhanrajsingh23/luma-graphics](https://github.com/dhanrajsingh23/luma-graphics). Its workflow at `.github/workflows/release.yml` builds a wheel and source archive, then publishes them through PyPI Trusted Publishing. No PyPI token is stored in the repository.

## One-time account setup

1. Sign in to PyPI and open **Account settings → Publishing → Add a new pending publisher**.
2. Enter owner `dhanrajsingh23`, repository `luma-graphics`, workflow filename `release.yml`, and environment `pypi`.
3. Create and publish the GitHub release for tag `v0.2.0`.

The release workflow runs when a GitHub release is published. The PyPI project name is `luma-graphics`.

For each later release, update the version in `pyproject.toml` and `luma/__init__.py`, add a changelog entry, build the distributions, push a matching `vX.Y.Z` tag, and publish its GitHub release.

PyPI recommends Trusted Publishing for CI uploads. See its [publishing guide](https://docs.pypi.org/publishing/publishing-to-pypi/) and [GitHub Actions setup](https://docs.pypi.org/trusted-publishers/using-a-publisher/).
