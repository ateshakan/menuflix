# The menu on your phone

Status: todo · Opened: 2026-11-30 · Milestone: M3 · Depends on: 011

## Why

Until now everything ran on one computer: the browser and Django, both on your laptop. A guest
uses their own phone. In this issue you open the menu on a real phone, the way a guest would:
scan the table card, read, tap, filter.

There is no server on the internet (SPEC.md §2 #11). Your laptop is the server, and the phone
reaches it over the Wi-Fi they share. Three things stand in the way, and each one teaches you
something about how the web works:

1. `runserver` only listens to your laptop itself.
2. Django refuses requests for an address it doesn't know.
3. The QR code still holds `127.0.0.1`, which on a phone means the phone.

You fix all three with one command and two lines in `.env`. There is no code to write in this
issue: it is about running the app where it will be used, and seeing it work.

## What you'll build

- Your laptop's Wi-Fi address in `.env`, in `DJANGO_ALLOWED_HOSTS` and in `DJANGO_SITE_URL`.
- `runserver` listening on the Wi-Fi, not only on your laptop.
- A new table card, whose QR code opens the menu on a real phone.
- The **Results** section at the end of this issue, filled in, with a photo.

Not in this issue: putting the menu on the internet. When your laptop sleeps or leaves the
Wi-Fi, the menu is gone. "What's next", at the very end, has ideas.

## Before you start

You need:
- Issue 011 merged into your `main`.
- A restaurant and a few dishes in your admin: some with photos, at least one vegan, one sold
  out.
- A phone with a camera.
- The phone and the laptop on the **same Wi-Fi**.

Read:
- SPEC.md §2 #9, #11; §7 (`DJANGO_ALLOWED_HOSTS`, `DJANGO_SITE_URL`).
- `docs/learn/how-a-django-request-works.md`: the trip of one request. Today it starts on a
  phone.
- [Django: `runserver`](https://docs.djangoproject.com/en/6.1/ref/django-admin/#runserver): the
  note about which address it listens on, and how to make it reachable from other computers.
- [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/6.1/ref/settings/#allowed-hosts).

What you use from earlier issues: `.env`, `config/env.py` and `DJANGO_ALLOWED_HOSTS` (001); the
photos, served by `static()` while `DEBUG` is on (004); the menu page, the dish page, sold out,
the diet filter and the allergens (006–010); `SITE_URL`, the admin's QR code and the table card
(011).

Words you'll meet:
- **IP address**: the number that identifies a device on a network, such as `192.168.1.20`:
  four numbers from 0 to 255, with dots between them.
- **Private (LAN) address**: the address the Wi-Fi router gives your laptop. It starts with
  `192.168.`, `10.`, or `172.16.` to `172.31.`, and it works only inside that one network, never
  from the internet. LAN stands for "local area network".
- **`127.0.0.1`**, also called `localhost`: an address that always means "this device". On your
  laptop it is your laptop; on the phone, it is the phone.
- **Port**: the number after the address (`:8000`). It says which program on the computer gets
  the request. `runserver` uses 8000.
- **Host**: the address part of a URL, `192.168.1.20` in `http://192.168.1.20:8000/`. The
  browser sends it with every request, in a line called the `Host` header.
- **Firewall**: a program on your laptop that decides which connections from other devices may
  come in.
- **Hotspot**: your phone sharing its mobile data as a small Wi-Fi network of its own.

### The big picture

```
   the phone                      the Wi-Fi router                your laptop: 192.168.1.20
 +--------------------+         +-------------------+         +----------------------------------+
 | the camera reads   |         | gives each        |         | firewall: may it come in?        |
 | the table card:    | request | device an         | request |   |                              |
 | http://192.168.    | ------> | address, and      | ------> | runserver 0.0.0.0:8000           |
 |   1.20:8000/       |         | passes messages   |         |   (listens on every address)     |
 |                    |  page   | between them      |  page   |   |                              |
 | the browser        | <------ |                   | <------ | Django: is 192.168.1.20 in       |
 | shows the menu     |         |                   |         |   ALLOWED_HOSTS? Then the menu,  |
 +--------------------+         +-------------------+         |   from var/db.sqlite3            |
                                                              +----------------------------------+
```

| Piece | What it is | Step |
|---|---|---|
| **The laptop's Wi-Fi address** | `192.168.1.20` in this issue; yours is different. The router hands it out when the laptop joins the Wi-Fi, and may hand out another one tomorrow. | 1 |
| **`DJANGO_ALLOWED_HOSTS`** | The hosts Django agrees to answer. Your Wi-Fi address joins `127.0.0.1` and `localhost`. | 2 |
| **`DJANGO_SITE_URL`** | The start of the address in the QR code (011). It becomes `http://192.168.1.20:8000`. | 2 |
| **`runserver 0.0.0.0:8000`** | Listens on every address the laptop has, the Wi-Fi one included, instead of only on `127.0.0.1`. | 3 |
| **The firewall** | Asks you, once, whether Python may accept connections from other devices. | 4 |
| **The router** | Passes the messages between the phone and the laptop. Some Wi-Fi networks refuse to; then the phone's hotspot plays the router. | 8 |

Start this issue's branch now, before step 1. The **Git** section at the end lists the
commits to make on the way.

```sh
git switch main && git pull
git switch -c 012-on-your-phone
```

## Steps

Do them in order, and don't skip the checks: most problems come from a skipped one. In this
issue, `192.168.1.20` stands for your laptop's address. Everywhere you see it, type yours.

### 1. Find your laptop's Wi-Fi address

Connect the laptop and the phone to the same Wi-Fi first. Then, in a terminal on the laptop:

**macOS:**

```sh
ipconfig getifaddr en0
```

```text
192.168.1.20
```

It prints your address and nothing else. `en0` is the Wi-Fi on most Macs; if nothing prints,
try `ipconfig getifaddr en1`.

**Windows**, in Git Bash or in cmd:

```sh
ipconfig
```

It prints a block of lines for each network adapter. Find the block whose title says
**Wireless LAN adapter Wi-Fi**, and in it the line that starts with **IPv4 Address**: the four
numbers at the end of that line are your address. Skip the other blocks: an "Ethernet adapter"
that says "Media disconnected", and anything named vEthernet, WSL, VirtualBox or VMware. On a
Windows in another language the labels are translated: look for "IPv4".

**Linux:**

```sh
hostname -I
```

It prints one or more addresses on one line, with spaces between them. The first one is usually
the right one; skip `172.17.0.1` if you have Docker installed (that one is Docker's own
network).

Your address should be a private one, as in "Words you'll meet". If it starts with `169.254.`,
the laptop asked the router for an address and got no answer: it isn't really connected. Join
the Wi-Fi again.

- [ ] You know your laptop's Wi-Fi address.

### 2. Put the address in `.env`

Open `.env`, not `.env.example`: this address belongs to this laptop on this Wi-Fi, and it
changes when either of them does. Change the `DJANGO_ALLOWED_HOSTS` line, and the
`DJANGO_SITE_URL` line you added in 011, so they read (with your address):

```sh
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,192.168.1.20
```

```sh
DJANGO_SITE_URL=http://192.168.1.20:8000
```

- **`DJANGO_ALLOWED_HOSTS`** takes hosts only, with commas between them: no `http://`, no port,
  no `/`. Keep `127.0.0.1` and `localhost`, so the laptop's own address still works.
- **`DJANGO_SITE_URL`** takes the whole start of the address: `http://`, the host and `:8000`,
  with no `/` at the end. The QR code will hold this, plus the menu's path `/` (011).

**Why `ALLOWED_HOSTS`?** With every request, the browser sends the host it was asked to open:
from the phone, `192.168.1.20:8000`. Django compares it with `ALLOWED_HOSTS` and refuses every
host that isn't in the list. On a real site this stops a trick: someone sends requests with a
fake host, and Django builds links from it (in a password reset email, say) that lead to the
attacker's site. Django checks on your laptop too, so this is where you meet the error first.

Without your address in the list, the browser gets a "400 Bad Request": with `DEBUG` on, a
yellow page titled **DisallowedHost at /**. The terminal running `runserver` says why:

```text
Invalid HTTP_HOST header: '192.168.1.20:8000'. You may need to add '192.168.1.20' to ALLOWED_HOSTS.
Traceback (most recent call last):
  ...
django.core.exceptions.DisallowedHost: Invalid HTTP_HOST header: '192.168.1.20:8000'. You may need to add '192.168.1.20' to ALLOWED_HOSTS.
[30/Nov/2026 12:52:19] "GET / HTTP/1.1" 400 68240
```

Django even tells you what to add. Note the difference: the header holds `192.168.1.20:8000`,
with the port; `ALLOWED_HOSTS` wants `192.168.1.20`, without it.

- [ ] `.env` has your address in `DJANGO_ALLOWED_HOSTS` and in `DJANGO_SITE_URL`.

### 3. Listen on the Wi-Fi: `runserver 0.0.0.0:8000`

If the server is running, stop it with `Ctrl+C`: `.env` is read only when the server starts.
Then start it like this:

```sh
uv run python manage.py runserver 0.0.0.0:8000
```

```text
Watching for file changes with StatReloader
Performing system checks...

System check identified no issues (0 silenced).
November 30, 2026 - 12:41:24
Django version 6.1.3, using settings 'config.settings'
Starting WSGI development server at http://0.0.0.0:8000/
Quit the server with CONTROL-C.

WARNING: This is a development server. Do not use it in a production setting. Use a production WSGI or ASGI server instead.
For more information on production servers see: https://docs.djangoproject.com/en/6.1/howto/deployment/
```

- **`127.0.0.1` or `0.0.0.0`?** A laptop has several addresses at once: `127.0.0.1` for
  itself, `192.168.1.20` on the Wi-Fi, maybe another one on a cable. A server chooses which of
  them it listens on. Plain `runserver` listens on `127.0.0.1:8000` only, so it hears requests
  from the laptop itself and nothing else. A request from the phone arrives at
  `192.168.1.20:8000`, where nobody listens, and the phone waits until it gives up. `0.0.0.0`
  means "every address this laptop has".
- **`0.0.0.0` is not an address to visit**: it only tells the server where to listen. In a
  browser, open `http://192.168.1.20:8000/`.
- **Only on a Wi-Fi you trust.** Anyone on the same Wi-Fi can now open your menu, and the login
  page of your admin. At home or in class that is fine; stop the server when you're done. On a
  café's Wi-Fi, use your phone's hotspot instead (step 8).
- **From now on**, start the server this way whenever a phone should see the menu. Plain
  `runserver` still works for the laptop alone.

- [ ] The terminal says `Starting WSGI development server at http://0.0.0.0:8000/`.

### 4. Let the phone in: the firewall

The first time Python listens on the network, your laptop's firewall may ask about it:

- **macOS**: if the firewall is on, a window asks whether "python3.14" (or "Python") may accept
  incoming network connections. Click **Allow**. If the firewall is off, nothing appears and
  there is nothing to do. You find it in System Settings, under Network, then Firewall.
- **Windows**: a "Windows Security Alert" window says that Windows Defender Firewall has blocked
  some features of Python. Tick **Private networks** and click **Allow access**. Then check that
  Windows calls your Wi-Fi private: in Settings, open Network & internet, then Wi-Fi, then your
  network's properties, and set the network profile type to **Private**. Windows 11 makes every
  new network "Public", and on a public network the permission you just gave doesn't apply. Do
  this only on a network you trust, such as your home Wi-Fi or your phone's hotspot.
  Clicked Cancel by mistake? Open Control Panel, then Windows Defender Firewall, then "Allow an
  app or feature through Windows Defender Firewall", and tick Private next to Python.
- **Linux**: desktop Linux usually has no firewall switched on. If `sudo ufw status` says
  `Status: active`, let port 8000 in with `sudo ufw allow 8000/tcp`.

- [ ] The firewall lets Python accept connections, or there was nothing to allow.

### 5. Open it on the laptop first

Before you try the phone, open the new address on the laptop itself. If it fails here, it
fails on the phone too, and the laptop shows you clearer errors.

1. Open `http://192.168.1.20:8000/` in the laptop's browser: the menu.
2. Open `http://192.168.1.20:8000/admin/`. You have to log in again: a browser keeps a login for
   one address, and to the browser this is a different site from `127.0.0.1`.
3. Open **Restaurants**, then your restaurant. Under the QR code, the address now reads
   `http://192.168.1.20:8000/`. The code has changed too: new text, so new squares.
4. Click **Print a table card**. Save it as a PDF as in 011, print it, or keep it open on the
   screen.

- [ ] `http://192.168.1.20:8000/` shows the menu on the laptop.
- [ ] The admin's QR code and the table card show `http://192.168.1.20:8000/`.

### 6. Scan it with the phone

Check that the phone is on the same Wi-Fi as the laptop, not on mobile data. Then open the
phone's camera, point it at the table card (on paper or on the laptop's screen), and tap the
address that appears.

The menu opens on the phone. Look at the terminal on the laptop: each request from the phone
printed a line there, for the page, the CSS and each photo.

This is the moment the QR code from 011 does its job. Remember what it holds, though: the text
`http://192.168.1.20:8000/`, your laptop's address on *this* Wi-Fi. On another network, or on
this one tomorrow, the laptop may get another address, and every printed card then points
nowhere. A "static" QR code is static only for as long as the address is.

Didn't open? Step 7.

- [ ] The phone opened the menu by scanning the table card.

### 7. If the phone can't open it

| Symptom | Cause | Fix |
|---|---|---|
| A page titled **DisallowedHost**, "Invalid HTTP_HOST header" (400 Bad Request). | The address isn't in `DJANGO_ALLOWED_HOSTS`, or it has a typo, or the server was started before you saved `.env`. | Add the host alone (no `http://`, no port) to `DJANGO_ALLOWED_HOSTS` (step 2), then stop and start `runserver`. |
| The phone loads for a long time, then says the site took too long to respond. | Nothing answers at that address: the server listens on `127.0.0.1` only, or the firewall blocks it, or the phone is on mobile data or another Wi-Fi, or the Wi-Fi keeps devices apart. | Start the server with `0.0.0.0:8000` (step 3); allow Python (step 4); check the phone's Wi-Fi. If the laptop opens the address and the phone still can't: step 8. |
| The menu opens, but without its photos (and maybe without its colours). | `DJANGO_DEBUG` isn't `true`: `static()` serves the photos, and `runserver` the CSS, only while `DEBUG` is on (004). Or the photos were uploaded on another computer: `var/` is not in git. | Keep `DJANGO_DEBUG=true` in `.env`, and restart. Upload missing photos again in the admin. |
| The QR code still holds `127.0.0.1`. | `.env` is read when the server starts, and the server wasn't restarted. Or the `DJANGO_SITE_URL` line is missing or misspelt. | Stop the server with `Ctrl+C`, start it again, and reload the admin page. Check the line in `.env`. |
| "This site can't provide a secure connection", and the terminal says "You're accessing the development server over HTTPS, but it only supports HTTP." | The browser asked for `https://`. `runserver` speaks only plain `http://`. | Type `http://` in full. The QR code already holds `http://`, so scanning avoids this. |
| "That port is already in use" when you start the server. | Another `runserver` is still running, perhaps the plain one in another terminal. | Stop it with `Ctrl+C` in its terminal, or close that terminal. |

- [ ] If something went wrong, you found its row and fixed it. (Note it for Results.)

### 8. University or guest Wi-Fi: use your phone's hotspot

University networks such as eduroam, and guest Wi-Fi in cafés and hotels, often keep the
devices on them apart on purpose: each one reaches the internet, but none can reach another.
This is called **client isolation**, and it protects strangers on the same Wi-Fi from each
other. You see it like this: the laptop opens `http://192.168.1.20:8000/` fine, and the phone
times out. Nothing on your laptop can change that.

The way round it: make your own small Wi-Fi with the phone.

1. On the phone, turn on the hotspot. On an iPhone: Settings, Personal Hotspot. On Android:
   Settings, Network & internet, Hotspot & tethering. The names vary a little between phones.
2. Connect the laptop to the phone's Wi-Fi. The phone itself joins nothing: it *is* the
   network now, router included.
3. Find the laptop's address again (step 1). It has changed: an iPhone hotspot gives addresses
   like `172.20.10.2`, and Android phones have ranges of their own.
4. Put the new address in both lines of `.env` (step 2).
5. Stop the server with `Ctrl+C` and start it again with `0.0.0.0:8000` (step 3).
6. Open the admin at the new address (log in again), then your restaurant. The QR code has
   changed, because the address in it has. Open a new table card and scan it.

On the hotspot, the menu travels only between the phone and the laptop. But the laptop's other
traffic (updates, cloud sync) now uses the phone's mobile data: turn the hotspot off when you're
done.

- [ ] The phone opened the menu, on the shared Wi-Fi or on its own hotspot. (Note which one for
      Results.)

### 9. A walk through the menu on the phone

Now be a guest. On the phone:

- [ ] The text is readable without zooming, and nothing is wider than the screen: no scrolling
      sideways. (That is the `viewport` line in `base.html`, 001.)
- [ ] Each price stays on one line, next to its dish.
- [ ] Tap a dish name: its page opens, with the big photo and the allergens. "Back to the menu"
      takes you back to the dish's category.
- [ ] Tap **Vegan** in the diet filter: only vegan dishes. Then tap **All**.
- [ ] On the laptop, in the admin, mark a dish as sold out. Reload the menu on the phone: the
      dish is greyed out and says "Sold out". Mark it available again.
- [ ] If your restaurant has a phone number, tap it at the bottom of the menu: the phone offers
      to call it (the `tel:` link from 006).
- [ ] Turn the phone sideways: the menu still fits.

Something looks wrong on the phone? Write it down for Results. Fixing it would make a good first
issue of your own ("What's next").

### 10. The quality gate

Your `.env` now holds a Wi-Fi address. The tests don't care:

```sh
scripts/check.sh
```

```text
All checks passed!
34 files already formatted
...
tests/config/test_settings.py ......                                     [100%]

============================= 105 passed in 4.76s ==============================
```

They don't depend on `.env`, thanks to 011: the admin test fixes `SITE_URL` itself, and the
settings tests load the settings in a fresh Python with variables of their own. (Django's test
client sends its own host, `testserver`, which the tests allow by themselves.)

- [ ] `scripts/check.sh` passes with your Wi-Fi address in `.env`.

### 11. Write down what happened

Fill in **Results** below. The problems you met are the most useful part: you'll meet them again
each time you show the menu on another network.

Take the photo: the phone showing the menu, next to the table card. Send it to the laptop and
save it as `issues/012-on-your-phone.jpg`. Keep it under about 1 MB: a photo straight from a
phone is often 3 to 5 MB, and git keeps every version of a file forever. To shrink it, on a Mac
open it in Preview, then Tools, Adjust Size; on Windows, open it in Photos and choose Resize
image.

- [ ] Results filled in, and the photo saved.

## Done when

- [ ] `.env` has your Wi-Fi address in `DJANGO_ALLOWED_HOSTS` and `DJANGO_SITE_URL`; the code
      and `.env.example` are unchanged.
- [ ] `runserver 0.0.0.0:8000` serves the menu at `http://<your address>:8000/` on the laptop.
- [ ] The admin's QR code and the table card hold that address.
- [ ] A real phone opened the menu by scanning the table card, and you walked through it
      (step 9).
- [ ] Results are filled in, with the photo.
- [ ] `scripts/check.sh` passes.
- [ ] This issue's tasks are ticked and its `Status:` line says done.

## Git

There is no code to change: the address lives in `.env`, and git ignores `.env`. This branch
holds the ticked boxes, the Results and the photo.

```sh
git switch main && git pull
git switch -c 012-on-your-phone    # already done before step 1
```

Suggested commits:
1. `Add the photo of the menu on a phone`
2. `Close 012 with the phone results`

Run `git status` before each commit: `.env` must never appear in it. Open a pull request in
your fork (base: your fork's `main`, not the original repository) titled "The menu on your
phone", with the photo in the description. `docs/workflow/git.md` has every step.

## Watch out

- **Never put your Wi-Fi address in `.env.example` or in the code.** It belongs to this laptop
  on this network. `.env` is its place, and git ignores it. (Writing it in Results is fine: a
  private address means nothing outside your Wi-Fi.)
- **`.env` is read once, when the server starts.** After every change to it: `Ctrl+C`, then
  `runserver 0.0.0.0:8000` again.
- **The address changes.** Another Wi-Fi, the hotspot, or the same Wi-Fi tomorrow can give the
  laptop a new address. Then it's step 1 again, `.env` again, and a new table card.
- **Keep `DJANGO_DEBUG=true`.** Switching it off doesn't turn the laptop into a real server: the
  photos and the CSS disappear, and Django then refuses to start without a `DJANGO_SECRET_KEY`.
- **`0.0.0.0` opens your laptop to the whole Wi-Fi.** Use it only on a network you trust, stop
  the server when you're done, and give your superuser a real password: anyone on the Wi-Fi can
  reach the admin's login page.
- **`http://`, not `https://`.** `runserver` has no certificate. Some browsers try `https://`
  first when you type an address by hand, so type `http://` in full.
- **Logged out at the new address?** That's normal. A browser keeps a login per address, and
  `127.0.0.1` and `192.168.1.20` are two different sites to it.

## Further reading

- [MDN: What is a URL?](https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/What_is_a_URL):
  the parts of an address (scheme, host, port, path), the same parts you put in `.env`.
- [MDN: The `Host` header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Host):
  what the browser sends with every request, and what `ALLOWED_HOSTS` checks.
- [Wikipedia: Private network](https://en.wikipedia.org/wiki/Private_network): the `192.168.`,
  `10.` and `172.16.` ranges, and why they don't work from the internet.
- [Wikipedia: localhost](https://en.wikipedia.org/wiki/Localhost) and
  [0.0.0.0](https://en.wikipedia.org/wiki/0.0.0.0): "this device", and "every address" for a
  server that listens.
- [Django: `ALLOWED_HOSTS`](https://docs.djangoproject.com/en/6.1/ref/settings/#allowed-hosts)
  and [Host header validation](https://docs.djangoproject.com/en/6.1/topics/security/#host-header-validation):
  the setting, and the attack it protects a real site from.
- [Django: `runserver`](https://docs.djangoproject.com/en/6.1/ref/django-admin/#runserver):
  addresses, ports, and why it is for development only.
- [Django: Serving files uploaded by a user during development](https://docs.djangoproject.com/en/6.1/howto/static-files/#serving-files-uploaded-by-a-user-during-development):
  the `static()` line from 004, and why it works only while `DEBUG` is on.
- [Microsoft: Essential network settings and tasks in Windows](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/essential-network-settings-and-tasks-in-windows),
  the part "Find your IP address": the same address, found in Settings instead of `ipconfig`,
  and how to make a network private.
- [DENSO WAVE: About QR Code](https://www.qrcode.com/en/about/): from the company that invented
  QR codes, what they can hold and how much.
- [Wikipedia: eduroam](https://en.wikipedia.org/wiki/Eduroam): the university Wi-Fi you may be
  on, with one login that works at universities in many countries. Networks like it often keep
  their devices apart, which is why step 8 exists.

## Results

Fill this in when you are done. No passwords.

- Laptop's address: `…`
- Network: home Wi-Fi, university Wi-Fi, or the phone's hotspot? If the first one you tried
  didn't work, which one was it, and what happened?
- Laptop and system: …
- Phone (model, iOS or Android version) and browser: …
- Problems met, and how you solved them:
  1. …
- What looked wrong on the phone (step 9), if anything: …
- Photo: `![The menu on my phone, next to the table card](012-on-your-phone.jpg)`

## What's next

That's the whole menu: built in the admin, read on a phone. If you want to keep going, here are
some ideas, not tasks. The menu in several languages, with a switch at the top. A dish of the
day, ticked in the admin and shown first. Putting it on a real server with a domain name that
never changes, so the table card is printed once for good; that is a course of its own, with
HTTPS and a production web server instead of `runserver`. It's your fork, so keep building: add
the ideas as new issues of your own in `issues/`, in the same format.
