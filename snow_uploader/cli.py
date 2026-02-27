import argparse
import os
import sys

from .engine import upload_yaml_files


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload YAML files to a Snowflake stage")
    parser.add_argument("--folder", required=True, help="Folder containing YAML files")
    parser.add_argument("--stage", required=True, help="Target Snowflake stage")
    parser.add_argument("--user", default=os.getenv("SNOWFLAKE_USER", ""), help="Snowflake user")
    parser.add_argument("--password", default=os.getenv("SNOWFLAKE_PASSWORD", ""), help="Snowflake password")
    parser.add_argument("--account", default=os.getenv("SNOWFLAKE_ACCOUNT", ""), help="Snowflake account")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not args.user or not args.password or not args.account:
        print(
            "ERROR: Provide --user, --password, --account (or set SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, SNOWFLAKE_ACCOUNT).",
            file=sys.stderr,
        )
        sys.exit(1)

    upload_yaml_files(
        user=args.user,
        account=args.account,
        stage=args.stage,
        folder_path=args.folder,
        connection_options={"password": args.password},
    )


if __name__ == "__main__":
    main()
