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
   In each environment, under Deployment branches and tags, allow the branch
   `main` (manual recovery) and add a **Tag** rule `v*` (automatic releases).
   Keep required reviewers if configured. Protect release tags and main so
   only trusted maintainers can create release tags.
4. Review the project name and release artifacts before approving either environment.

## Release a version

Update the runtime VERSION and packaging/pyproject.toml version together if needed,
merge reviewed changes, and verify main CI. From a clean checkout, for example:

```sh
git switch main
git pull --ff-only
git tag -a v0.2.1 -m "Credenvoy 0.2.1"
git push origin v0.2.1
```

That's the normal release procedure. A new version tag automatically triggers
the release workflow, which checks the tag and version, builds, tests and
verifies the artifacts, then publishes to PyPI and GitHub Releases. Approve
the environment deployments if prompted. Verify the run and both destinations
before reporting success. Ordinary branch pushes and PRs never publish.

## Recover an existing release

Do not move, delete or recreate an existing version tag. If a tag predates
automatic releases, or publication needs recovery, dispatch the release workflow
from main using the existing tag:

```sh
gh workflow run release.yml --ref main -f tag=v0.2.0
```

Both destinations are enabled by default. If only one publication is missing,
set the other switch to false (`-f publish_pypi=false` or
`-f publish_github=false`). Do not republish a version that already exists.
Use `gh run list --workflow release.yml` and `gh run watch RUN_ID --exit-status`
or the Actions UI to inspect the outcome. A failed publishing job does not
roll back the other.

PyPI uses OIDC and publisher-generated attestations; GitHub publication
attests the assets and attaches the wheel, sdist, standalone script, source
archive and SHA256SUMS.

## Verify

Download the artifacts and compare the SHA-256 digests against SHA256SUMS.
For GitHub build provenance, use
`gh attestation verify credenvoy.py --repo tbrandenburg/credenvoy`.
For PyPI, use the index's provenance information. Checksums by themselves
do not establish trust. The offline smoke tests do not establish live provider
authentication, model entitlement or billing compatibility.
