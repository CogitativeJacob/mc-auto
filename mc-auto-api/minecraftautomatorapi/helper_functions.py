import requests
import cloudflare, unifi_api, deployment, db_utils as du
import re
from collections import defaultdict
import os
import dotenv

dotenv.load_dotenv('../.env')

zone_id = os.getenv('zone_id')
api_token = os.getenv('cloudflare_api_token')
account_id = os.getenv('cloudflare_account_id')
api_key = os.getenv('unifi_api_key')

# This is a messy module designed to help wipe the entire environment quickly to start over
# and to test new changes/features

def delete_stuff(user_to_server_dict):
    for user, servers in user_to_server_dict.items():
        for server in servers:
            release_name = f"{user}-{server}"
            hostname = f"{release_name}.ungabunga.dev"
            try:
                unifi_api.delete_port_forward(api_key, f"{user}-{server}")
            except Exception as e:
                print(f"Error occurred deleting port forward for {hostname}: {e}")
            cloudflare.delete_dns_record(zone_id, api_token, hostname)
            try:
                deployment.delete_resources(release_name, f"{user}-ns", '../kube.yaml')
            except Exception as e:
                print(f"Exception occurred deleting resources: {e}")
            try:
                userre = re.search(r'us(\d+)', user)
                if userre:
                    userre = userre.group(1)
                serverre = re.search(r'mc(\d+)', server)
                if serverre:
                    serverre = serverre.group(1)
                if userre and serverre:
                    du.delete_server_from_db(int(userre), int(serverre))
                else:
                    raise Exception("Could not extract digits from user and server")
            except Exception as e:
                print(f"Error occured {e}")
    return

if __name__ == "__main__":
    dotenv.load_dotenv("../.env")

    print(api_key, account_id, api_token, zone_id)
    
    stuff_to_delete = defaultdict(list)
    # create dictionary of lists
    # each key is a user
    # each item in the list for that user is a server
    # us1: mc1, mc2, mc3, etc

    num_users = 3

    for user in range(1, num_users + 1):
        for server in range(user, (user * 3) + 1):
            stuff_to_delete[f"us{user}"].append(f"mc{server}")
    
    for key, value in stuff_to_delete.items():
        for values in value:
            print(f"{key}-{values}")

    delete_stuff(stuff_to_delete)
    # Re initialize DB after for a full clean slate
    du.main()
    
