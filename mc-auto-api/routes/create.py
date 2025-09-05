from fastapi import HTTPException, Depends, BackgroundTasks, APIRouter
import random
import string
from deps import security
from minecraftautomatorapi import server_configs as sc, cloudflare, templating, unifi_api
from minecraftautomatorapi import db_utils as du, deployment, optimizer as opt
import os
import logging
logger = logging.getLogger(__name__)

router = APIRouter()

zone_id = os.getenv('zone_id')
cloudflare_api_token = os.getenv('cloudflare_api_token')
cloudflare_account_id = os.getenv('cloudflare_account_id')
unifi_api_key = os.getenv('unifi_api_key')
frpc_token = os.getenv('frpc_token')
ip_list = os.getenv('ip_list')
file_path = "./deployments/"

@router.post("/api/v1/servers")
def create_server(server: sc.Server, 
                  deploy: str, 
                  background_tasks: BackgroundTasks, 
                  current_user: dict[str, int] = Depends(security.get_current_user)):
    
    warnings = []
    
    if current_user['user_id'] == 0:
        raise HTTPException(status_code=401, detail="Please reauthenticate")
    
    if not (server.serverModLink.startswith("https://www.curseforge.com/") 
            or server.serverModLink.startswith("https://media.forgecdn.net/")):
        raise HTTPException(400, "Modpack URL must be from CurseForge.")

    server_values_instance = sc.generate_server_values(server.serverType)

    user_id = current_user.get('user_id')
    if du.can_create_server(user_id):
        server_id = du.create_server_for_user(
            user_id, 
            server_values_instance.cpu, 
            server_values_instance.memory_limits, 
            server.serverType.value,
            server.serverModLink,
            server.serverDifficulty,
            server.serverGamemode,
            server.serverMotd)
    else:
        raise HTTPException(status_code=403, detail="User already has 3 servers")
    
    if server_id == 0:
        raise HTTPException(status_code=500, detail="Error occurred creating server")

    server_config = sc.generate_server_config(user_id, server_id)

    # us1-mc1-mc-server.yaml
    server_filename = f"{file_path}{server_config.release_name}-mc-server.yaml"
    
    # 31006 for us2-mc6
    nodeport = server_id + 31000
    
    # Randomly select a K3S node IP
    ip = random.choice(os.getenv('ip_list').split(','))
    # THIS MAY CHANGE
    wan_ip = os.getenv('wan_ip')

    frpc_port = 6000 + server_id
    frpc = sc.FRPC.from_ids(user_id, server_id, frpc_token, frpc_port)
    frpc_filename = f"{file_path}{frpc.release_name}-deployment.yaml"
    frp_server_ip = os.getenv("frp_ip")

    sftp_pass = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    rcon_pass = ''.join(random.choices(string.ascii_letters + string.digits, k=8))

    # sftp-us1-mc1
    # ends up being sftp-us1-mc1-sftp-server in the actual release
    sftp_release_name = f"sftp-{server_config.release_name}"
    # us1-mc1-minecraft-datadir
    pvc_claim_name = f"{server_config.release_name}-minecraft-datadir"
    # us1-mc1-minecraft
    minecraft_release_name = f"{server_config.release_name}-minecraft"
    sftp_filename = f"{file_path}{sftp_release_name}-deployment.yaml"
    sftp_chart_path = "./minecraftautomatorapi/sftp-server"

    # Can change the chunky radius/world border here
    if server.serverType == sc.ServerType.PAPER:
        radius = 2000
    else:
        radius = 4000

    # In same dir as app.py
    kubeconfig_path = 'kube.yaml'

    server_values = {
        **server_values_instance.model_dump(),
        "nodeport": str(nodeport),
        **server.model_dump(),
        "rcon_password": rcon_pass,
    }
    exception = False
    if deploy == "yes":
        try:
            # Open ports
            unifi_api.make_port_forward(unifi_api_key, server_config.release_name, nodeport, ip)
            # Make fancy hostname for our WAN IP
            cloudflare.create_dns_record(zone_id, server_config.hostname, cloudflare_api_token, wan_ip)
            # Generate all deployment values
            templating.generate_server_values(server_values, server_filename, os.getenv("curseforge_api_key"))
            templating.generate_frpc_values(frp_server_ip, frpc.token, frpc.service_name, frpc.remote_port, frpc_filename)
            templating.generate_sftp_values(sftp_release_name, sftp_pass, pvc_claim_name, minecraft_release_name, sftp_filename)
            # Deploy everything to K3S
            deployment.deploy_mc_helm(server_filename, server_config.release_name, server_config.namespace, kubeconfig_path)
            deployment.deploy_frpc(frpc_filename, kubeconfig_path, server_config.namespace, frpc.release_name)
            deployment.deploy_sftp(sftp_chart_path, sftp_filename, kubeconfig_path, server_config.namespace, sftp_release_name)
        except Exception as e:
            exception = True
            error = f"Exception occured: {e}"
            logging.error(error)
            warnings.append(error)
    if not exception:
        # need args here for the params, separated by commas like args to add_task
        background_tasks.add_task(opt.optimize, radius, server_config.namespace, server_config.release_name, server.serverType)

    return {
        "DNS": f"{server_config.hostname}:{nodeport}",
        "RCON Password": rcon_pass,
        "SFTP Password": sftp_pass,
        # **server_config.model_dump(),
        # **server.model_dump(),
        # **server_values_instance.model_dump(),
        "Warnings": warnings
        }
