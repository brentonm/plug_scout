# Deploying Plug Scout to the cPanel host

Plug Scout is static files. The host serves them at `https://apps.brentonm.com/plugscout`, next to the
fabscout app. A cron job pulls `main` every 15 minutes and rebuilds the site only when `main` changed.
A failed pull or build leaves the live site untouched.

You need cPanel Terminal (or SSH) once, then nothing.

## 1. Find the web folder
cPanel, **Domains**: note the **Document Root** of `apps.brentonm.com` (often `~/apps.brentonm.com` or
`~/public_html/apps`). The site goes in a `plugscout` folder inside it. The fabscout Python app owns
`/fabscout` only, so `/plugscout` does not clash. If the root differs from
`~/apps.brentonm.com`, set `PLUGSCOUT_WEBROOT` in step 4.

## 2. Give the server read access to this private repo
Use a separate key from fabscout's. In the server terminal:

    ssh-keygen -t ed25519 -f ~/.ssh/plugscout_deploy -N "" -C "plugscout server"
    cat ~/.ssh/plugscout_deploy.pub

On GitHub: repository `plug_camper`, Settings, Deploy keys, Add deploy key. Paste the line. Leave
**Allow write access** unticked. Then add a host alias so both keys work side by side:

    printf 'Host github-plugscout\n  HostName github.com\n  IdentityFile ~/.ssh/plugscout_deploy\n  IdentitiesOnly yes\n' >> ~/.ssh/config
    chmod 600 ~/.ssh/config
    ssh -T git@github-plugscout

A message saying you are authenticated (even "no shell access") means it works.

## 3. Clone the repo
    git clone -b main git@github-plugscout:brentonm/plug_camper.git ~/plug_camper

## 4. First run, by hand
    bash ~/plug_camper/deploy/plugscout_sync.sh
    cat ~/plugscout-logs/sync.log

Expect a line `deployed <commit> to ...`. Open `https://apps.brentonm.com/plugscout/`. If the web
folder is elsewhere, run it as `PLUGSCOUT_WEBROOT=/path/to/plugscout bash ~/plug_camper/deploy/plugscout_sync.sh`.
`python3` must be version 3.6 or newer (the server default is fine).

## 5. Schedule it
cPanel, **Cron Jobs**, add every 15 minutes (`*/15 * * * *`):

    /bin/bash $HOME/plug_camper/deploy/plugscout_sync.sh

If you set `PLUGSCOUT_WEBROOT`, put it in front of the command in the cron line.

## Updating the data
`data/campgrounds.json` is committed. Rebuild it with `python3 -m plugcamper.pipeline`, commit it to
`main`, and the server picks it up within 15 minutes.

## If something is wrong
`~/plugscout-logs/sync.log` shows each run: `pull failed` (deploy key or network), `build failed`
(bad data file), or `up to date`. Delete `~/plugscout-logs/last-sha` to force a rebuild.
