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
- `environment` (`nonprod`, `stag`, `prod`)

## Consumer usage example

```yaml
jobs:
  upload-features:
    environment: nonprod
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: newscorp-djcs/dj-mle-feature-store@v1
        with:
          folder_path: ./my-feature-definitions
          environment: nonprod
```

A full template is available in `.github/workflows/register-feature-views.yml`.

## Why this approach

- **Versioning**: teams can pin to `v1` and upgrade intentionally.
- **Security**: consumer repos do not pass account/user/db/schema values.
- **Centralization**: update upload behavior in one place for all consumers.

## GitHub Environments configuration

Configure variables and secrets directly in:

- GitHub -> Repository -> Settings -> Environments -> `<environment>`

Use `nonprod`, `stag`, and `prod` environments.

Required per environment (either generic or suffixed form):

- `SNOWFLAKE_ACCOUNT` or `SNOWFLAKE_ACCOUNT_<ENV>`
- `SNOWFLAKE_USER` or `SNOWFLAKE_USER_<ENV>`
- `SNOWFLAKE_STAGE` or `SNOWFLAKE_STAGE_<ENV>` (defaults to `MLOPS_FEATURE_STORE`)
- `SNOWFLAKE_PRIVATE_KEY` / `SNOWFLAKE_PRIVATE_KEY_<ENV>` **or**
- `SNOWFLAKE_PASSWORD` / `SNOWFLAKE_PASSWORD_<ENV>`

Optional:

- `SNOWFLAKE_PRIVATE_KEY_PASSPHRASE` or `SNOWFLAKE_PRIVATE_KEY_PASSPHRASE_<ENV>`
- `SNOWFLAKE_REGISTRATION_PROCEDURE` or `SNOWFLAKE_REGISTRATION_PROCEDURE_<ENV>`

Default registration procedure is `MLOPS_FEATURE_STORE_STAGE`.

Schema is not passed as action input and is expected to be defined in each YAML file.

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

For CI parity, the action path uses `folder_path + environment`, and resolves account/user/stage/auth from GitHub Environment variables/secrets.

After all YAML files are uploaded, the action automatically executes the configured procedure:

- `CALL <registration_procedure>()`

Default procedure name is `MLOPS_FEATURE_STORE_STAGE`.

Note: GitHub composite actions run in the caller repository context. If configuration values are represented by environment-variable names, those variables must still exist in the runtime context (for example, org-level secrets/variables available to caller repos).

## Release flow

This repository supports automated releases from the `VERSION` file.

1. Update `VERSION` with the new semantic version (`X.Y.Z`) in a PR.
2. Merge the PR into `main`.
3. Workflow `.github/workflows/release-from-version.yml` automatically:
  - creates/pushes immutable tag `vX.Y.Z` (if missing),
  - creates/updates the GitHub Release for that tag,
  - force-updates the floating major tag (`v1`, `v2`, etc.) to the new release commit.
