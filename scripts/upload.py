import os
import sys
import json
from pathlib import Path
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization

from snow_uploader.engine import upload_yaml_files


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        print(f"ERROR: Missing environment variable '{name}'.", file=sys.stderr)
        sys.exit(1)
    return value


def env_or_value(value: str) -> str:
    return os.getenv(value, value).strip()


def load_targets() -> dict:
    root = Path(__file__).resolve().parent.parent
    config_path = root / "config" / "snowflake_targets.json"
    if not config_path.exists():
        print(f"ERROR: Missing configuration file: {config_path}", file=sys.stderr)
        sys.exit(1)

    with config_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def resolve_target(environment: str) -> tuple[str, str, str, str, str]:
    allowed = {"nonprod", "staging", "prod"}
    env_name = environment.strip().lower()
    if env_name not in allowed:
        print("ERROR: ENVIRONMENT must be one of: nonprod, staging, prod.", file=sys.stderr)
        sys.exit(1)

    targets = load_targets()
    if env_name not in targets:
        print(f"ERROR: Missing '{env_name}' configuration in snowflake_targets.json", file=sys.stderr)
        sys.exit(1)

    target = targets[env_name]
    account = env_or_value(target.get("account", ""))
    user = env_or_value(target.get("user", ""))
    database = env_or_value(target.get("database", ""))
    schema = env_or_value(target.get("schema", ""))
    stage = env_or_value(target.get("stage", "MLOPS_FEATURE_STORE")) or "MLOPS_FEATURE_STORE"

    if not account or not user or not database or not schema:
        print(
            "ERROR: Environment configuration must define account, user, database, and schema.",
            file=sys.stderr,
        )
        sys.exit(1)

    return account, user, database, schema, stage


def resolve_auth(target: dict) -> dict:
    private_key_value = env_or_value(target.get("private_key", ""))
    private_key_passphrase = env_or_value(target.get("private_key_passphrase", ""))
    password_value = env_or_value(target.get("password", ""))

    if private_key_value:
        private_key_pem = private_key_value.replace("\\n", "\n").encode("utf-8")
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
        return {"private_key": private_key_der}

    if password_value:
        return {"password": password_value}

    fallback_private_key = os.getenv("SNOWFLAKE_PRIVATE_KEY", "").strip()
    fallback_private_key_passphrase = os.getenv("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE", "").strip()
    fallback_password = os.getenv("SNOWFLAKE_PASSWORD", "").strip()

    if fallback_private_key:
        private_key_pem = fallback_private_key.replace("\\n", "\n").encode("utf-8")
        password_bytes = fallback_private_key_passphrase.encode("utf-8") if fallback_private_key_passphrase else None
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
        return {"private_key": private_key_der}

    if fallback_password:
        return {"password": fallback_password}

    print(
        "ERROR: Missing Snowflake auth. Configure password/private_key in config or env.",
        file=sys.stderr,
    )
    sys.exit(1)


def main() -> None:
    folder_path = os.getenv("FOLDER_PATH", "./features").strip() or "./features"
    environment = required_env("ENVIRONMENT")
    env_name = environment.strip().lower()

    targets = load_targets()
    if env_name not in targets:
        print(f"ERROR: Missing '{env_name}' configuration in snowflake_targets.json", file=sys.stderr)
        sys.exit(1)

    target = targets[env_name]

    account, user, database, schema, stage_name = resolve_target(environment)
    connection_options = resolve_auth(target)
    stage = f"{database}.{schema}.{stage_name}"
    procedure_name = env_or_value(target.get("registration_procedure", "")).strip()
    if not procedure_name:
        print("ERROR: Missing registration_procedure in environment configuration.", file=sys.stderr)
        sys.exit(1)
    procedure_call = f"CALL {database}.{schema}.{procedure_name}()"

    upload_yaml_files(
        user=user,
        account=account,
        stage=stage,
        folder_path=folder_path,
        connection_options=connection_options,
        post_upload_sql=procedure_call,
    )


if __name__ == "__main__":
    main()
