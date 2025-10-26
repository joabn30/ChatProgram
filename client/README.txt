Chat Program Client (Python 3, TCP, JSON)

Requirements
- Python 3.x
- No external packages required (standard library only).
- See requirements.txt.

Run on a termianal
  python3 client.py 127.0.0.1 5050

How to use:
- On start, enter username and password.
- Commands: PM (broadcast), DM (direct), EX (exit).
  PM: prompts for a message; sends to all.
  DM: prompts for target username and message.
  EX: cleanly exits.

Testing multiple clients
- Start the server: python3 server.py 5050
- Open two terminals and run the client in each.
- Login with different usernames; try PM and DM between them.
