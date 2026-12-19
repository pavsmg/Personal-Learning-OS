# Deploying on a home server (claude.ai web and phone)

How to run the learning-os MCP server on an always-on machine, in Docker,
reachable from claude.ai through Tailscale Funnel, so a study session can
start from the Claude phone app or a browser with the same tools, the same
mistakes database and the same vault (`decisions.md` #87, #88). The files
are in `deploy/`.

## What runs

Three containers in their own Compose project (`learning-os`), sharing
nothing with other projects on the machine (an Immich install, say):

| Container | Does | Can reach | Holds |
|---|---|---|---|
| `tailscale` | Gives the server a public HTTPS address (`https://learning-os.<tailnet>.ts.net`) and forwards it to `mcp` | Tailscale, `mcp` | its login (volume `tailscale-state`) |
| `mcp` | `learning-os-mcp --http`, the 18 tools behind the token | nothing: internal network only, no internet | `mistakes.db`, its backups and exports (volume `data`), session logs (`logs`) |
| `vault-sync` | Clones the vault, then `git pull --ff-only` every 15 minutes | GitHub | the deploy key (read-only on GitHub) |

Every container runs with a read-only filesystem, all Linux capabilities
dropped, no privilege escalation, and memory and process limits. `mcp` and
`vault-sync` run as a non-root user (uid 10001); `mcp` mounts the vault
read-only. No port is opened on the server itself: the only way in is the
Funnel address, and every request there needs the token.

What someone holding the token can do: what the tools allow, which is read
vault notes and add or change learning records. No tool runs commands or
opens arbitrary files. Keep the token as safe as a password; change it
(below) if it leaks.

## Before you start

On the Tailscale admin console (<https://login.tailscale.com/admin>), with
a free account:

1. **DNS** page: turn on **MagicDNS** and **HTTPS Certificates**. Note
   your tailnet's DNS name, like `tail1234.ts.net`.
2. **Access controls**: Funnel must be allowed. New tailnets allow it by
   default; if the logs later say Funnel is not allowed, add to the policy:
   `"nodeAttrs": [{"target": ["autogroup:member"], "attr": ["funnel"]}]`.
3. **Settings > Keys > Generate auth key**: not reusable, not ephemeral.
   Copy it; it's shown once.

On the server: Docker with the Compose plugin (`docker compose version`).

## 1. Get the files and the vault key

```sh
mkdir -p ~/learning-os && cd ~/learning-os
git clone https://github.com/pavsmg/Personal-Learning-OS.git
cd Personal-Learning-OS/deploy

mkdir -p secrets
ssh-keygen -t ed25519 -f secrets/deploy_key -N "" -C "learning-os vault-sync, read-only"
cat secrets/deploy_key.pub
```

Add the printed public key to the vault repository on GitHub: **Settings >
Deploy keys > Add deploy key**, with **Allow write access unchecked**. Then
give the private key to the container's user, and nobody else:

```sh
sudo chown 10001:10001 secrets/deploy_key
sudo chmod 400 secrets/deploy_key
```

## 2. Settings

```sh
cp .env.example .env
chmod 600 .env
# a fresh token, written straight into .env without showing it:
sed -i "s|^MCP_TOKEN=.*|MCP_TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')|" .env
nano .env
```

In the editor, fill in `TS_AUTHKEY` (the auth key), `TS_TAILNET` (e.g.
`tail1234.ts.net`) and `VAULT_REPO` (e.g.
`git@github.com:pavsmg/Knowledge.git`).

## 3. Build and start

```sh
sudo docker compose up -d --build
```

The first build takes a while on a small machine: it installs the
dependencies and runs the whole offline test suite, and a failing test
stops the build. Then check each container:

```sh
sudo docker compose ps                    # all three "Up"
sudo docker compose logs vault-sync       # "vault at <commit>"
sudo docker compose logs tailscale | tail # no errors about Funnel or HTTPS
sudo docker compose logs mcp | tail       # "Uvicorn running on http://0.0.0.0:8765"
```

From any machine, the address must answer, and refuse without the token:

```sh
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://learning-os.<tailnet>.ts.net/mcp   # 401
```

In the Tailscale admin console's **Machines** page, open `learning-os` and
**Disable key expiry**, or it logs out after 180 days.

## 4. Move the database (once)

There must be one `mistakes.db`, the server's, or the record splits in two
(`decisions.md` #87). On the laptop, with no study session open, make a
consistent copy and send it:

```sh
cd ~/Projects/Personal-Learning-OS/backend
uv run python -c "import sqlite3; sqlite3.connect('data/mistakes.db').backup(sqlite3.connect('data/mistakes-move.db'))"
scp data/mistakes-move.db <user>@<server>:~/learning-os/
```

On the server, put it in the `data` volume, owned by the container's user:

```sh
cd ~/learning-os/Personal-Learning-OS/deploy
sudo docker compose stop mcp
sudo docker run --rm -v learning-os_data:/data -v ~/learning-os:/in:ro alpine \
  sh -c 'cp /in/mistakes-move.db /data/mistakes.db && chown 10001:10001 /data/mistakes.db'
sudo docker compose start mcp
```

Back on the laptop, rename the old copy so nothing writes to it by mistake
(keep it as a backup):

```sh
mv data/mistakes.db data/mistakes.db.moved-to-server
```

## 5. Connect the clients

The token is in the server's `deploy/.env`. Avoid pasting it where it's
logged or shared.

**claude.ai (web and phone):** Customize > Connectors > **Add custom
connector**. Name it "Learning OS", and for the URL:

- if the dialog has a **Request headers** section (a beta not every
  account has): `https://learning-os.<tailnet>.ts.net/mcp`, with header
  `Authorization` = `Bearer <token>`;
- otherwise: `https://learning-os.<tailnet>.ts.net/<token>/mcp`. That URL
  is the password.

Then the tutor skill: on the laptop, `cd skills && zip -r
~/learning-os-tutor.zip learning-os-tutor`, and upload the ZIP in
Customize > Skills. In a chat, turn the connector on and ask to be quizzed
on a topic. Connectors and skills set up on claude.ai also work in the
phone app.

**Claude Code on the laptop**, replacing the local stdio server:

```sh
read -rs TOKEN   # paste the token, then Enter; it isn't shown or kept in history
claude mcp remove --scope user learning-os
claude mcp add --scope user --transport http learning-os \
  https://learning-os.<tailnet>.ts.net/mcp --header "Authorization: Bearer $TOKEN"
unset TOKEN
claude mcp list
```

## Running it

| Task | Command (in `deploy/`) |
|---|---|
| Update to the latest code | `git pull && sudo docker compose up -d --build` |
| Logs | `sudo docker compose logs -f mcp` (or `vault-sync`, `tailscale`) |
| Restart | `sudo docker compose restart` |
| Stop / start | `sudo docker compose down` / `sudo docker compose up -d` (volumes are kept; never add `-v`, it deletes them) |
| Copy the backups and exports out | `sudo docker compose cp mcp:/app/backend/data ./data-copy` |
| Change the token | new `MCP_TOKEN` in `.env`, `sudo docker compose up -d`, then update the connector and Claude Code |
| Pull the vault now | `sudo docker compose restart vault-sync` |

The vault reaches the server only through GitHub, so phone sessions see
what has been pushed. New commits show up without a restart: the server
rebuilds its vault index when the clone's commit changes (`decisions.md`
#88).

The maintenance commands run inside the container, e.g.
`sudo docker compose exec mcp learning-os-observations`. The database's
JSON exports and rotating backup are written next to it in the `data`
volume, not committed anywhere; copy them out as above.

Not on the server yet: Language-Lab. `get_language_profile` answers "No
Language-Lab data" until a clone of it is mounted read-only at the
container's `LANGUAGE_LAB_PATH`.

## If something fails

- **`vault-sync` says "clone failed" or "Permission denied (publickey)":**
  the deploy key isn't on the vault repository, or `secrets/deploy_key`
  isn't owned by 10001 (step 1).
- **The `curl` check doesn't connect:** `sudo docker compose logs
  tailscale`. Check that HTTPS Certificates is on and Funnel is allowed
  (Before you start). The first HTTPS request can take a minute while the
  certificate is issued.
- **421 "Invalid Host header":** `TS_TAILNET` in `.env` doesn't match the
  machine's name; the server must be `learning-os.<TS_TAILNET>`. If
  Tailscale named the machine `learning-os-1` (the name was taken), rename
  it in the admin console.
- **`tailscale` keeps restarting with a permission error:** add
  `read_only: false` under its service in `compose.yml` (tailscale's own
  image may need to write somewhere new) and record it here.
