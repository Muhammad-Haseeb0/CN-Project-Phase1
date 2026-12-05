import argparse
import socket

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ip")
    parser.add_argument("--hold", action="store_true",help="wait before sending for a netstat screenshot")
    args = parser.parse_args()
    try:
        with socket.create_connection((args.ip,9000), timeout=5) as connection:
            if args.hold:
                input("Connected. Run netstat now, then press Enter within 30 seconds. ")
            connection.sendall(b"Hello from the TCP client")
            print(connection.recv(1024).decode("ascii"))
    except OSError as error:
        parser.exit(1, f"Connection failed: {error}\n")


if __name__ == "__main__":
    main()
