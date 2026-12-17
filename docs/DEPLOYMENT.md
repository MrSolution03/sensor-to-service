# Put the course on your VPS

For a Linux server that already runs Nginx. Every command runs on the server, as a user who may use Docker.

You need: Docker Engine with the Compose plugin ([official instructions](https://docs.docker.com/engine/install/)), git, Nginx, certbot, and the DNS record of `iot-sts.api.onpointdev.site` (type A, the address of the server). Check it with `dig +short iot-sts.api.onpointdev.site`.

The containers publish only one port, `127.0.0.1:8010`. Nobody outside can reach it, or the database.

## 1. Get the code and set the passwords

```bash
git clone https://github.com/MrSolution03/sensor-to-service.git
cd sensor-to-service
cp .env.example .env && chmod 600 .env
openssl rand -hex 24      # run it twice: one password for each line
nano .env
```

In `.env`:

```bash
POSTGRES_PASSWORD=first password
COURSE_DB_PASSWORD=second password
APP_PORT=8010
API_COPIES=2
ALLOW_REGISTRATION=true
ENVIRONMENT=production
ALLOWED_HOSTS=iot-sts.api.onpointdev.site,localhost
```

`curl -I localhost:8010` must say "Connection refused". If something answers, another program uses this port: choose a different `APP_PORT`.

Keep a copy of the passwords in your password manager.

## 2. Start

```bash
scripts/deploy.sh
docker compose ps
```

The first build takes some minutes. At the end you see `DEPLOYED` and all services are `healthy`.

## 3. Nginx and HTTPS

```bash
sudo cp deploy/nginx-vps.conf /etc/nginx/sites-available/sensor-to-service
sudo ln -s /etc/nginx/sites-available/sensor-to-service /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d iot-sts.api.onpointdev.site
```

`nginx -t` comes first: a mistake would also stop your other sites. If `APP_PORT` is not 8010, change it in the new file before you reload Nginx.

**Sign-in needs HTTPS.** With `ENVIRONMENT=production` the browser sends the sign-in cookie only over HTTPS. Over plain HTTP you would be signed out at once.

**Cloudflare:** set this record to "DNS only" (grey cloud). The name has two levels below the domain, and the free certificate of Cloudflare covers only one.

## 4. Check

```bash
curl https://iot-sts.api.onpointdev.site/api/health/ready      # {"status":"ok"}
```

1. Open the site, create your account, finish one lab and wait for "Saved to your account".
2. Sign in on your phone. The lab must be there.
3. `docker compose down && docker compose up -d`, then load the page again. The lab must still be there.
4. When all accounts exist, set `ALLOW_REGISTRATION=false` and run `docker compose up -d`.

**Never run `docker compose down -v`.** The `-v` deletes the database volume with all progress.

## New version

```bash
git pull && scripts/deploy.sh
```

The script makes a backup, builds, updates the tables, starts the new version and checks it. If it is not healthy within two minutes, the old version comes back.

## Backup and restore

```bash
scripts/backup.sh                              # saves to backups/ and checks the file
scripts/verify_restore.sh                      # restores into a temporary database and compares
scripts/restore.sh backups/course-....dump     # replaces the live data, after you confirm
```

Every night at 02:30, with `crontab -e`:

```
30 2 * * * cd /home/YOU/sensor-to-service && scripts/backup.sh >> backups/backup.log 2>&1
```

A backup on the same server does not survive the loss of the server. Install `rclone` and `age`, then set `BACKUP_REMOTE` and `BACKUP_AGE_RECIPIENT` in `.env`. The script then encrypts each file and copies it away.

## More visitors

| Step | How | When |
|---|---|---|
| More API copies | `API_COPIES=4`, then `docker compose up -d` | The processor is busy with `api` |
| Larger server | More memory and processors | The server as a whole is busy |
| Database on its own server | Point `DATABASE_URL` in `compose.yml` to it | `db` needs most of the resources |

Each API copy opens up to 10 database connections, and PostgreSQL allows 100 by default. So stay below 9 copies, or lower `DB_POOL_SIZE`.

All of this runs on one server. If the server is off, the site is off. Learners can still read pages that are already open, and their work is sent when the site returns.

## Problems

| You see | Do this |
|---|---|
| `502 Bad Gateway` | `docker compose ps`, then `docker compose logs --tail 50 web api` |
| "Invalid host header" | Add the name to `ALLOWED_HOSTS`, then `docker compose up -d` |
| Signed out after every click | The page is not on HTTPS, or Nginx does not send `X-Forwarded-Proto` |
| `api` says "password authentication failed" | The passwords in `.env` were changed after the first start. The old ones are still in the database |
| Somebody forgot the password | `docker compose exec api python -m app.cli reset-password EMAIL` |
| List of accounts | `docker compose exec -T api python -m app.cli users` |
