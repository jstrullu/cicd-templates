# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- extraBuildJobs parameter (jobList, default []) appended to BuildAndTest (#17)

### Fixed
- Azure : une branche dont le dernier segment est `main` ou `master` (ex. `tmp/x/master`) n'est plus traitée comme la branche principale
- Azure : deux builds ne publient plus la même version. Le tag git `{branche}-{version}` est réservé avant le build, sur le commit construit ; s'il appartient à un autre commit, la version suivante est prise. L'étape `Tag version`, jamais exécutée, est supprimée
- Azure : push du commit de version rejeté parce que la branche a avancé : seul ce commit est rejoué sur la tête (5 essais, sans force-push)

### Changed
- Potential fix for code scanning alert no. 1: Workflow does not contain permissions


## [1.5.1] - 2026-12-11

### Changed
- analyse de sécurité du repo (Trivy + Semgrep → DefectDojo)

### Fixed
- chemins Semgrep relatifs au repo
- lier pysemgrep à côté de semgrep
- auto_create_context=true pour le premier envoi


## [1.5.0] - 2026-12-07

### Added
- scan Trivy des images construites
- job et action security-scan (Trivy + Semgrep → DefectDojo)
- script de scan Trivy + Semgrep vers DefectDojo
- séparation des CVE avec et sans correctif


## [1.4.0] - 2026-11-06

### Added
- deployMode none et login registry pour dotnetcore_pipeline
- login registry optionnel en mode cli, deployMode none

### Changed
- pool par défaut k8s-dotnet (agents KEDA du cluster sisodistribution)
- Merge commit '3edd3f47bf4eadcb33170de77fb204752c968ec9' into work/2-cicd-29-motif-des-tests-net-pa

### Fixed
- BOM dans cicd.json et .NET pour la couverture Flutter (CICD-28)
- remplacer les tâches Node en fin de vie (CICD-28)
- ne compter que les projets de tests existants
- remplir le dossier du cache NuGet (NUGET_PACKAGES)
- motif des projets de tests paramétrable (CICD-29)
- vérifier tous les Deployments de la release après helm deploy


## [1.3.2] - 2026-10-19

### Fixed
- remplacer PowerShell@2 par bash pour AssemblyVersion
- installer semver sans droits root (EACCES sur agent auto-hébergé)
- pin Build/Typecheck job to self-hosted pool


## [1.3.1] - 2026-09-17

### Fixed
- link variable group into Docker build stage


## [1.3.0] - 2026-09-14

### Changed
- CICD-21: semantic versioning + finalization for the GitLab .NET stack
- CICD-5: extract reusable GitLab CI template for .NET build+test
- CICD-3/4: dotnet build + dotnet test jobs on GitLab CI
- CICD-2: hello GitLab - minimal 1-stage/1-job pipeline

### Fixed
- GitLab consumer example used include:project, wrong for a GitHub-hosted repo
- link variable groups into Docker build/deploy stages


## [1.2.1] - 2026-09-10

### Added
- parameterize agent pool name for docker/helm jobs

### Fixed
- run helm_deploy jobs on Self-Hosted-K3s pool
- fixing pool for registry
- point npm/yarn install cache to Pipeline.Workspace to match Cache@2 path
- query PR title via System.AccessToken instead of restCallBuildTask
- skip npm version for non-semver project versions
- replace shellexec/JsonPatch marketplace tasks with plain bash step
- declare missing projectFile parameter in finalisation template
- resolve Azure Pipelines template refs from repo root


## [1.2.0] - 2026-09-09

### Added
- adding badges for CI status and released version

### Changed
- CICD-19: new .NET MAUI Android + Play Store publish stack
- CICD-17: per-stage Docker rebuilds for staged Helm deploy (ShopTemplate)
- CICD-20: multi-client monorepo support on the Astro stack (RestoTemplate)
- CICD-16: --build-arg support on the mono-image insecure-cli Docker job
- CICD-13: Sandbox -> Prod staged deploy with manual approval (helm mode)
- CICD-12: multi-image Docker support (dotnetcore stack)
- CICD-10: Helm deploy CLI direct (agent already in-cluster)
- CICD-9: Docker build/push CLI direct (insecure in-cluster registry)
- CICD-8: optional git-sha versioning strategy alongside semver
- CICD-11: add Astro stack (typecheck + build)
- CICD-6: fix remaining jstrullu/cicd references in GitHub Actions files
- CICD-7: switch .NET coverage from VSTest to coverlet XPlat
- CICD-6: fix jstrullu/cicd references to jstrullu/cicd-templates
- updating actions versions to latest

### Fixed
- CICD-19 yamllint failure - duplicate PLACEHOLDER key

### Documentation
- mark PentestSaaS and QualiForma as on standby, not blocked
- cover the full 14-project Azure DevOps portfolio, not just 8
- add concrete per-project portfolio migration map


## [1.1.0] - 2026-07-20

### Added
- add Azure param type check A4 Contract validator now verifies that a literal value passed to an Azure template matches the parameter's declared `type`. Complements A2 (unknown parameter) and A3 (missing required parameter), which only checked names.

### Fixed
- fixing template paths


## [1.0.1] - 2026-07-15

### Fixed
- fixing release CI to be triggered manualy of do not work properly


## [0.8.2] - 2026-03-03

### Added
- add dependency caching, timeouts, mutation testing parity, and artifact retention


## [0.7.0] - 2026-03-03

### Added
- Add `enableSecurityChecks` parameter to dotnetcore, flutter, and java_gradle_avro pipelines
- Create flutter/security_checks.yml job template (Snyk)
- Uncomment and conditionally enable SonarQube in Angular build template

### Changed
- Update Angular jobs from Node.js 18.x to 20.x
- Remove `continueOnError` from .NET SonarQube tasks for consistency with other stacks

## [0.6.1] - 2026-03-03

### Added
- Make SonarQube steps optional in dotnetcore and flutter GitHub Actions

### Changed
- Use PAT_TOKEN to bypass branch protection in changelog workflows

## [0.6.0] - 2026-03-03

### Added
- Complete GitHub Actions parity with Azure Pipelines for all 9 stacks
- Add security checks (Snyk) to all language pipelines
- Add parameterizable git user email/name for finalization

### Fixed
- Use GitHub Contents API to bypass branch protection in CI workflows
- Release workflow uses direct push with admin bypass for changelog freeze

## [0.5.1] - 2026-03-03

### Documentation
- Update README with new stacks, GitHub Actions usage, and repo CI/CD

## [0.5.0] - 2026-03-03

### Added
- Add release workflow and changelog freeze script

## [0.1.0] - Initial release

### Added
- Azure Pipelines templates for .NET Core, Java/Gradle, Java/Gradle Avro, Angular/npm, and Flutter
- Semantic versioning with JSON file storage and PR title parsing (`#VERSION MAJOR/MINOR/PATCH`)
- Docker build and publish job template
- Kubernetes deployment job template
- SonarQube integration across all language templates
- Snyk security scanning for .NET Core
- Flutter-specific versioning with Cider and Firebase deployment
- Multi-stage pipeline pattern: Initialization, Build & Test, Docker, Deploy, Finalization
- GitHub Actions CI and auto-changelog workflows
- Mutation testing support for all languages
- Per-branch version increment for each git flow strategy
- Configurable git flow strategy (github-flow, gitflow, trunk-based, gitlab-flow)
- Port Azure Pipelines templates to GitHub Actions
- Add community and governance files for public repository
