#import Libraries
import sys
import json
import threading
from socket import socket, AF_INET, SOCK_STREAM

def send_json(sock, obj):
    sock.sendall((json.dumps(obj) + "\n").encode("utf-8"))

def recv_loop(sock):
    """Thread: continuously read JSON lines from server and print events."""
    f = sock.makefile("r", encoding="utf-8")
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print("[!] Bad JSON from server:", line)
            continue

        t = msg.get("type")
        if t == "login_ok":
            print("[+] Logged in. Online users:", ", ".join(msg.get("users", [])))
        elif t == "users":
            print("[~] Active users:", ", ".join(msg.get("users", [])))
        elif t == "broadcast":
            print(f"[ALL] {msg.get('from')}: {msg.get('message')}")
        elif t == "direct":
            print(f"[DM] {msg.get('from')}: {msg.get('message')}")
        elif t == "error":
            print(f"[ERROR] {msg.get('message')}")
        else:
            print("[?] ", msg)
    print("[i] Disconnected from server")

def input_loop(sock):
    """Thread: read user commands (PM/DM/EX) and send to server."""
    print("\nCommands: PM (public), DM (direct), EX (exit).")
    while True:
        op = input("Operation [PM/DM/EX]: ").strip().upper()
        if op == "PM":
            text = input("Message: ")
            send_json(sock, {"type": "command", "command": "pm", "message": text})
        elif op == "DM":
            to = input("To (username): ").strip()
            text = input("Message: ")
            send_json(sock, {"type": "command", "command": "dm", "to": to, "message": text})
        elif op == "EX":
            send_json(sock, {"type": "command", "command": "exit"})
            # Let server close; we stop input thread here.
            break
        else:
            print("Unknown operation. Use PM, DM, or EX.")

def main():
    if len(sys.argv) != 3:
        print(f"Usage: python3 {sys.argv[0]} <server_host> <server_port>")
        sys.exit(1)

    server_host = sys.argv[1]
    server_port = int(sys.argv[2])

    username = input("Username: ").strip()
    password = input("Password: ").strip()

    with socket(AF_INET, SOCK_STREAM) as sock:
        sock.connect((server_host, server_port))
        # Send login
        send_json(sock, {
            "type": "command",
            "command": "login",
            "username": username,
            "password": password
        })

        # Start threads
        t_recv = threading.Thread(target=recv_loop, args=(sock,), daemon=True)
        t_recv.start()

        # Input loop runs in main thread so Ctrl+C works nicely
        try:
            input_loop(sock)
        except KeyboardInterrupt:
            pass

        # Close and wait a moment for recv thread to finish printing
        try:
            sock.shutdown(2)
        except OSError:
            pass

if __name__ == "__main__":
    main()
