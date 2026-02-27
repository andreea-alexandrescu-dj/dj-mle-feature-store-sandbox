import os
import sys

from snow_uploader.engine import upload_yaml_files


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        print(f"ERROR: Missing environment variable '{name}'.", file=sys.stderr)
        sys.exit(1)
    return value


def main() -> None:
    user = required_env("SNOWFLAKE_USER")
    password = required_env("SNOWFLAKE_PASSWORD")
    account = required_env("SNOWFLAKE_ACCOUNT")
    stage = required_env("SNOWFLAKE_STAGE")
    folder_path = os.getenv("FOLDER_PATH", "./features").strip() or "./features"

    upload_yaml_files(
        user=user,
        password=password,
        account=account,
        stage=stage,
        folder_path=folder_path,
    )


if __name__ == "__main__":
    main()
