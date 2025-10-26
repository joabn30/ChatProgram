Chat Server
Description
- Multithreaded server (one thread per client).
- Stores credentials in users.txt as "username:password".
- On login/logout, broadcasts {"type":"users","users":[...]} to all clients.

Requirements
- Python 3.x
- No external packages required (standard library only).
- See requirements.txt.

Run on terminal
  python3 server.py 5050
  (binds to 127.0.0.1:5050)


Protocol (server → client)
- login_ok: {"type":"login_ok","users":[...]}
- users:    {"type":"users","users":[...]}
- broadcast:{"type":"broadcast","from":"alice","message":"hi"}
- direct:   {"type":"direct","from":"bob","message":"hey"}
- error:    {"type":"error","message":"..."}
