# GhostTrack

GhostTrack is a small local web app for public-information lookups. It provides the original IP lookup, public-IP display, phone-number metadata, and username profile checks through a browser interface. The original terminal program remains available as `python3 GhostTR.py`.

## Run it

1. Install Python 3.
2. Install the existing Python dependencies:

   ```bash
   pip3 install -r requirements.txt
   ```

3. Start the app from this folder:

   ```bash
   python3 app.py
   ```

4. Open <http://127.0.0.1:8000> in your browser. Press `Ctrl+C` in the terminal to stop it.

The app binds to `127.0.0.1`, so its web interface is available only on the same computer. IP lookups use the ipwho.is and ipify public services and need an internet connection. Phone details are derived from the public numbering plan database included in `phonenumbers`. Username checks request public profile pages and treat HTTP 200 responses as a match; platform blocking and redirects can make these checks inaccurate.

Use the tools lawfully and with respect for privacy. IP geolocation is approximate and does not reveal a person's precise or live location. Phone-number metadata does not identify the subscriber or locate a phone.

## Original terminal interface

The original menu-based program remains unchanged:

```bash
python3 GhostTR.py
```

Original project and author: [HunxByts/GhostTrack](https://github.com/HunxByts/GhostTrack), by [HunxByts](https://github.com/HunxByts).
