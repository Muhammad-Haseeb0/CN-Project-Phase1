import argparse
import os
import socket

from Network import connection_type, server_ip

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind",choices=["127.0.0.1","0.0.0.0"],default="127.0.0.1")
    args = parser.parse_args()
    host_ip = server_ip()

    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
        if os.name !="nt":
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR, 1)
        listener.bind((args.bind,9000))
        listener.listen()
        print(f"Listening on {args.bind}:9000", flush=True)
        while True:
            connection, (client_ip,client_port) = listener.accept()
            with connection:
                connection.settimeout(30)
                reply = connection_type(client_ip,host_ip).upper()
                print(f"{client_ip}:{client_port} -> {reply}", flush=True)
                try:
                    if connection.recv(1024):
                        connection.sendall(reply.encode("ascii"))
                except OSError as error:
                    print(f"Client disconnected: {error}", flush=True)

if __name__ == "__main__":
    main()
