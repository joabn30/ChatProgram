# server/server.py
# Multithreaded TCP chat server (localhost only) using line-delimited JSON.
# Works on Windows/macOS/Linux. Stores credentials in users.txt (plain text).

import sys
import os
import json
import threading
import socket

HOST = "127.0.0.1"  # bind to localhost only
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, "users.txt")

# username -> (conn, addr)
online = {}
online_lock = threading.Lock()


def load_users():
    users = {}
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or ":" not in line:
                    continue
                u, p = line.split(":", 1)
                users[u] = p
    return users


def save_user(username, password):
    with open(USERS_FILE, "a", encoding="utf-8") as f:
        f.write(f"{username}:{password}\n")


def send_json(conn, obj):
    try:
        conn.sendall((json.dumps(obj) + "\n").encode("utf-8"))
    except OSError:
        pass


def broadcast(obj, exclude_user=None):
    data = (json.dumps(obj) + "\n").encode("utf-8")
    with online_lock:
        targets = list(online.items())
    for user, (c, _) in targets:
        if exclude_user and user == exclude_user:
            continue
        try:
            c.sendall(data)
        except OSError:
            pass


def push_users():
    with online_lock:
        users = list(online.keys())
    broadcast({"type": "users", "users": users})


def handle_client(conn, addr):
    f = conn.makefile("r", encoding="utf-8")
    username = None
    try:
        # Expect first message to be a JSON login command
        first = f.readline()
        if not first:
            return
        try:
            msg = json.loads(first)
        except json.JSONDecodeError:
            send_json(conn, {"type": "error", "message": "Expected JSON login"})
            return

        if msg.get("type") != "command" or msg.get("command") != "login":
            send_json(conn, {"type": "error", "message": "Expected login command"})
            return

        u = (msg.get("username") or "").strip()
        pw = msg.get("password") or ""

        if not u:
            send_json(conn, {"type": "error", "message": "Username required"})
            return

        users_db = load_users()
        if u in users_db:
            if users_db[u] != pw:
                send_json(conn, {"type": "error", "message": "Invalid credentials"})
                return
        else:
            # Register new user
            save_user(u, pw)

        with online_lock:
            if u in online:
                send_json(conn, {"type": "error", "message": "User already logged in"})
                return
            online[u] = (conn, addr)
        username = u

        with online_lock:
            users_list = list(online.keys())
        send_json(conn, {"type": "login_ok", "users": users_list})
        push_users()

        # Handle subsequent commands
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                send_json(conn, {"type": "error", "message": "Bad JSON"})
                continue

            if msg.get("type") != "command":
                send_json(conn, {"type": "error", "message": "Bad message type"})
                continue

            cmd = msg.get("command")
            if cmd == "pm":
                text = msg.get("message", "")
                broadcast({"type": "broadcast", "from": username, "message": text})
            elif cmd == "dm":
                to = msg.get("to", "")
                text = msg.get("message", "")
                with online_lock:
                    target = online.get(to)
                if not target:
                    send_json(conn, {"type": "error", "message": f"{to} not online"})
                else:
                    send_json(target[0], {"type": "direct", "from": username, "message": text})
                    send_json(conn, {"type": "direct", "from": username, "message": f"(sent to {to}) {text}"})
            elif cmd == "exit":
                break
            else:
                send_json(conn, {"type": "error", "message": "Unknown command"})

    finally:
        if username:
            with online_lock:
                online.pop(username, None)
            push_users()
        try:
            conn.close()
        except OSError:
            pass
        print(f"Closed connection from {addr}")


def run_server(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        # Portable on Windows/macOS/Linux; you can remove this line if you prefer
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((HOST, port))
        srv.listen(100)
        print(f"Server listening on {HOST}:{port}")
        while True:
            conn, addr = srv.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()


def main():
    if len(sys.argv) != 2:
        print(f"Usage: python3 {sys.argv[0]} <server_port>")
        sys.exit(1)
    try:
        port = int(sys.argv[1])
    except ValueError:
        print("Port must be an integer.")
        sys.exit(1)
    if not (1024 <= port <= 65535):
        print("Port number must be between 1024 and 65535.")
        sys.exit(1)
    run_server(port)


if __name__ == "__main__":
    main()
