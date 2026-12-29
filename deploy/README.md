# Deploying Sellbird behind Traefik

These files sit one level above the Sellbird checkout on the server:

```
sellbird/
  docker-compose.dev.yml   .env   .dockerignore   backup.sh
  .docker/             Dockerfile, entrypoint.py
  app/                 this repository
```

Sellbird's own code is unchanged. `.docker/entrypoint.py` wraps it.

## What is kept where

| Volume | Folder in the container | Holds |
|---|---|---|
| `sellbird_home` | `/srv/sellbird` | `.env`, `sellbird.yaml`, `sellbird.local.yaml`, `skills/`, `prompts/` |
| `sellbird_data` | `/srv/sellbird/data` | Database, dashboard token, logs, mailbox sign-in |

- New versions update the prompts, skills and config nobody edited. Edited files are kept, and the container log names each one that has a newer version.
- The engine starts again with the container if it was running when the container stopped. After you press Stop, it stays off.
- **Never run `docker compose down -v` here, with any compose file.** The `-v` deletes both volumes.

## Update an existing installation

Run these on the server, in the Sellbird folder. Only step 5 interrupts Sellbird, for about a minute.

1. Keep a way back:

   ```bash
   mkdir -p before && cp -a docker-compose*.yml .docker before/ && docker tag sellbird-sellbird sellbird-sellbird:before
   ```

2. Copy in `docker-compose.dev.yml`, `.dockerignore`, `backup.sh`, `.env.example` and `.docker/` from this folder.

3. Create `.env` from `.env.example` and set `SELLBIRD_DOMAIN` to the public hostname.

4. Build. The running container is not affected:

   ```bash
   docker compose -f docker-compose.dev.yml build
   ```

5. Switch over:

   ```bash
   docker compose -f docker-compose.dev.yml up -d
   ```

6. Replace the old access token, which earlier versions printed in the container log. Everyone needs the new link afterwards:

   ```bash
   docker exec sellbird rm /srv/sellbird/data/dashboard-token && docker compose -f docker-compose.dev.yml restart sellbird
   ```

7. Print the new link when you need it. Treat it like a password:

   ```bash
   docker exec sellbird python /app/entrypoint.py dashboard --url
   ```

## Add the Claude API key

The key is typed at a hidden prompt and saved in the persistent `.env`. Don't put it in a command or in the compose file.

```bash
docker exec -it sellbird python /app/entrypoint.py set-key
```

```bash
docker compose -f docker-compose.dev.yml restart sellbird
```

API use is billed to the key's organization. Set its spend limit, and leave auto-reload off, in the Claude Console first.

Always run Sellbird's commands through the entrypoint, for example `docker exec -it sellbird python /app/entrypoint.py status`. It loads the saved keys.

## Back up

```bash
./backup.sh
```

This writes `backups/sellbird-<time>.tar.gz` and keeps the newest 14. It is safe while Sellbird runs. To run it every night at 02:30, add this with `crontab -e`, using the full path:

```
30 2 * * * /opt/docker/apps/sellbird/backup.sh >/dev/null
```

**Backups contain customer data, mailbox access and API keys.** They are not encrypted. Copy them off the server only through something that encrypts them. Until you do, losing the server loses the backups too.

## Restore

```bash
docker compose -f docker-compose.dev.yml stop sellbird
```

```bash
docker compose -f docker-compose.dev.yml run --rm -T sellbird restore < backups/sellbird-<time>.tar.gz
```

```bash
docker compose -f docker-compose.dev.yml up -d
```

The files that were there before are kept in `data/before-restore-<time>/`. Delete that folder once you're happy: it holds keys too. If restore says Sellbird was cut off while the container is stopped, run:

```bash
docker compose -f docker-compose.dev.yml run --rm --entrypoint rm sellbird /srv/sellbird/data/dashboard.json
```

## Go back to the previous version

The database volume works with both versions.

```bash
cp -a before/docker-compose.yml . && cp -a before/.docker/. .docker/ && docker tag sellbird-sellbird:before sellbird-sellbird
```

The previous version mounted `/root/.claude`, so it needs `HOME` set when you are not root:

```bash
HOME=/root docker compose -f docker-compose.yml up -d --no-build
```

Anything saved in `sellbird_home` stays there for the next update, but the previous version does not read it.
