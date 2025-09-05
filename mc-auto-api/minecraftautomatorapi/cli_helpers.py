import subprocess, re
import logging
logger = logging.getLogger(__name__)

def list_servers(namespace) -> str | None:
    command = [
        "kubectl",
        "get",
        "pod",
        "-n",
        f"{namespace}"
    ]

    result = subprocess.run(command, capture_output=True, text=True)

    mc_servers = []
    for line in result.stdout.splitlines():
        if line.startswith("NAME"):
            continue

        match = re.match(r'(us\d+-mc\d+-minecraft\S*)\s+(\d+/\d+)\s+(\w+)\s+(\d+)\s+(\S+)', line)
        if match:
            name, ready, status, restarts, age = match.groups()
            server_id_match = re.search(r'us\d+-mc(\d+)-minecraft', name)
            server_id = server_id_match.group(1) if server_id_match else "?"
            mc_servers.append((server_id, name, ready, status, restarts, age))

    # Output table
    
    return_string = f"{'ID':<3} {'Name':<35} {'Ready':<6} {'Status':<10} {'Restarts':<9} {'Age':<6}\n"
    for server in mc_servers:
        return_string += f"{server[0]:<3} {server[1]:<35} {server[2]:<6} {server[3]:<10} {server[4]:<9} {server[5]:<6}\n"

    logger.debug(return_string)
    return return_string


if __name__ == "__main__":
    list_servers("us3-ns")
