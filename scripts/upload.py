import os
import sys

from snow_uploader.engine import upload_yaml_files


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        print(f"ERROR: Missing environment variable '{name}'.", file=sys.stderr)
        sys.exit(1)
    return value


def resolve_target(environment: str) -> tuple[str, str, str]:
    allowed = {"nonprod", "staging", "prod"}
    env_name = environment.strip().lower()
    if env_name not in allowed:
        print("ERROR: ENVIRONMENT must be one of: nonprod, staging, prod.", file=sys.stderr)
        sys.exit(1)

    suffix = env_name.upper()
    account = required_env(f"SNOWFLAKE_ACCOUNT_{suffix}")
    database = required_env(f"SNOWFLAKE_DATABASE_{suffix}")
    stage = os.getenv(f"SNOWFLAKE_STAGE_{suffix}", "MLOPS_FEATURE_STORE").strip() or "MLOPS_FEATURE_STORE"
    return account, database, stage


def main() -> None:
    user = required_env("SNOWFLAKE_USER")
    password = required_env("SNOWFLAKE_PASSWORD")
    folder_path = os.getenv("FOLDER_PATH", "./features").strip() or "./features"
    schema = required_env("SCHEMA")
    environment = required_env("ENVIRONMENT")

    account, database, stage_name = resolve_target(environment)
    stage = f"{database}.{schema}.{stage_name}"

    upload_yaml_files(
        user=user,
        password=password,
        account=account,
        stage=stage,
        folder_path=folder_path,
    )


if __name__ == "__main__":
    main()
