# repository-guidelines

[![ci](https://github.com/samhughes-fea/repository-guidelines/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/samhughes-fea/repository-guidelines/actions/workflows/ci.yml)
[![checks](https://github.com/samhughes-fea/repository-guidelines/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/samhughes-fea/repository-guidelines/actions/workflows/checks.yml)
[![self-check](https://github.com/samhughes-fea/repository-guidelines/actions/workflows/self-check.yml/badge.svg?branch=main)](https://github.com/samhughes-fea/repository-guidelines/actions/workflows/self-check.yml)
[![standard](https://img.shields.io/github/v/tag/samhughes-fea/repository-guidelines?filter=standard-v*&label=standard&sort=semver)](CHANGELOG.md)
[![licence](https://img.shields.io/github/license/samhughes-fea/repository-guidelines?label=licence)](LICENSE)

This repository makes engineering judgement executable, versioned and measurable: it
defines convention domains (each an instrument for one dimension of code health), the
contracts every finding and policy must satisfy, the machinery that detects and audits
against them, and the tooling that lets another repository adopt a tested set of them
by pinning one manifest. To adopt it, start at [`adopters/`](adopters/README.md).

## Where to start

| You want to | Read |
|---|---|
| Work in one of the tool repositories (how issues, commits, pull requests, tests, docs and releases are done) | [`standards/`](standards/README.md), starting with [principles](standards/principles.md) and [repo-types](standards/repo-types.md) |
| Set up a new repository (settings, permissions, secrets, sync, first release) | [new-repository](standards/new-repository.md), a checklist in order |
| Know why a rule is what it is | [`decisions/`](decisions/README.md) |
| Run the documentation audit in your repository | [`adopters/`](adopters/README.md), then the [documentation convention](conventions/documentation/spec.md) |
| Change this repository | [AGENTS.md](AGENTS.md): its rules and the checks to run |
| See where the framework is going | [ROADMAP.md](ROADMAP.md), [CHARTER.md](CHARTER.md) (scope) and [BACKLOG.md](BACKLOG.md) (not built on purpose) |

## What is here

| Path | Holds |
|---|---|
| `standards/`, `decisions/` | The development standard every repository follows, and the decisions behind it |
| `sync/`, `shared/`, `repos.yml`, `scripts/` | The files the sync writes into each tool repository, and the values it uses ([SYNC.md](SYNC.md)) |
| `.github/workflows/reusable-*.yml` | The shared workflows tool repositories call, pinned by commit |
| `framework/` | The contracts: finding, policy, provenance, scorecard and context-bundle schemas, their validators and the rule checks |
| `conventions/`, `machinery/` | Each convention's rules, and the detectors and judges that check them (today: documentation, on a Python code graph) |
| `manifest/` | The tested sets of component versions a consumer pins |
| `generator/`, `adopters/` | The tool and templates that set a consumer up |
| `findings/` | What the framework found when run on this repository, and how each finding was triaged |

[START_HERE.md](START_HERE.md) is the original build brief for the framework, kept
word for word; it is a record of what was asked for, not a guide to the repository
as it is.
