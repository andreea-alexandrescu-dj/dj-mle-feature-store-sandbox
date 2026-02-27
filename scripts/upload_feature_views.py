import os
import sys
from pathlib import Path

import snowflake.connector
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend


def get_value(input_key: str, env_key: str, default: str = "") -> str:
    value = os.getenv(input_key, "").strip()
    if value:
        return value
    return os.getenv(env_key, default).strip()


def parse_bool(value: str, default: bool = True) -> bool:
    if not value:
        return default
    return value.lower() in {"1", "true", "yes", "y", "on"}


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def build_stage_fqn(schema_owner: str, stage_name: str, stage_fqn: str, database: str) -> str:
    if stage_fqn:
        return stage_fqn

    if not schema_owner:
        fail("Missing schema owner. Set input 'schema_owner' or env 'SCHEMA_OWNER'.")

    if not database:
        fail("Missing database. Set env 'SNOWFLAKE_DATABASE' when stage_fqn is not provided.")

    if not stage_name:
        fail("Missing stage name. Set input 'stage_name'.")

    return f"{database}.{schema_owner}.{stage_name}"


def discover_yaml_files(base_dir: Path, recursive: bool) -> list[Path]:
    if recursive:
        candidates = list(base_dir.rglob("*.yaml")) + list(base_dir.rglob("*.yml"))
    else:
        candidates = list(base_dir.glob("*.yaml")) + list(base_dir.glob("*.yml"))

    return sorted([path for path in candidates if path.is_file()])


def get_connection():
    account = os.getenv("SNOWFLAKE_ACCOUNT", "").strip()
    user = os.getenv("SNOWFLAKE_USER", "").strip()
    password = os.getenv("SNOWFLAKE_PASSWORD", "").strip()
    role = os.getenv("SNOWFLAKE_ROLE", "").strip()
    warehouse = os.getenv("SNOWFLAKE_WAREHOUSE", "").strip()

    if not account:
        fail("Missing env 'SNOWFLAKE_ACCOUNT'.")
    if not user:
        fail("Missing env 'SNOWFLAKE_USER'.")

    connection_args = {
        "account": account,
        "user": user,
    }

    if role:
        connection_args["role"] = role
    if warehouse:
        connection_args["warehouse"] = warehouse

    private_key_raw = os.getenv("SNOWFLAKE_PRIVATE_KEY", "").strip()
    private_key_passphrase = os.getenv("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE", "").strip()

    if private_key_raw:
        private_key_pem = private_key_raw.replace("\\n", "\n").encode("utf-8")
        password_bytes = private_key_passphrase.encode("utf-8") if private_key_passphrase else None
        private_key = serialization.load_pem_private_key(
            private_key_pem,
            password=password_bytes,
            backend=default_backend(),
        )
        private_key_der = private_key.private_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        connection_args["private_key"] = private_key_der
    elif password:
        connection_args["password"] = password
    else:
        fail("Provide either env 'SNOWFLAKE_PASSWORD' or 'SNOWFLAKE_PRIVATE_KEY'.")

    return snowflake.connector.connect(**connection_args)


def main() -> None:
    local_path = get_value("INPUT_LOCAL_FEATURE_STORE_PATH", "LOCAL_FEATURE_STORE_PATH")
    schema_owner = get_value("INPUT_SCHEMA_OWNER", "SCHEMA_OWNER")
    stage_name = get_value("INPUT_STAGE_NAME", "STAGE_NAME", "MLOPS_FEATURE_STORE")
    stage_fqn_input = get_value("INPUT_STAGE_FQN", "STAGE_FQN")
    recursive = parse_bool(get_value("INPUT_RECURSIVE", "RECURSIVE", "true"), default=True)

    if not local_path:
        fail("Missing local path. Set input 'local_feature_store_path' or env 'LOCAL_FEATURE_STORE_PATH'.")

    base_dir = Path(local_path).resolve()
    if not base_dir.exists() or not base_dir.is_dir():
        fail(f"Path does not exist or is not a directory: {base_dir}")

    yaml_files = discover_yaml_files(base_dir, recursive)
    if not yaml_files:
        fail(f"No YAML files found under: {base_dir}")

    database = os.getenv("SNOWFLAKE_DATABASE", "").strip()
    stage_fqn = build_stage_fqn(
        schema_owner=schema_owner,
        stage_name=stage_name,
        stage_fqn=stage_fqn_input,
        database=database,
    )

    print(f"Discovered {len(yaml_files)} YAML file(s) in {base_dir}")
    print(f"Target stage: @{stage_fqn}")

    connection = get_connection()
    uploaded_count = 0

    try:
        with connection.cursor() as cursor:
            for file_path in yaml_files:
                relative_file = file_path.relative_to(base_dir)
                relative_parent = relative_file.parent.as_posix()
                stage_target = f"@{stage_fqn}"
                if relative_parent and relative_parent != ".":
                    stage_target = f"{stage_target}/{relative_parent}"

                file_uri = file_path.as_posix().replace("'", "''")
                query = f"PUT 'file://{file_uri}' {stage_target} AUTO_COMPRESS=FALSE OVERWRITE=TRUE"
                print(f"Uploading {relative_file.as_posix()} -> {stage_target}")
                cursor.execute(query)
                uploaded_count += 1

    finally:
        connection.close()

    print(f"Upload complete. Uploaded {uploaded_count} file(s).")


if __name__ == "__main__":
    main()
