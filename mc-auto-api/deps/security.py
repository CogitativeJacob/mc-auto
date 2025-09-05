from fastapi import HTTPException, Header
from minecraftautomatorapi import db_utils as du

def server_exists(user_id: int, server_id: int):
    if user_id == 0:
        raise HTTPException(status_code=401, detail="Please reauthenticate")
    server_list = du.get_servers_for_user(user_id)
    print(server_list)

    # The any keyword returns true if any item in the iterable is true
    # so it'll stop on a match
    server_exists = any(server_id == row[0] for row in server_list)
    if not server_exists:
        raise HTTPException(status_code=403, detail="Server does not exist for user")


def get_current_user(authorization: str = Header(...)) -> dict[str, int]:
    print("Getting current user")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    token = authorization[len("Bearer "):]

    user_id, token_exists = du.get_user_from_token(token)
    if not user_id:
        user_id = 0
        # raise HTTPException(status_code=401, detail="UserID not found for token: Please Reauthenticate for a new token")

    if not token_exists:
        user_id = 0
        # raise HTTPException(status_code=401, detail="Invalid token: Please Reauthenticate for a new token")
        # return RedirectResponse('/api/v1/login')

    # This is in place for testing
    # if token != "secret-token":
    #     raise HTTPException(status_code=403, detail="Invalid token")

    return {"user_id": user_id}
