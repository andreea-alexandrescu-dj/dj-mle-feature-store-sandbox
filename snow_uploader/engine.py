import glob
import os
import sys
from typing import Any

import snowflake.connector


def upload_yaml_files(
    user: str,
    account: str,
    stage: str,
    folder_path: str,
    connection_options: dict[str, Any] | None = None,
    post_upload_sql: str | None = None,
) -> None:
    if not os.path.isdir(folder_path):
        print(f"ERROR: Folder not found: {folder_path}", file=sys.stderr)
        sys.exit(1)

    files = glob.glob(f"{folder_path}/*.yml") + glob.glob(f"{folder_path}/*.yaml")
    if not files:
        print(f"ERROR: No YAML files found in {folder_path}", file=sys.stderr)
        sys.exit(1)

    connect_args: dict[str, Any] = {
        "user": user,
        "account": account,
    }
    if connection_options:
        connect_args.update(connection_options)

    ctx = snowflake.connector.connect(**connect_args)
    cs = ctx.cursor()

    try:
        for file in files:
            abs_path = os.path.abspath(file)
            command = f"PUT file://{abs_path} @{stage} OVERWRITE=TRUE AUTO_COMPRESS=FALSE"
            cs.execute(command)
            print(f"Uploaded {file}")

        if post_upload_sql:
            cs.execute(post_upload_sql)
            print(f"Executed post-upload SQL: {post_upload_sql}")
    finally:
        cs.close()
        ctx.close()
