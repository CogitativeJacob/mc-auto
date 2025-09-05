import requests
import json
import urllib3
import os
import logging
logger = logging.getLogger(__name__)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
gateway_ip = os.getenv("gateway_ip")

def create_headers(api_key):
    headers = {
        'X-API-KEY': f"{api_key}",
        'Accept': 'application/json'
    }
    return headers

def get_site_id(api_key):
    headers = create_headers(api_key)
    response = requests.get(f'https://{gateway_ip}/proxy/network/integration/v1/sites', headers=headers, verify=False)
    if response.ok:
        # logging.info(f"\nResponse is: \n {response.json()}\n")
        response_dict = response.json()
        id = response_dict.get('data')[0].get('id')
        # logging.info(f"\nID is: {id}\n")
    return id

def get_settings(api_key):
    headers = create_headers(api_key)
    settings_response = requests.get(f'https://{gateway_ip}/proxy/network/api/s/default/rest/setting', headers=headers, verify=False)
    if settings_response.ok:
        # logging.info(f"\nSettings Response is: {settings_response.json()}\n")
        # Each item in data is an element of a list
        # Each element is a dictionary
        item_list = []
        for item in settings_response.json().get('data'):
            for key in item.keys():
                item_list.append(key)
        for item in sorted(set(item_list)):
            logging.info(item)
    return


def get_port_forwards(api_key):
    headers = create_headers(api_key)
    response = requests.get(f'https://{gateway_ip}/proxy/network/api/s/default/rest/portforward', headers=headers, verify=False)
    if response.ok:
        # logging.info(response.json())
        # Data is a list of dictionaries
        item_list = []
        # Item is a dictionary
        for item in response.json().get('data'):
            name = item.get('name')
            ip_address = item.get('fwd')
            dst_port = item.get('dst_port')
            logging.info(f"Name: {name}, IP_Addr = {ip_address}, Dest Port = {dst_port}")
            # for key, value in item.items():
            #     if key == 'name':
            #         logging.info(value)
        for item in sorted(set(item_list)):
            logging.info(item)
    return

def make_port_forward(api_key, name, port, ip):
    # Need the following:
    example_body = {
        "_id":"12345679",
        "name":"REDACTED",
        "enabled":True,
        "src":"any",
        "dst_port":"1-4",
        "fwd":"10.X.X.X",
        "fwd_port":"1-4",
        "proto":"tcp",
        "log":False,
        "site_id":"987654321",
        "pfwd_interface":"wan"
    }

    id = get_site_id(api_key)
    headers = create_headers(api_key)
    body = {
        #"_id":"12345679",
        "name": f"{name}",
        "enabled": True,
        "src": "any",
        "dst_port": f"{port}",
        "fwd": f"{ip}",
        "fwd_port": f"{port}",
        "proto": "tcp_udp",
        "log": False,
        "site_id": f"{id}",
        "pfwd_interface": "wan"
    }
    response = requests.post(f'https://{gateway_ip}/proxy/network/api/s/default/rest/portforward', headers=headers, verify=False, json=body)
    if response.ok:
        return response.json()
    else:
        raise Exception(f"Couldn't create port forward: {response.status_code} - {response.text}\nBody: {body}")

def delete_port_forward(api_key, name):
    headers = create_headers(api_key)
    response = requests.get(f'https://{gateway_ip}/proxy/network/api/s/default/rest/portforward', headers=headers, verify=False)
    if response.ok:
        # Use this if you want to match on more than name
        # item.get('dst_port') == port and
        # item.get('fwd') == ip
        for item in response.json().get('data'):
            if (item.get('name') == name):
                _id = item.get('_id')
                delete_response = requests.delete(
                    f'https://{gateway_ip}/proxy/network/api/s/default/rest/portforward/{_id}',
                    headers=headers,
                    verify=False
                )
                if delete_response.ok:
                    logging.info(f"Deleted port forward: {name}")
                    return
                else:
                    raise Exception(f"Failed to delete: {delete_response.status_code} - {delete_response.text}")
        raise Exception("No matching port forward found.")
    else:
        raise Exception("Failed to fetch port forwards.")
