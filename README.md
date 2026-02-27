# dj-mle-feature-store
Repository for MLE implementation of the Feature Store

## Reusable GitHub Action

This repository exposes a reusable GitHub Action that uploads feature view YAML files from a project repository path into a Snowflake stage.

### Action usage

```yaml
- name: Register feature views
	uses: newscorp-djcs/dj-mle-feature-store@v1
	with:
		local_feature_store_path: feature_views/
		schema_owner: NEWSROOM
		stage_name: MLOPS_FEATURE_STORE
	env:
		SNOWFLAKE_ACCOUNT: ${{ secrets.SNOWFLAKE_ACCOUNT }}
		SNOWFLAKE_USER: ${{ secrets.SNOWFLAKE_USER }}
		SNOWFLAKE_PRIVATE_KEY: ${{ secrets.SNOWFLAKE_PRIVATE_KEY }}
		SNOWFLAKE_PRIVATE_KEY_PASSPHRASE: ${{ secrets.SNOWFLAKE_PRIVATE_KEY_PASSPHRASE }}
		SNOWFLAKE_ROLE: ${{ secrets.SNOWFLAKE_ROLE }}
		SNOWFLAKE_WAREHOUSE: ${{ secrets.SNOWFLAKE_WAREHOUSE }}
		SNOWFLAKE_DATABASE: ${{ secrets.SNOWFLAKE_DATABASE }}
```

It also supports your original env-driven style:

```yaml
- name: Register feature views
	uses: newscorp-djcs/dj-mle-feature-store@v1
	env:
		LOCAL_FEATURE_STORE_PATH: feature_views/
		SCHEMA_OWNER: NEWSROOM
		SNOWFLAKE_ACCOUNT: ${{ secrets.SNOWFLAKE_ACCOUNT }}
		SNOWFLAKE_USER: ${{ secrets.SNOWFLAKE_USER }}
		SNOWFLAKE_PASSWORD: ${{ secrets.SNOWFLAKE_PASSWORD }}
		SNOWFLAKE_DATABASE: ${{ secrets.SNOWFLAKE_DATABASE }}
```

### Inputs

- `local_feature_store_path` (optional if `LOCAL_FEATURE_STORE_PATH` is set): local folder containing YAML files.
- `schema_owner` (optional if `SCHEMA_OWNER` is set): schema name used with `SNOWFLAKE_DATABASE` + `stage_name`.
- `stage_name` (optional): defaults to `MLOPS_FEATURE_STORE`.
- `stage_fqn` (optional): full stage name (`DATABASE.SCHEMA.STAGE`), overrides `schema_owner/stage_name`.
- `recursive` (optional): defaults to `true`.

### Required environment variables

- `SNOWFLAKE_ACCOUNT`
- `SNOWFLAKE_USER`
- `SNOWFLAKE_DATABASE` (required unless `stage_fqn` is provided)
- One authentication method:
	- `SNOWFLAKE_PASSWORD`, or
	- `SNOWFLAKE_PRIVATE_KEY` (+ optional `SNOWFLAKE_PRIVATE_KEY_PASSPHRASE`)

Optional:

- `SNOWFLAKE_ROLE`
- `SNOWFLAKE_WAREHOUSE`

### What the action does

- Finds `*.yaml` and `*.yml` files under the configured folder.
- Connects to Snowflake.
- Uploads each file to the stage via `PUT` with `OVERWRITE=TRUE` and `AUTO_COMPRESS=FALSE`.
- Preserves local subfolder structure under the stage path.

### Release process

After validating changes:

1. Merge to your default branch.
2. Create a release tag, for example `v1.0.0`.
3. Move/create major tag `v1` pointing to the release commit.

Consumers can then pin to `uses: newscorp-djcs/dj-mle-feature-store@v1`.

### Consumer workflow template

A complete copy/paste workflow template is available at `.github/workflows/register-feature-views.yml` in this repository.
