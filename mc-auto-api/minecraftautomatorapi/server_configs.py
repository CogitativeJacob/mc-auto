from pydantic import BaseModel, model_validator
from enum import Enum
import logging
logger = logging.getLogger(__name__)
import os

class FRPC(BaseModel):
    token: str
    service_name: str
    remote_port: int
    release_name: str

    @classmethod
    def from_ids(cls, user_id: int, server_id: int, token: str, remote_port: int):
        release_name = f"us{user_id}-mc{server_id}"
        return cls(
            token=token,
            service_name=f"sftp-{release_name}-sftp-server",
            release_name=f"frpc-{release_name}",
            remote_port=remote_port
        )



class ServerType(str, Enum):
    PAPER = "PAPER"
    AUTO_CURSEFORGE = "AUTO_CURSEFORGE"
    

class ServerValues(BaseModel):
    memory: str = "4Gi"
    cpu: str = "2000m"
    memory_limits: str = "6Gi"
    minecraft_server_memory: str = "4G"
    pvc_size: str = "20Gi"


class Server(BaseModel):
    # This is all we need from the user
    serverType: ServerType = ServerType.PAPER
    serverModLink: str = "https://www.curseforge.com/minecraft/modpacks/all-the-mods-10/"
    serverDifficulty: str = "easy"
    serverGamemode: str = "survival"
    serverMotd: str = "Hello vro"

 
class ServerConfig(BaseModel):
    user_id: int
    server_id: int
    user: str = ""
    server: str = ""
    release_name: str = ""
    hostname: str = ""
    namespace: str = ""
    service: str = ""

    @model_validator(mode="after")
    def set_derived_fields(self) -> "ServerConfig":
        self.user = f"us{self.user_id}"
        self.server = f"mc{self.server_id}"
        self.release_name = f"{self.user}-{self.server}"
        self.hostname = f"{self.release_name}.{os.getenv('domain_name')}"
        self.namespace = f"{self.user}-ns"
        self.service = f"{self.release_name}-minecraft:25565"
        return self

def generate_server_config(user_id, server_id) -> ServerConfig:
    return ServerConfig(user_id=user_id, server_id=server_id)

def generate_server_values(server_type: ServerType) -> ServerValues:
    server_values_instance = ServerValues()
    
    match server_type:
        case ServerType.AUTO_CURSEFORGE:
            server_values_instance = ServerValues(
                memory = "8Gi",
                cpu = "4000m",
                memory_limits = "10Gi",
                minecraft_server_memory = "8G",
                pvc_size = "50Gi"
            )
    return server_values_instance
