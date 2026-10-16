import os
import sqlite3
import hashlib
import secrets
import hmac
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple, Any

# Locate the SQLite database used by the application backend
CURRENT_MODULE_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
DATABASE_FILE_PATH = os.path.join(CURRENT_MODULE_DIRECTORY, "intelligence_records.db")

# Default Master Recovery PIN for the project creator
DEFAULT_MASTER_RECOVERY_PIN = os.getenv("APP_RECOVERY_PIN", "creator-recovery-2026")


def get_database_connection():
    # Establishes a connection to the SQLite database
    connection = sqlite3.connect(DATABASE_FILE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def hash_plain_password(plain_password_string: str, salt_string: Optional[str] = None) -> Tuple[str, str]:
    # Generates a secure salted SHA-256 hash for a given password
    if salt_string is None or len(salt_string) == 0:
        salt_string = secrets.token_hex(16)

    salted_input = salt_string + plain_password_string
    hashed_password_string = hashlib.sha256(salted_input.encode("utf-8")).hexdigest()
    return hashed_password_string, salt_string


def verify_password_matches(plain_password_string: str, stored_hash_string: str, stored_salt_string: str) -> bool:
    # Verifies if the supplied password matches the stored salted hash using constant time comparison
    calculated_hash, _ = hash_plain_password(plain_password_string, stored_salt_string)
    is_matching = hmac.compare_digest(calculated_hash, stored_hash_string)
    return is_matching


def initialize_authentication_tables():
    # Creates the authentication tables in SQLite if they do not already exist
    connection = get_database_connection()
    cursor = connection.cursor()

    # 1. Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 2. Active sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_auth_sessions (
            session_token TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL
        )
    """)

    # 3. Master recovery configuration table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_auth_config (
            config_key TEXT PRIMARY KEY,
            config_value TEXT NOT NULL
        )
    """)

    connection.commit()

    # Check if default accounts exist. If not, seed them into the database
    cursor.execute("SELECT COUNT(*) AS total_count FROM app_users")
    count_row = cursor.fetchone()
    total_users_count = count_row["total_count"] if count_row else 0

    if total_users_count == 0:
        current_timestamp = datetime.now().isoformat()

        # Seed admin1 account
        admin1_hash, admin1_salt = hash_plain_password("admin1")
        cursor.execute(
            """
            INSERT INTO app_users (username, password_hash, salt, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("admin1", admin1_hash, admin1_salt, current_timestamp, current_timestamp)
        )

        # Seed admin2 account
        admin2_hash, admin2_salt = hash_plain_password("admin2")
        cursor.execute(
            """
            INSERT INTO app_users (username, password_hash, salt, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("admin2", admin2_hash, admin2_salt, current_timestamp, current_timestamp)
        )

        # Seed recovery PIN configuration
        cursor.execute(
            """
            INSERT OR REPLACE INTO app_auth_config (config_key, config_value)
            VALUES (?, ?)
            """,
            ("master_recovery_pin", DEFAULT_MASTER_RECOVERY_PIN)
        )

        connection.commit()

    connection.close()


def authenticate_user_credentials(username_input: str, password_input: str) -> Optional[str]:
    # Validates username and password. Returns a new session token on success, or None on failure.
    clean_username = username_input.strip()
    clean_password = password_input.strip()

    if len(clean_username) == 0 or len(clean_password) == 0:
        return None

    connection = get_database_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT username, password_hash, salt FROM app_users WHERE username = ?",
        (clean_username,)
    )
    user_record = cursor.fetchone()

    if user_record is None:
        connection.close()
        return None

    stored_password_hash = user_record["password_hash"]
    stored_salt = user_record["salt"]

    is_valid = verify_password_matches(clean_password, stored_password_hash, stored_salt)
    if not is_valid:
        connection.close()
        return None

    # Generate a cryptographically secure random session token
    new_session_token = secrets.token_hex(32)
    created_at_string = datetime.now().isoformat()
    # Sessions remain active for 7 days
    expires_at_string = (datetime.now() + timedelta(days=7)).isoformat()

    cursor.execute(
        """
        INSERT INTO app_auth_sessions (session_token, username, created_at, expires_at)
        VALUES (?, ?, ?, ?)
        """,
        (new_session_token, clean_username, created_at_string, expires_at_string)
    )
    connection.commit()
    connection.close()

    return new_session_token


def validate_session_token_string(session_token_string: str) -> Optional[str]:
    # Checks if a session token is valid and not expired. Returns the username if valid.
    clean_token = session_token_string.strip()
    if len(clean_token) == 0:
        return None

    connection = get_database_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT username, expires_at FROM app_auth_sessions WHERE session_token = ?",
        (clean_token,)
    )
    session_record = cursor.fetchone()

    if session_record is None:
        connection.close()
        return None

    expires_at_string = session_record["expires_at"]
    try:
        expires_at_datetime = datetime.fromisoformat(expires_at_string)
        if datetime.now() > expires_at_datetime:
            # Token is expired, clean it up
            cursor.execute("DELETE FROM app_auth_sessions WHERE session_token = ?", (clean_token,))
            connection.commit()
            connection.close()
            return None
    except Exception:
        connection.close()
        return None

    username = session_record["username"]
    connection.close()
    return username


def revoke_session_token_string(session_token_string: str) -> bool:
    # Deletes the session token from SQLite upon user logout
    clean_token = session_token_string.strip()
    if len(clean_token) == 0:
        return False

    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM app_auth_sessions WHERE session_token = ?", (clean_token,))
    connection.commit()
    connection.close()
    return True


def get_stored_master_recovery_pin() -> str:
    # Returns the active master recovery pin from database or environment
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT config_value FROM app_auth_config WHERE config_key = 'master_recovery_pin'")
    config_row = cursor.fetchone()
    connection.close()

    if config_row and config_row["config_value"]:
        return config_row["config_value"].strip()

    return DEFAULT_MASTER_RECOVERY_PIN.strip()


def verify_master_recovery_pin(recovery_pin_attempt: str) -> bool:
    # Checks if the provided recovery pin matches the stored recovery secret
    clean_attempt = recovery_pin_attempt.strip()
    if len(clean_attempt) == 0:
        return False

    stored_pin = get_stored_master_recovery_pin()
    return hmac.compare_digest(clean_attempt, stored_pin)


def list_all_system_usernames_for_recovery(recovery_pin_attempt: str) -> Optional[List[str]]:
    # Safe recovery: reveals configured usernames only when the creator provides the valid recovery PIN
    is_authorized = verify_master_recovery_pin(recovery_pin_attempt)
    if not is_authorized:
        return None

    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT username FROM app_users ORDER BY username ASC")
    rows = cursor.fetchall()
    connection.close()

    usernames_list = []
    for row in rows:
        usernames_list.append(row["username"])

    return usernames_list


def reset_user_password_with_recovery_pin(
    recovery_pin_attempt: str,
    target_username_string: str,
    new_password_string: str
) -> bool:
    # Resets the password for a specific user after verifying the creator recovery PIN
    is_authorized = verify_master_recovery_pin(recovery_pin_attempt)
    if not is_authorized:
        return False

    clean_username = target_username_string.strip()
    clean_new_password = new_password_string.strip()

    if len(clean_username) == 0 or len(clean_new_password) == 0:
        return False

    connection = get_database_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT username FROM app_users WHERE username = ?", (clean_username,))
    existing_user = cursor.fetchone()

    current_timestamp = datetime.now().isoformat()
    new_password_hash, new_salt = hash_plain_password(clean_new_password)

    if existing_user is None:
        # If the user doesn't exist yet, create it
        cursor.execute(
            """
            INSERT INTO app_users (username, password_hash, salt, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (clean_username, new_password_hash, new_salt, current_timestamp, current_timestamp)
        )
    else:
        # Update existing user's password
        cursor.execute(
            """
            UPDATE app_users
            SET password_hash = ?, salt = ?, updated_at = ?
            WHERE username = ?
            """,
            (new_password_hash, new_salt, current_timestamp, clean_username)
        )

    # Invalidate existing active sessions for this user so they must log in with the new password
    cursor.execute("DELETE FROM app_auth_sessions WHERE username = ?", (clean_username,))

    connection.commit()
    connection.close()
    return True
