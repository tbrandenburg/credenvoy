# Releasing Credenvoy

The four Taskfiles remain the runtime source of truth. The packaging metadata and
build helpers are development/release-only; the wheel and sdist contain the generated
engine, public metadata, README and license files. No credentials or runtime
dependencies are included.

## One-time setup (manual, not performed by CI)

1. Verify that the PyPI project name `credenvoy` is available or controlled by this
   repository's maintainer. If new, create a pending Trusted Publisher at
   [PyPI publishing settings](https://pypi.org/manage/account/publishing/).
2. Configure owner `tbrandenburg`, repository `credenvoy`, workflow
   `release.yml`, environment `pypi`. For an existing project, add this publisher
   in its project settings. No API token is needed.
3. In repository Settings → Environments, create `pypi` and `github-release`.
   Restrict deployments to main and configure required reviewers if available.
   Protect release tags and main. Only trusted maintainers should be allowed
   to dispatch the release workflow.
4. Review the project name and release artifacts before approving either environment.

## Release a version

Update the runtime VERSION and packaging/pyproject.toml version together if needed.
Merge reviewed changes, verify main CI, and use an authenticated GitHub CLI from
a clean checkout. For example, for a new v0.2.0 release:

```sh
git switch main
git pull --ff-only
git tag -a v0.2.0 -m "Credenvoy 0.2.0"
git push origin v0.2.0
gh workflow run release.yml --ref main -f tag=v0.2.0
```

If the tag already exists, verify it points to the intended reviewed commit and
skip tag creation. Never move or reuse a tag for different content.
Pushing the tag and dispatching the workflow are consecutive release steps;
dispatch from main to match the configured deployment environments. Both
publishing switches default to true. The workflow checks the version and tag,
runs all release checks, builds and tests artifacts, verifies checksums, and
publishes the tested wheel and sdist to PyPI and the assets to GitHub Releases.
No separate dry run is needed. Approve the environment deployments when prompted.

Check the run in Actions or with `gh run list --workflow release.yml` and
`gh run watch RUN_ID --exit-status`. Verify the version is available on PyPI
and GitHub Releases. If one destination already succeeded, dispatch with that
destination's publishing switch false to retry only the missing destination.
Do not republish a version that already exists. Only disable both switches
when a build without publication is explicitly requested.

PyPI uses OIDC and publisher-generated attestations; GitHub publication
attests the assets and attaches the wheel, sdist, standalone script, source
archive and SHA256SUMS. A failed publishing job does not roll back the other.

## Verify

Download the artifacts and compare the SHA-256 digests against SHA256SUMS.
For GitHub build provenance, use
`gh attestation verify credenvoy.py --repo tbrandenburg/credenvoy`.
For PyPI, use the index's provenance information. Checksums by themselves
do not establish trust. The offline smoke tests do not establish live provider
authentication, model entitlement or billing compatibility.
