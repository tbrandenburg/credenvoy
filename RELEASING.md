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

## Prepare a version

- Update the runtime VERSION and packaging/pyproject.toml version together.
- Run `task check`, `task examples:check`, `python packaging/build.py`, and
  `python packaging/smoke.py` (Task, uv and pipx are build/test tools only).
- Merge reviewed changes and verify main CI. Create and push a reviewed version
  tag (for example v0.2.0) pointing to a commit on main. Do not reuse release tags.

## Build-only or publish

From Actions → Release distribution, select main, enter the existing version tag.
Both publishing switches default to false: this builds, tests and uploads a
temporary workflow artifact only. The workflow validates the tag against the
embedded/package version and requires the tagged commit to be an ancestor of main.
For a release, dispatch with the appropriate `publish_pypi` and/or
`publish_github` switches selected. The jobs consume the tested artifacts,
not a rebuild. PyPI uses OIDC and its publisher-generated attestations; GitHub
release publication attests the assets, then attaches the wheel, sdist, standalone
script, source archive and SHA256SUMS. A failed publishing job is not an automatic
rollback of the other job. Do not republish a version that already exists.

## Verify

Download the artifacts and compare the SHA-256 digests against SHA256SUMS.
For GitHub build provenance, use
`gh attestation verify credenvoy.py --repo tbrandenburg/credenvoy`.
For PyPI, use the index's provenance information. Checksums by themselves
do not establish trust. The offline smoke tests do not establish live provider
authentication, model entitlement or billing compatibility.
