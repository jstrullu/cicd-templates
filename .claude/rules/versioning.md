---
paths:
  - "azure-pipelines/jobs/json_semantic_version.yml"
  - "azure-pipelines/jobs/finalisation.yml"
  - "azure-pipelines/steps/**"
  - "github-actions/actions/semantic-version/**"
  - "github-actions/actions/finalisation/**"
  - "github-actions/actions/set-version-file/**"
---

# Semantic Versioning System

## Two strategies

- **`semver`** (default) — cicd.json + PR title override. Requires a
  PR-based flow to make full use of the override.
- **`git-sha`** — tag = short git SHA (`git rev-parse --short=7 HEAD`), no
  `cicd.json` read/write, no git tag, no Finalization commit. Matches what
  every real consumer pipeline in the org's portfolio actually does today,
  and is the only option that works with `pr: none` / trigger-only
  pipelines (the PR-title mechanism has nothing to read there).

  Azure parameter: `versioningStrategy: 'semver' | 'git-sha'` on the
  pipeline entry point (propagated down to `json_semantic_version.yml` and
  `resolve_gitflow_context.yml`).
  GitHub Actions input: `versioning-strategy: 'semver' | 'git-sha'` on the
  `semantic-version` composite action.

  In `git-sha` mode, `resolve_gitflow_context.yml` forces `shouldTag` and
  `shouldFinalize` to `false` regardless of git flow branch policy — there
  is no semver version to tag or persist, so Finalization would otherwise
  fire a commit with nothing meaningful to write.

## Flow (semver strategy)

1. **Read** — `cicd.json` from consumer repo root: `{"version": "1.2.3"}`
2. **Check override** — PR title scanned for `#VERSION MAJOR/MINOR/PATCH`
3. **Bump** — `semver` npm CLI increments version
4. **Output** — `DockerTag` variable available to all downstream stages
5. **Finalize** — Write new version back, commit with `***NO_CI***`

Azure: between 3 and 4, when `shouldTag` and there is a bump, the git tag is reserved on the built commit
(`Reserve version tag`). A tag owned by another commit means next patch. Finalization replays only the
version commit if the branch moved. GitHub Actions does not do this yet.

## cicd.json (Consumer Contract)

Every consumer repo MUST have `cicd.json` at root:
```json
{"version": "0.0.0"}
```

## Git Flow Context

`resolve_gitflow_context.yml` determines:
- `shouldDeploy` — Whether to run Docker/K8s stages
- `deployEnvironment` — Target: dev, staging, production
- `shouldTag` — Whether to create git tag
- `shouldFinalize` — Whether to commit version + push

Based on branch + gitFlowType parameter (github-flow, gitflow, trunk-based, gitlab-flow).

## Language-Aware Finalization

Version is also updated in language-specific files:
- **.NET**: `<AssemblyVersion>` in .csproj
- **Node.js/Angular**: `npm version` (updates package.json)
- **Python**: pyproject.toml / setup.cfg / setup.py (sed replacement)
- **Maven**: `mvn versions:set` (updates pom.xml)
- **Flutter/Go/Java Gradle**: cicd.json only

## Git Tag Format

`{branch}-{major}.{minor}.{patch}` — e.g., `master-1.2.3`, `develop-1.3.0-rc.1`
