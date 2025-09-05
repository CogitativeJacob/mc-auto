from jinja2 import Environment, FileSystemLoader
from enum import Enum
import logging
logger = logging.getLogger(__name__)

env = Environment(loader=FileSystemLoader("minecraftautomatorapi/templates"))
server_template = env.get_template("server-template.yaml.j2")
frpc_template = env.get_template("frpc-deployment.yaml.j2")
sftp_template = env.get_template("sftp-deployment.yaml.j2")


def enum_to_value(obj):
    if isinstance(obj, Enum):
        logging.info(f"enum_to_value(): {obj.value}")
        return obj.value
    logging.info(f"enum_to_value(): {obj}")
    return obj

def sanitize_values(values: dict) -> dict:
    return_dict = {k: enum_to_value(v) for k, v in values.items()}
    for key, value in return_dict.items():
        logging.info(f"Sanitized values: {key}, {value}")
    return return_dict

def generate_server_values(values: dict, file_name: str, curseforge_api_key: str):
    sanitized_values = sanitize_values(values)
    sanitized_values["curseforge_api_key"] = curseforge_api_key
    output = server_template.render(sanitized_values)
    for key, value, in sanitized_values.items():
        logging.info(key + ": " + value)
    with open(f"{file_name}", "w") as f:
        f.write(output)
    return


def generate_frpc_values(frp_server_ip: str, frpc_token: str, sftp_service_name: str, frpc_remote_port: int, file_name):
    output = frpc_template.render(
        frp_server_ip=frp_server_ip,
        token=frpc_token,
        service_name=sftp_service_name,
        remote_port=frpc_remote_port
    )
    with open(f"{file_name}", "w") as f:
        f.write(output)
    return

def generate_sftp_values(sftp_release_name, sftp_password, pvc_claim_name, minecraft_release_name, file_name):
    output = sftp_template.render(
        sftp_release_name=sftp_release_name,
        sftp_password=sftp_password,
        pvc_claim_name=pvc_claim_name,
        minecraft_release_name=minecraft_release_name
    )
    with open(f"{file_name}", "w") as f:
        f.write(output)
    return
