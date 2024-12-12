import getpass
import os
import logging
import subprocess
import shlex
from dataclasses import dataclass
from typing import List

from profiler.precheck.common.utils import cn_now

logger = logging.getLogger(__name__)


@dataclass
class SSHConfig:
    host: str
    username: str
    key_file: str
    port: int = 22
    timeout: int = 3


def execute_ssh_command(config: SSHConfig, command: str) -> dict:
    """
    Execute a command directly on a remote host using SSH without using tmux.

    Args:
        config (SSHConfig): SSH configuration
        command (str): Command to run on the remote host

    Returns:
        dict: Dict containing command execution status and output with keys:
            - success (bool): Whether the command was executed successfully
            - output (str): Output from the command execution
    """
    ssh_prefix = f"ssh -o ConnectTimeout={config.timeout} -p {config.port} {config.username}@{config.host}"
    if config.key_file:
        ssh_prefix += f" -i {config.key_file}"

    try:
        result = subprocess.run([*shlex.split(ssh_prefix), command], capture_output=True, text=True, check=True)
        return {
            'success': True,
            'output': result.stdout
        }
    except subprocess.CalledProcessError as e:
        logger.error("SSH command failed on %s: %s", config.host, e, exc_info=True)
        return {
            'success': False,
            'output': e.stderr
        }


def execute_ssh_command_in_tmux(config: SSHConfig, session_name: str, command: str) -> dict:
    """
    Connect to remote host using system ssh command, start or update tmux session and run command
    
    Args:
        config (SSHConfig): SSH configuration
        session_name (str): Base name for tmux session
        command (str): Command to run in tmux session

    Returns:
        dict: Dict containing session info with keys:
            - session_name (str): Name of tmux session
            - win_name (str): Name of tmux window
            - attach_cmd (str): Command to attach to tmux session
    """
    win_name = cn_now().strftime("%H%M")
    attach_cmd = ""

    try:
        ssh_prefix = f"ssh -o ConnectTimeout={config.timeout} -p {config.port} {config.username}@{config.host}"
        if config.key_file:
            ssh_prefix += f" -i {config.key_file}"

        check_cmd = f"{ssh_prefix} 'tmux list-sessions | grep -q \"^{session_name}:\" && echo exists || echo new'"
        result = subprocess.run(shlex.split(check_cmd), capture_output=True, text=True)
        session_status = result.stdout.strip()

        escaped_command = command.replace("'", "\\'").replace('"', '\\"')

        tmux_cmd_suffix = f"script -f /tmp/tmux_output_{win_name} -c \"{escaped_command}\"; bash -i"
        if session_status == "exists":
            logger.info("Session '%s' exists on %s. Creating a new window with name '%s'.",
                        session_name, config.host, win_name)
            tmux_cmd = f"tmux new-window -t {session_name} -n '{win_name}' '{tmux_cmd_suffix}'"
        else:
            logger.info(
                "Session '%s' does not exist on %s. Creating a new session with name '%s'. "
                "Creating a new window with name '%s'.", session_name, config.host, session_name, win_name)
            tmux_cmd = f"tmux new-session -d -s {session_name} -n '{win_name}' '{tmux_cmd_suffix}'"

        logger.info("Running command to start session: %s", tmux_cmd)

        result = subprocess.run(shlex.split(ssh_prefix) + [tmux_cmd], capture_output=True, text=True, check=True)

        if result.stdout.strip():
            logger.info("Output from %s:\n%s", config.host, result.stdout)

        attach_cmd = f"tmux attach -t {session_name}:{win_name}"
        logger.info('Session started. To attach to the session, run: "%s" in terminal on %s@%s',
                    attach_cmd, config.username, config.host)

    except Exception as e:
        logger.error("Failed to connect to %s: %s", config.host, e, exc_info=True)
        raise RuntimeError(f"Fail to start host {config.host}") from e

    return dict(
        session_name=session_name,
        win_name=win_name,
        attach_cmd=attach_cmd,
    )


def run_remote_command(hosts_info: List[dict], session_name: str = None, using_tmux: bool = True) -> List[dict]:
    """
    Execute specified commands on remote hosts using SSH, optionally within a tmux session.
    
    This function supports executing commands directly via SSH or within a tmux session for
    better management of long-running processes.

    Args:
        hosts_info (list of dict): Information about the hosts on which commands will be executed.
        Each dictionary should contain:
            - host (str): Hostname or IP address of the remote machine.
            - username (str): SSH username for the remote host.
            - key_filename (str, optional): Path to the SSH private key file. Defaults to '~/.ssh/id_rsa'.
            - command (str): Command to be executed on the remote host.
            - port (int, optional): SSH port number. Defaults to 22.
        session_name (str, optional): Name to be used for the tmux session, if using tmux. Automatically generated
            if not provided.
        using_tmux (bool): Whether to execute the command within a tmux session. Defaults to True.

    Returns:
        list of dict: Results from each host, with each dictionary containing:
            - session_name (str): Name of the tmux session (if used).
            - win_name (str): Name of the tmux window (if used).
            - attach_cmd (str): Command to attach to the tmux session (if used).
    """
    user = getpass.getuser()
    if session_name is None:
        session_name = f"auto_{user}_{cn_now().strftime('%m%d')}"

    results = []
    for host_info in hosts_info:
        config = SSHConfig(
            host=host_info["host"],
            username=host_info["username"],
            key_file=host_info.get("key_filename", "~/.ssh/id_rsa"),
            port=host_info.get("port", 22)
        )
        if using_tmux:
            results.append(execute_ssh_command_in_tmux(config, session_name, host_info["command"]))
        else:
            results.append(execute_ssh_command(config, host_info["command"]))

    return results


def main():
    hosts = [{
        "host": "127.0.0.1",
        "username": os.getenv("USER"),
        "key_filename": "~/.ssh/id_ed25519",
        "command": f"echo Hello!",
        "port": 22
    }]

    run_remote_command(hosts)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),
        ]
    )
    main()
