from kubernetes import client, config
import subprocess
import os
import logging
logger = logging.getLogger(__name__)

def setup_helm_environment(kubeconfig_path):
    os.environ["KUBECONFIG"] = kubeconfig_path
    # this repo also contains the rcon-web-admin chart
    deploy_commands = [
        [
            "helm", "repo",
            "add", "itzg",
            "https://itzg.github.io/minecraft-server-charts/"
        ],
        [
            "helm", "repo",
            "add", "wener",
            "https://wenerme.github.io/charts"
        ]
    ]

    for deploy_command in deploy_commands:
        # Run the command
        result = subprocess.run(deploy_command, capture_output=True, text=True)

        # Print stdout and stderr
        logging.info(f"STDOUT for {deploy_command}:", result.stdout)
        logging.error(f"STDERR for {deploy_command}:", result.stderr)

        if result.returncode != 0:
            raise Exception(f"Adding repo {deploy_command[3]} failed")
    return


def deploy_frpc(frpc_values_file_path, kubeconfig_path, namespace, release_name):
    setup_helm_environment(kubeconfig_path)

    deploy_command = [
        "helm", "install",
        f"{release_name}",
        "wener/frpc",
        "--version",
        "1.0.1",
        "-f",
        f"{frpc_values_file_path}",
        "-n",
        f"{namespace}"
    ]

    # Run the command
    result = subprocess.run(deploy_command, capture_output=True, text=True)

    # Print stdout and stderr
    logging.info(f"STDOUT for {deploy_command}:", result.stdout)
    logging.error(f"STDERR for {deploy_command}:", result.stderr)

    if result.returncode != 0:
        raise Exception("FRPC install failed")
    return

def deploy_sftp(sftp_chart_path, sftp_values_file_path, kubeconfig_path, namespace, release_name):
    setup_helm_environment(kubeconfig_path)

    deploy_command = [
        "helm", "install",
        f"{release_name}",
        f"{sftp_chart_path}",
        "-f",
        f"{sftp_values_file_path}",
        "-n",
        f"{namespace}"
    ]

    # Run the command
    result = subprocess.run(deploy_command, capture_output=True, text=True)

    # Print stdout and stderr
    logging.info(f"STDOUT for {deploy_command}:", result.stdout)
    logging.error(f"STDERR for {deploy_command}:", result.stderr)

    if result.returncode != 0:
        raise Exception("SFTP install failed")
    return


def delete_resources(release_name, namespace, kubeconfig_path):
    setup_helm_environment(kubeconfig_path)
    # deploy_mc_cf_secret(cf_secret_file_path, kubeconfig_path, namespace)

    mc_helm_uninstall_command = [
        "helm",
        "uninstall",
        f"{release_name}",
        "-n",
        f"{namespace}"
    ]

    mc_helm_uninstall_result = subprocess.run(mc_helm_uninstall_command, capture_output=True, text=True)

    logging.info(f"STDOUT for {mc_helm_uninstall_command}:", mc_helm_uninstall_result.stdout)
    logging.error(f"STDERR for {mc_helm_uninstall_command}:", mc_helm_uninstall_result.stderr)

    if mc_helm_uninstall_result.returncode != 0:
        raise Exception("Server Helm uninstall failed")
    
    # REMOVE SFTP
    sftp_release_name = f"sftp-{release_name}"
    sftp_helm_uninstall_command = [
        "helm",
        "uninstall",
        f"{sftp_release_name}",
        "-n",
        f"{namespace}"
    ]

    sftp_helm_uninstall_result = subprocess.run(sftp_helm_uninstall_command, capture_output=True, text=True)

    logging.info(f"STDOUT for {sftp_helm_uninstall_command}:", sftp_helm_uninstall_result.stdout)
    logging.error(f"STDERR for {sftp_helm_uninstall_command}:", sftp_helm_uninstall_result.stderr)

    if sftp_helm_uninstall_result.returncode != 0:
        raise Exception("SFTP Helm uninstall failed")
    
    # REMOVE FRPC
    frpc_release_name = f"frpc-{release_name}"
    frpc_helm_uninstall_command = [
        "helm",
        "uninstall",
        f"{frpc_release_name}",
        "-n",
        f"{namespace}"
    ]
    
    frpc_helm_uninstall_result = subprocess.run(frpc_helm_uninstall_command, capture_output=True, text=True)

    logging.info(f"STDOUT for {frpc_helm_uninstall_command}:", frpc_helm_uninstall_result.stdout)
    logging.error(f"STDERR for {frpc_helm_uninstall_command}:", frpc_helm_uninstall_result.stderr)

    if frpc_helm_uninstall_result.returncode != 0:
        raise Exception("FRPC Helm uninstall failed")

    # DELETE USER NAMESPACE
    # delete_namespace_command = [
    #     "kubectl",
    #     "delete",
    #     "ns",
    #     f"{namespace}"
    # ]

    # # Run the command
    # namespace_result = subprocess.run(delete_namespace_command, capture_output=True, text=True)

    # # Print stdout and stderr
    # logging.info("STDOUT:", namespace_result.stdout)
    # logging.error("STDERR:", namespace_result.stderr)

    # if namespace_result.returncode != 0:
    #     raise Exception("Namespace Deletion failed")

    return


def deploy_mc_helm(values_file_path, release_name, namespace, kubeconfig_path):
    setup_helm_environment(kubeconfig_path)
    # deploy_mc_cf_secret(cf_secret_file_path, kubeconfig_path, namespace)

    create_namespace_command = [
        "kubectl",
        "create",
        "ns",
        f"{namespace}"
    ]

    # Run the command
    namespace_result = subprocess.run(create_namespace_command, capture_output=True, text=True)

    # Print stdout and stderr
    logging.info(f"STDOUT for {create_namespace_command}:", namespace_result.stdout)
    logging.error(f"STDERR for {create_namespace_command}:", namespace_result.stderr)

    # if namespace_result.returncode != 0:
    #     raise Exception("Helm install failed")


    deploy_command = [
        "helm", "install",
        f"{release_name}",
        "itzg/minecraft",
        "-f",
        f"{values_file_path}",
        "-n",
        f"{namespace}"
    ]

    # Run the command
    result = subprocess.run(deploy_command, capture_output=True, text=True)

    # Print stdout and stderr
    logging.info(f"STDOUT for {deploy_command}:", result.stdout)
    logging.error(f"STDERR for {deploy_command}:", result.stderr)

    if result.returncode != 0:
        raise Exception("Helm install failed")
    return

if __name__ == "__main__":
    path = '../kube.yaml'
