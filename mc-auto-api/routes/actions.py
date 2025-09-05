from fastapi import APIRouter, HTTPException, Depends, WebSocket
from pydantic import BaseModel
from minecraftautomatorapi import cli_helpers as ch, optimizer as opt, db_utils as du
from deps import security
import subprocess
import asyncio
from mcipc.rcon.je import Client
import logging
logger = logging.getLogger(__name__)

router = APIRouter()

class RconRequest(BaseModel):
    command: str
    rcon_password: str

@router.get("/api/v1/servers")
def list_servers(
    current_user: dict[str, int] = Depends(security.get_current_user)
):
    if current_user['user_id'] == 0:
        raise HTTPException(status_code=401, detail="Please reauthenticate")
    namespace = f"us{current_user['user_id']}-ns"
    return {"Servers": ch.list_servers(namespace)}

@router.get("/api/v1/servers/{server_id}")
def list_server_details(
    server_id: int,
    current_user: dict[str, int] = Depends(security.get_current_user)
):
    security.server_exists(current_user['user_id'], server_id)
    details_dict = du.get_server_details(server_id, current_user['user_id'])
    if not details_dict:
        return {
            "Status": "Unable to fetch server details",
            "Warnings": []
        }
    return_string = ""
    for key, value in details_dict.items():
        return_string += f"{key}: {value}\n"
    return {
        "Status": return_string,
        "Warnings": []
    }
    

@router.websocket("/api/v1/ws/logs/{server_id}")
async def stream_logs(websocket: WebSocket, 
                      server_id: int,
                      current_user: dict[str, int] = Depends(security.get_current_user)
                      ):
    
    security.server_exists(current_user['user_id'], server_id)
    
    namespace = f"us{current_user['user_id']}-ns"
    release_name = f"us{current_user['user_id']}-mc{server_id}"
    pod_name = opt.find_pod(namespace, release_name)   
    await websocket.accept()
    try:
        proc = await asyncio.create_subprocess_exec(
            "kubectl", "logs", "-f", pod_name, "-n", namespace,
            stdout=asyncio.subprocess.PIPE
        )
        while True:
            line = await proc.stdout.readline()
            if line:
                await websocket.send_text(line.decode().strip())
            else:
                break
    except Exception as e:
        logging.error(f"Exception occured streaming logs: ", e)
    finally:
        await websocket.close()


@router.post("/api/v1/servers/{server_id}/restart")
def restart_server(server_id: int,
                   current_user: dict[str, int] = Depends(security.get_current_user)
                   ):
    security.server_exists(current_user['user_id'], server_id)
    namespace = f"us{current_user['user_id']}-ns"
    release_name = f"us{current_user['user_id']}-mc{server_id}"
    pod_name = opt.find_pod(namespace, release_name)   
    if pod_name:
        restart_command = [
            "kubectl",
            "delete",
            "pod",
            f"{pod_name}",
            "-n",
            f"{namespace}"
        ]

        result = subprocess.run(restart_command, capture_output=True, text=True)

        logging.info(f"STDOUT for {restart_command}:", result.stdout)
        logging.error(f"STDERR for {restart_command}:", result.stderr)
    
    return {
        "Status": result.stdout,
        "Warnings": result.stderr
    }

@router.post("/api/v1/servers/{server_id}/rcon")
def send_rcon_command(server_id: int,
                      rcon_command: RconRequest,
                      current_user: dict[str, int] = Depends(security.get_current_user)
                      ):
    
    if current_user['user_id'] == 0:
        raise HTTPException(status_code=401, detail="Please reauthenticate")
    server_list = du.get_servers_for_user(current_user['user_id'])
    logging.info(server_list)

    # The any keyword returns true if any item in the iterable is true
    # so it'll stop on a match
    server_exists = any(server_id == row[0] for row in server_list)
    if not server_exists:
        raise HTTPException(status_code=403, detail="Server does not exist for user")
    
    release_name = f"us{current_user['user_id']}-mc{server_id}"
    user_namespace = f"us{current_user['user_id']}-ns"
    host = f"{release_name}-minecraft-rcon.{user_namespace}"
    port = 25575

    with Client(host, port) as client:
        try:
            client.login(rcon_command.rcon_password)
            response = client.run(rcon_command.command)
        except Exception as e:
            logging.error(f"Error occurred: {e}")
            return {"Response": f"Error occurred: {e}"}
        return {"Response": response}
