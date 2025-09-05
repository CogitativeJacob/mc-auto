import subprocess
import re
import time
import logging
logger = logging.getLogger(__name__)

def chunky(radius: int, namespace: str, pod_name: str):
    commands = [
        "setworldspawn 0 80 0",
        "chunky shape square",
        "chunky center 0 0",
        f"chunky radius {radius}",
        f"chunky border add minecraft:overworld square 0 0 {radius * 2} {radius * 2}",
        "chunky start"
    ]

    for cmd in commands:
        result = subprocess.run([
            "kubectl", "exec", "-n", f"{namespace}", f"{pod_name}", "--",
            "rcon-cli", cmd
        ])
        logging.info(f"STDOUT for {cmd}:", result.stdout)
        logging.error(f"STDERR for {cmd}:", result.stderr)
    return


def config_modifier(pod_name, namespace, release_name, radius) -> bool:
    # we can't escape our quotes here becuase it causes double quotes
    # Also you need | instead of / so you don't have to escape the path slashes
    # change max_distance from 25000 to the radius of chunky (2000)
    # also changing backup configs to reasonable defaults
    # This will just spit out an error in print if you don't have ftb or simplebackups
    # but it's fiinnnne
    base_exec = [
        "kubectl", "exec", "-it", pod_name, "-n", namespace, "--", "/bin/bash", "-c"
    ]

    sed_cmds = [
        f"sed -i 's|max_distance: 25000|max_distance: {radius}|g' /data/config/ftbessentials.snbt",
        "sed -i 's|backupsToKeep = 10|backupsToKeep = 2|g' /data/config/simplebackups-common.toml",
        "sed -i 's|timer = 120|timer = 1440|g' /data/config/simplebackups-common.toml",
        'sed -i \'s|maxDiskSize = "25 GB"|maxDiskSize = "40 GB"|g\' /data/config/simplebackups-common.toml'
    ]

    for sed in sed_cmds:
        cmd = base_exec + [sed]
        result = subprocess.run(cmd, capture_output=True, text=True)
        logging.info("STDOUT:", result.stdout)
        logging.error("STDERR:", result.stderr)



    restart_command = [
        "kubectl",
        "delete",
        "pod",
        f"{pod_name}",
        "-n",
        f"{namespace}"
    ]

    result = subprocess.run(restart_command, capture_output=True, text=True)

    logging.info("STDOUT:", result.stdout)
    logging.error("STDERR:", result.stderr)
    
    pod_name = find_pod(namespace, release_name)
    pod_good = wait_for_pod(pod_name, namespace)

    if pod_good:
        return True
    return False


def find_pod(namespace: str, release_name: str) -> str | None:
    command = [
        "kubectl",
        "get",
        "pod",
        "-n",
        f"{namespace}"
    ]

    result = subprocess.run(command, capture_output=True, text=True)

    # Print stdout and stderr
    logging.info("STDOUT:", result.stdout)
    logging.error("STDERR:", result.stderr)

    # Searching for the us1-mc1 part of the pod
    # then return the whole podname, which is the part before the whitespace
    for line in result.stdout.splitlines():
        match = re.search(rf'({release_name}[^\s]*)', line)
        if match:
            pod_name = match.group(1).strip()
    
    if pod_name:
        return pod_name
    return None


def wait_for_pod(pod_name, namespace, timeout="600s", retries=5):
    for _ in range(retries):
        command = [
            "kubectl", "wait",
            "--for=condition=Ready",
            f"--timeout={timeout}",
            f"pod/{pod_name}",
            "-n",
            f"{namespace}"
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        logging.info("STDOUT:", result.stdout)
        logging.error("STDERR:", result.stderr)

        if result.returncode == 0:
            return True

        time.sleep(2)  # Pod may not be created yet

    return False


def optimize(radius, namespace, release_name, server_type):
    pod_name = find_pod(namespace, release_name)
    if not pod_name:
        print("Pod not found.")
        return False

    if not wait_for_pod(pod_name, namespace):
        print("Pod did not become ready.")
        return False

    if server_type.value != "PAPER":
        if not config_modifier(pod_name, namespace, release_name, radius):
            print("FTB RTP modification failed.")
            return False

    pod_name = find_pod(namespace, release_name)
    pod_good = wait_for_pod(pod_name, namespace)
    if pod_good:
        chunky(radius, namespace, pod_name)
    return True
