# dj-mle-feature-store

Reusable GitHub Action module to upload YAML feature-view configuration files into a Snowflake stage.

## Blueprint implementation

This repository follows a "super-linter style" reusable module model:

1. A central Python engine (`scripts/upload.py`) performs Snowflake `PUT` uploads.
2. `action.yml` exposes that engine as a reusable GitHub Action.
3. Consumer repositories import this module with `uses: newscorp-djcs/dj-mle-feature-store@v1`.

## Action definition

The action expects only these inputs from the consumer repo:

- `folder_path`
- `schema`
- `environment` (`nonprod`, `staging`, `prod`)

## Consumer usage example

```yaml
jobs:
  upload-features:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: newscorp-djcs/dj-mle-feature-store@v1
        with:
          folder_path: ./my-feature-definitions
          schema: NEWSROOM
          environment: nonprod
```

A full template is available in `.github/workflows/register-feature-views.yml`.

## Why this approach

- **Versioning**: teams can pin to `v1` and upgrade intentionally.
- **Security**: credentials are passed from consumer repo secrets.
- **Centralization**: update upload behavior in one place for all consumers.

## Central configuration required

The action resolves Snowflake target settings from centrally managed environment variables:

- Shared credentials:
  - `SNOWFLAKE_USER`
  - `SNOWFLAKE_PASSWORD`
- Environment-specific target values:
  - `SNOWFLAKE_ACCOUNT_NONPROD`, `SNOWFLAKE_DATABASE_NONPROD`, optional `SNOWFLAKE_STAGE_NONPROD`
  - `SNOWFLAKE_ACCOUNT_STAGING`, `SNOWFLAKE_DATABASE_STAGING`, optional `SNOWFLAKE_STAGE_STAGING`
  - `SNOWFLAKE_ACCOUNT_PROD`, `SNOWFLAKE_DATABASE_PROD`, optional `SNOWFLAKE_STAGE_PROD`

If `SNOWFLAKE_STAGE_<ENV>` is not set, it defaults to `MLOPS_FEATURE_STORE`.

## Local CLI usage

This repo is also installable as a Python package.

```bash
pip install .
upload-yaml --folder ./features --stage MY_DB.MY_SCHEMA.MY_STAGE --user <user> --password <password> --account <account>
```

You can also provide credentials via env vars:

- `SNOWFLAKE_USER`
- `SNOWFLAKE_PASSWORD`
- `SNOWFLAKE_ACCOUNT`

For CI parity, the action path uses `folder_path + schema + environment`, and resolves account/database/stage from environment variables.

## Release flow

This repository supports automated releases from the `VERSION` file.

1. Update `VERSION` with the new semantic version (`X.Y.Z`) in a PR.
2. Merge the PR into `main`.
3. Workflow `.github/workflows/release-from-version.yml` automatically:
  - creates/pushes immutable tag `vX.Y.Z` (if missing),
  - creates/updates the GitHub Release for that tag,
  - force-updates the floating major tag (`v1`, `v2`, etc.) to the new release commit.
