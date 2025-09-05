from fastapi import Depends, APIRouter
from deps import security
from minecraftautomatorapi import cloudflare,  unifi_api
from minecraftautomatorapi import db_utils as du, deployment
import os
import logging
logger = logging.getLogger(__name__)

router = APIRouter()

zone_id = os.getenv('zone_id')
cloudflare_api_token = os.getenv('cloudflare_api_token')
unifi_api_key = os.getenv('unifi_api_key')


@router.delete("/api/v1/servers/{server_id}")
def delete_server(
    server_id: int,
    current_user: dict[str, int] = Depends(security.get_current_user)
    ):

    warnings = []

    logging.info(f"Deleting server {server_id}")
    
    security.server_exists(current_user['user_id'], server_id)

    release_name = f"us{current_user['user_id']}-mc{server_id}"
    hostname = f"{release_name}.ungabunga.dev"
    
    try:
        unifi_api.delete_port_forward(unifi_api_key, release_name)
    except Exception as e:
        error = f"Error occurred deleting port forward for {hostname}: {e}"
        logging.error(error)
        warnings.append(error)
    
    # These aren't wrapped up because the error is handled internally
    # Delete server hostname
    cloudflare.delete_dns_record(zone_id, cloudflare_api_token, hostname)

    try:
        deployment.delete_resources(f"{release_name}", f"us{current_user['user_id']}-ns", 'kube.yaml')
    except Exception as e:
        error = f"Error occurred deleting kubernetes resources: {e}"
        logging.error(error)
        warnings.append(error)
    try:
        du.delete_server_from_db(current_user['user_id'], server_id)
    except Exception as e:
        error = f"Error occured deleting server from DB: {e}"
        logging.error(error)
        warnings.append(error)
    return {
        "Status": f"Successfully deleted {server_id}",
        "Warnings": warnings
    }
