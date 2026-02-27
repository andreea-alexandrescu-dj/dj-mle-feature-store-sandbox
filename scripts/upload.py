import os
import sys
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization

from snow_uploader.engine import upload_yaml_files


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        print(f"ERROR: Missing environment variable '{name}'.", file=sys.stderr)
        sys.exit(1)
    return value


def normalize_environment(environment: str) -> str:
    allowed = {"nonprod", "stag", "prod"}
    env_name = environment.strip().lower()
    if env_name not in allowed:
        print("ERROR: ENVIRONMENT must be one of: nonprod, stag, prod.", file=sys.stderr)
        sys.exit(1)
    return env_name


def get_env_value(base_name: str, environment: str, default: str = "") -> str:
    suffix = environment.upper()
    env_specific = os.getenv(f"{base_name}_{suffix}", "").strip()
    if env_specific:
        return env_specific
    generic = os.getenv(base_name, "").strip()
    if generic:
        return generic
    return default.strip()


def resolve_target(environment: str) -> tuple[str, str, str]:
    account = get_env_value("SNOWFLAKE_ACCOUNT", environment)
    user = get_env_value("SNOWFLAKE_USER", environment)
    stage = get_env_value("SNOWFLAKE_STAGE", environment, "MLOPS_FEATURE_STORE")

    if not stage:
        stage = "MLOPS_FEATURE_STORE"

    if not account or not user:
        print(
            "ERROR: Missing Snowflake target settings. Provide SNOWFLAKE_ACCOUNT(_ENV) and SNOWFLAKE_USER(_ENV).",
            file=sys.stderr,
        )
        sys.exit(1)

    return account, user, stage


def resolve_auth(environment: str) -> dict:
    private_key_value = get_env_value("SNOWFLAKE_PRIVATE_KEY", environment)
    private_key_passphrase = get_env_value("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE", environment)
    password_value = get_env_value("SNOWFLAKE_PASSWORD", environment)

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

    print(
        "ERROR: Missing Snowflake auth. Provide SNOWFLAKE_PRIVATE_KEY(_ENV) or SNOWFLAKE_PASSWORD(_ENV).",
        file=sys.stderr,
    )
    sys.exit(1)


def main() -> None:
    folder_path = os.getenv("FOLDER_PATH", "./features").strip() or "./features"
    environment = normalize_environment(required_env("ENVIRONMENT"))

    account, user, stage = resolve_target(environment)
    connection_options = resolve_auth(environment)
    procedure_name = get_env_value("SNOWFLAKE_REGISTRATION_PROCEDURE", environment, "MLOPS_FEATURE_STORE_STAGE")
    procedure_call = f"CALL {procedure_name}()"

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
