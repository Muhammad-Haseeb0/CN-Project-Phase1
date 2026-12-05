import ipaddress
import os

from dotenv import load_dotenv

load_dotenv()


def server_ip():
    # Use the host laptop's actual LAN IPv4, even when binding to loopback.
    return str(ipaddress.IPv4Address(os.environ["SERVER_IP"]))


def connection_type(client_ip, host_ip):
    if client_ip in ("127.0.0.1", host_ip):
        return "local"
    return "remote"
