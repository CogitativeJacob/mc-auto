import psycopg2
import hashlib
import os
import secrets
from jinja2 import Environment, FileSystemLoader
import dotenv
from datetime import datetime, timezone
import pytz
import logging
logger = logging.getLogger(__name__)

# Need a loadbalancer so if one is down this can still work lol
def connect_to_db():
    try:
        conn = psycopg2.connect(
            host=os.getenv('db_host'),
            database=os.getenv('db_name'),
            user=os.getenv('db_user'),
            password=os.getenv('db_password'),
            port=os.getenv('db_port'),
        )
        return conn
    except Exception as e:
        logger.error(f"Could not connect to DB: {e}")


def get_user_from_token(auth_token: str) -> tuple[int, bool]:
    select_hash_query = """
SELECT user_id
FROM AuthTokens
WHERE token_hash = %s
"""
    user_id = 0

    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        # rehash the auth token using bytes from hex
        # since we passed the raw token as hex to the user
        computed_hash = hashlib.sha256(bytes.fromhex(auth_token)).hexdigest()

        # compare with db
        cursor.execute(select_hash_query, (computed_hash,))
        result = cursor.fetchone()
        if result:
            # logger.debug(result[0])
            user_id = result[0]
            verified = verify_auth_token(user_id, auth_token)
            if verified:
                return user_id, True
            else:
                logger.warning(f"User {user_id} exists, but has no valid auth token")
                return user_id, False
        else:
            raise Exception("Could not find user from auth token")
    except Exception as e:
        logger.error(f"Error finding user: {e}")
        return 0, False
    finally:
        cursor.close()
        conn.close()


def check_if_user_in_db(email) -> int:
    query = """
SELECT * FROM USERS
WHERE email = %s
"""
    user_id = 0

    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute(query, (email,))
        result = cursor.fetchone()
        if result:
            logger.info(f"Found user: {result[0]}")
            user_id = result[0]
        conn.commit()
    except Exception as e:
        logger.error(f"Error finding user: {e}")
        return None
    finally:
        cursor.close()
        conn.close()
    return user_id


def initialize_db():
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        with open("./db_scripts/initialize_db.sql") as init:
            query = init.read()
            # Have to loop over each statement because execute can only do
            # one at at time
            for statement in query.strip().split(";"):
                if statement.strip():
                    cursor.execute(statement)
        # For DDL scripts, you have to commit at the end
        conn.commit()
    except Exception as e:
        logger.error(f"Error occurred initializing DB: {e}")
    finally:
        cursor.close()
        conn.close()


def check_db_details():
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        query = """
SELECT table_name
FROM information_schema.tables
WHERE table_schema='public';
"""
        cursor.execute(query)
        results = cursor.fetchall()
        logger.info("Tables in DB:")
        for row in results:
            logger.info(row[0])
    except Exception as e:
        logger.error(f"Error checking DB details: {e}")
    finally:
        cursor.close()
        conn.close()


def create_user(username, email) -> int:
    """
    Creates user or returns userid if user already exists.
    """

    user_id = check_if_user_in_db(email)

    if user_id == 0:
        logger.info("User not found")
        # Literally just username and email, which we'll fetch via google auth
        query = """
INSERT INTO USERS (username, email)
VALUES (%s, %s)
RETURNING user_id
"""
        conn = connect_to_db()
        cursor = conn.cursor()
        try:
            values_tuple = (username, email)
            cursor.execute(query, values_tuple)
            result = cursor.fetchone()
            if result:
                logger.info(f"Returned user_id: {result[0]}")
                user_id = result[0]
            conn.commit()
        except Exception as e:
            logger.error(f"Error creating user: {e}")
        finally:
            cursor.close()
            conn.close()
    return user_id


def create_server_for_user(
    user_id: int, 
    cpu_resource: str, 
    ram_resource: str, 
    initial_modpack: str,
    mod_link: str,
    difficulty: str,
    gamemode: str,
    initial_motd: str
) -> int:
    insert_query = """
INSERT INTO SERVERS (
user_id, name, status,
cpu_resource, ram_resource, initial_modpack, mod_link,
difficulty, gamemode, initial_motd)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
RETURNING server_id
"""
    values_tuple = (
        user_id,
        f"us{user_id}-mc-10000",
        "running",
        cpu_resource,
        ram_resource,
        initial_modpack,
        mod_link,
        difficulty,
        gamemode,
        initial_motd
    )
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute(insert_query, values_tuple)
        result = cursor.fetchone()
        if result:
            logger.info(f"Returning server_id: {result[0]}")
            server_id = result[0]
        conn.commit()
    except Exception as e:
        logger.error(f"Error creating server: {e}")
        cursor.close()
        conn.close()
        return 0

    update_query = """
UPDATE SERVERS
SET name = %s
where server_id = %s
RETURNING server_id
"""

    values_tuple = (f"us{user_id}-mc{server_id}", server_id)

    try:
        cursor.execute(update_query, values_tuple)
        result = cursor.fetchone()
        if result:
            logger.info(f"Updated server: {result[0]}")
        conn.commit()
    except Exception as e:
        logger.error(f"Error updating server: {e}")
    finally:
        cursor.close()
        conn.close()

    return server_id


def generate_secure_token():
    raw = os.urandom(32)
    raw_token = raw.hex()
    token_hash = hashlib.sha256(raw).hexdigest()
    return raw_token, token_hash


def create_auth_token(user_id) -> str:
    raw_token, token_hash = generate_secure_token()

    env = Environment(loader=FileSystemLoader("./minecraftautomatorapi/db_scripts"))
    template = env.get_template("create_authtoken.sql.j2")
    rendered_query = template.render(
        user_id=user_id,
        token_hash=token_hash,
    )

    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute(rendered_query)
        conn.commit()
        return raw_token  # show to user once
    except Exception as e:
        logger.error(f"Error creating auth token: {e}")
        return None
    finally:
        cursor.close()
        conn.close()


def verify_auth_token(user_id: int, token: str) -> bool:
    conn = connect_to_db()
    cursor = conn.cursor()
    logger.info(f"Verifying auth token for user: {user_id}")
    try:
        # Clean up expired tokens
        cursor.execute(
            """
            DELETE FROM AuthTokens
            WHERE user_id = %s AND expiration_date < NOW()
        """,
            (user_id,),
        )
        conn.commit()

        # Fetch all valid tokens for the user
        cursor.execute(
            """
            SELECT token_hash
            FROM AuthTokens
            WHERE user_id = %s
        """,
            (user_id,),
        )
        rows = cursor.fetchall()

        
        token_hash = hashlib.sha256(bytes.fromhex(token)).hexdigest()
        for row in rows:
            hash = row[0]
            if secrets.compare_digest(hash, token_hash):
                return True

        # No matching token found
        return False

    except Exception as e:
        logger.error(f"Error verifying token: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def can_create_server(user_id) -> bool:
    select_query = """
SELECT COUNT(*) as count FROM SERVERS
WHERE user_id = %s
"""
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute(select_query, (user_id,))
        count = cursor.fetchone()[0]
        return count < 3
    except Exception as e:
        logger.error(f"Error checking for user server creation ability: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def delete_server_from_db(user_id: int, server_id: int) -> bool:
    delete_query = """
DELETE
FROM SERVERS
WHERE user_id = %s and server_id = %s
"""
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute(delete_query, (user_id, server_id))
        conn.commit()
    except Exception as e:
        logger.error(f"Error deleting server {server_id} for user {user_id} from DB: {e}")
        return False
    finally:
        cursor.close()
        conn.close()
    return True


def get_servers_for_user(user_id: int) -> list[tuple]:
    select_query = """
SELECT * FROM SERVERS
WHERE user_id = %s
"""
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute(select_query, (user_id,))
        server_list = cursor.fetchall()
        return server_list
    except Exception as e:
        logger.error(f"Error fetching server list: {e}")
        return None
    finally:
        cursor.close()
        conn.close()


def get_server_details(server_id: int, user_id: int) -> dict:
    select_query = """
SELECT * FROM SERVERS
WHERE user_id = %s and server_id = %s
"""
    conn = connect_to_db()
    cursor = conn.cursor()
    try:
        cursor.execute(select_query, (user_id, server_id))
        server_list = cursor.fetchone()
        if not server_list:
            return None
        return format_server_details(server_list)
    except Exception as e:
        logger.error(f"Error fetching server details: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

def format_server_details(details: tuple) -> dict:
    created_at = details[-1]
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    localtz_string = created_at.astimezone(pytz.timezone("America/Chicago"))
    formatted_date = datetime.strftime(localtz_string, "%m/%d/%Y, %H:%M")
    server_details = {
        "ServerID": details[0],
        "UserID": details[1],
        "ReleaseName": details[2],
        "Status": details[3],
        "CPU": details[4],
        "Memory": details[5],
        "Type": details[6],
        "CreatedAt": formatted_date,
        "MinecraftDNS": f"{details[2]}.ungabunga.dev:{30000 + details[0]}",
        "SFTP URL": f"sftp-{details[2]}@frp.ungabunga.dev:{6000 + details[0]}",
        "Mod Link": details[7],
        "Difficulty": details[8],
        "Gamemode": details[9],
        "Initial MOTD": details[10]
    }
    return server_details


def main():
    dotenv.load_dotenv("../.env")
    # print(get_server_details(9, 3))
    # initialize_db()
    # check_db_details()
    print(check_db_details())


if __name__ == "__main__":
    main()
