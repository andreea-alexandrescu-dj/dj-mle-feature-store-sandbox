import glob
import os
import sys

import snowflake.connector


def upload_yaml_files(
    user: str,
    password: str,
    account: str,
    stage: str,
    folder_path: str,
) -> None:
    if not os.path.isdir(folder_path):
        print(f"ERROR: Folder not found: {folder_path}", file=sys.stderr)
        sys.exit(1)

    files = glob.glob(f"{folder_path}/*.yml") + glob.glob(f"{folder_path}/*.yaml")
    if not files:
        print(f"ERROR: No YAML files found in {folder_path}", file=sys.stderr)
        sys.exit(1)

    ctx = snowflake.connector.connect(user=user, password=password, account=account)
    cs = ctx.cursor()

    try:
        for file in files:
            abs_path = os.path.abspath(file)
            command = f"PUT file://{abs_path} @{stage} OVERWRITE=TRUE AUTO_COMPRESS=FALSE"
            cs.execute(command)
            print(f"Uploaded {file}")
    finally:
        cs.close()
        ctx.close()
