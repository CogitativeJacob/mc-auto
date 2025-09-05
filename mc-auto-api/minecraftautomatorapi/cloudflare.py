import requests
import logging
logger = logging.getLogger(__name__)

# Every function except get_headers raises an exception

def get_headers(api_token: str) -> dict[str, str]:
    payload_headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_token}'
    }
    return payload_headers

def create_tunnel(account_id: str, api_token: str, tunnel_name: str) -> dict[str, any]:
    payload_headers = get_headers(api_token)
    payload = {
        'name': f'{tunnel_name}',
        'config_src': 'cloudflare'
    }
    response = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{account_id}/cfd_tunnel",
    json=payload,headers=payload_headers)
    if not response.ok:
        raise Exception(f"Failed to create tunnel: {response.status_code} - {response.text}")
    return response.json()


# Won't throw an exception because it's a helper function
# After tunnel creation, if the response passed to it
# is missing details, it just says so
# If create_tunnel raises an exception, it'll exit the whole
# function call before it reaches this
def get_tunnel_details(tunnel_creation_response: dict[str, any]) -> tuple[str,str]:
    result = tunnel_creation_response.get("result", {})
    tunnel_id = result.get("credentials_file", {}).get("TunnelID", "")
    if not tunnel_id:
        raise Exception("Tunnel ID missing from Tunnel Details")
    token = result.get("token")
    if not token:
        raise Exception("Token is missing from result")
    return tunnel_id, token


def connect_service_to_tunnel(account_id: str, api_token: str, hostname: str, service: str, tunnel_id: str) -> dict:
    payload_headers = get_headers(api_token)
    payload = {
         "config": {
            "ingress": [
            {
                "hostname": f"{hostname}",
                "service": f"http://{service}",
                "originRequest": {}
            },
            {
                "service": "http://localhost:0"
            }
            ]
        }
    }
    response = requests.put(f"https://api.cloudflare.com/client/v4/accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations", json=payload, headers=payload_headers)
    if not response.ok:
        raise Exception(f"Failed to connect service to tunnel: {response.status_code} - {response.text}")
    return response.json()

def create_dns_record(zone_id: str, hostname: str, api_token: str, ip: str, tunnel_id: str = None) -> dict[str, dict[str, any]]:
    payload_headers = get_headers(api_token)
    if tunnel_id:
        payload = {
            "type": "CNAME",
            "proxied": True,
            "name": f"{hostname}",
            "content": f"{tunnel_id}.cfargotunnel.com"
        }
    else:
        payload = {
            "type": "A",
            "proxied": False,
            "name": f"{hostname}",
            "content": f"{ip}"
        }
    response = requests.post(f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records", json=payload, headers=payload_headers)
    if response.status_code == 409:
        logger.error(f"DNS record for {hostname} already exists.")
    if not response.ok:
        if tunnel_id:
            raise Exception(f"Failed to create Tunnel DNS record: {response.status_code} - {response.text}")
        else:
            raise Exception(f"Failed to create DNS record: {response.status_code} - {response.text}")
    return response.json()


def verify_api_token(api_token: str) -> dict:
    payload_headers = get_headers(api_token)
    response = requests.get(f"https://api.cloudflare.com/client/v4/user/tokens/verify", headers=payload_headers)
    if not response.ok:
        raise Exception(f"Failed to verify API Token: {response.status_code} - {response.text}")
    logger.info("Successfully verified API Token")
    return response.json()

def create_full_tunnel(zone_id: str, api_token: str, account_id: str, hostname: str, service: str, ip: str) -> str | None:
    token = None
    try:
        verify_api_token(api_token)
        tunnel_id, token = get_tunnel_details(create_tunnel(account_id, api_token, hostname))
        connect_service_to_tunnel(account_id, api_token, hostname, service, tunnel_id)
        create_dns_record(zone_id, hostname, api_token, ip, tunnel_id)
    except Exception as e:
        logger.error(f"Error occured creating full tunnel: {e}")
    if token:
        return token

def get_dns_record(zone_id: str, api_token: str, hostname: str) -> dict[str, any]:
    payload_headers = get_headers(api_token)
    response = requests.get(f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records", headers=payload_headers)
    if not response.ok:
        raise Exception(f"Failed to get DNS records: {response.status_code} - {response.text}")
    #logger.info("Successfully fetched DNS records")
    results = response.json().get('result')
    for result in results:
        # Matching on hostname here, so if you have a cname, a record, and srv by the same name
        # you'll have to do this three times
        if result.get('name') == hostname:
            logger.info(f"Fetched the following from {hostname}")
            logger.info(f"ID: {result.get('id')}, Name: {result.get('name')}")
            return result
    raise Exception(f"Failed to get DNS Record for {hostname}")


def delete_dns_record(zone_id: str, api_token: str, hostname: str) -> dict[str, int]:
    try:
        a_record = get_dns_record(zone_id, api_token, hostname)
        id = a_record.get('id')
        payload_headers = get_headers(api_token)
        response = requests.delete(f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records/{id}", headers=payload_headers)
        if not response.ok:
            logger.error(f"Failed to delete DNS record for {hostname}: {response.status_code} - {response.text}")
            return
        logger.info(f"Successfully deleted DNS record for {hostname}")
    except Exception as e:
        logger.error(f"{e}")
    
    return {"Success": 200}

# Refactor this into two separate functions lol
def delete_full_tunnel(zone_id: str, api_token: str, account_id: str, all: bool = False, hostname: str = "") -> dict[str, int]:
    """
    Delete all elements of Cloudflare tunnel including DNS record
    """
    payload_headers = get_headers(api_token)
    if all:
        tunnel_results = get_tunnel(api_token, account_id, True)
        for tunnel in tunnel_results:
            tunnel_id = tunnel.get('id')
            tunnel_name = tunnel.get('name')
            delete_dns_record(zone_id, api_token, tunnel_name)
            response = requests.delete(f"https://api.cloudflare.com/client/v4/accounts/{account_id}/cfd_tunnel/{tunnel_id}", headers=payload_headers)
            if not response.ok:
                logger.error(f"Failed to delete tunnel {tunnel_name}: {response.status_code} - {response.text}")
            logger.info(f"Succesfully deleted tunnel: {tunnel_name}")
        # Kinda weird but it's ok
        return {"Success": 200}
    delete_dns_record(zone_id, api_token, hostname)
    tunnel_id = get_tunnel(api_token, account_id, hostname).get('id')
    response = requests.delete(f"https://api.cloudflare.com/client/v4/accounts/{account_id}/cfd_tunnel/{tunnel_id}", headers=payload_headers)
    if not response.ok:
        logger.error(f"Failed to delete tunnel {hostname}: {response.status_code} - {response.text}")
        return {"Failure": 200}
    logger.info(f"Succesfully deleted tunnel: {hostname}")
    return {"Success": 200}
    

def get_tunnel(api_token: str, account_id: str, all: bool = False, name: str = "") -> dict | None:
    payload_headers = get_headers(api_token)
    response = requests.get(f"https://api.cloudflare.com/client/v4/accounts/{account_id}/tunnels", headers=payload_headers, params={"is_deleted": "false"})
    results = response.json().get('result')
    if all:
        return results
    for result in results:
        tunnel_name = result.get('name')
        if name == tunnel_name:
            return result
    return None

if __name__ == "__main__":
    import os
    import dotenv
    
    dotenv.load_dotenv('../.env')
    cloudflare_zone_id = os.getenv('zone_id')
    cloudflare_api_token = os.getenv('cloudflare_api_token')
    cloudflare_account_id = os.getenv('cloudflare_account_id')
    # Test stuff with the module here