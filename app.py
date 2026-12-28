#!/usr/bin/env python3
"""Local web interface for GhostTrack's public-information utilities."""

import ipaddress
import json
import re
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import phonenumbers
import requests
from phonenumbers import carrier, geocoder, timezone


HOST = "127.0.0.1"
PORT = 8000
PAGE = Path(__file__).with_name("index.html")
TIMEOUT = 10
PROFILE_SITES = (
    ("Facebook", "https://www.facebook.com/{}"),
    ("Twitter", "https://www.twitter.com/{}"),
    ("Instagram", "https://www.instagram.com/{}"),
    ("LinkedIn", "https://www.linkedin.com/in/{}"),
    ("GitHub", "https://www.github.com/{}"),
    ("Pinterest", "https://www.pinterest.com/{}"),
    ("Tumblr", "https://www.tumblr.com/{}"),
    ("YouTube", "https://www.youtube.com/{}"),
    ("SoundCloud", "https://soundcloud.com/{}"),
    ("Snapchat", "https://www.snapchat.com/add/{}"),
    ("TikTok", "https://www.tiktok.com/@{}"),
    ("Behance", "https://www.behance.net/{}"),
    ("Medium", "https://www.medium.com/@{}"),
    ("Quora", "https://www.quora.com/profile/{}"),
    ("Flickr", "https://www.flickr.com/people/{}"),
    ("Periscope", "https://www.periscope.tv/{}"),
    ("Twitch", "https://www.twitch.tv/{}"),
    ("Dribbble", "https://www.dribbble.com/{}"),
    ("StumbleUpon", "https://www.stumbleupon.com/stumbler/{}"),
    ("Ello", "https://www.ello.co/{}"),
    ("Product Hunt", "https://www.producthunt.com/@{}"),
    ("Telegram", "https://www.telegram.me/{}"),
    ("We Heart It", "https://www.weheartit.com/{}"),
)


class RequestError(Exception):
    """An expected error that can be shown to the user."""


def lookup_ip(value):
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise RequestError("Enter a valid IPv4 or IPv6 address.") from exc

    try:
        response = requests.get(
            f"https://ipwho.is/{address}", timeout=TIMEOUT
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RequestError("The IP lookup service could not be reached.") from exc

    if not data.get("success"):
        raise RequestError(data.get("message") or "No location data was returned.")

    connection = data.get("connection") or {}
    zone = data.get("timezone") or {}
    latitude, longitude = data.get("latitude"), data.get("longitude")
    maps_url = (
        f"https://www.google.com/maps?q={latitude},{longitude}"
        if latitude is not None and longitude is not None
        else None
    )
    return {
        "ip": str(address),
        "type": data.get("type"),
        "country": data.get("country"),
        "country_code": data.get("country_code"),
        "city": data.get("city"),
        "continent": data.get("continent"),
        "continent_code": data.get("continent_code"),
        "region": data.get("region"),
        "region_code": data.get("region_code"),
        "latitude": latitude,
        "longitude": longitude,
        "maps_url": maps_url,
        "postal": data.get("postal"),
        "calling_code": data.get("calling_code"),
        "capital": data.get("capital"),
        "borders": data.get("borders"),
        "is_eu": data.get("is_eu"),
        "flag": (data.get("flag") or {}).get("emoji"),
        "asn": connection.get("asn"),
        "organization": connection.get("org"),
        "isp": connection.get("isp"),
        "domain": connection.get("domain"),
        "timezone": zone.get("id"),
        "timezone_abbr": zone.get("abbr"),
        "is_dst": zone.get("is_dst"),
        "utc_offset": zone.get("utc"),
        "local_time": zone.get("current_time"),
    }


def lookup_phone(value, region):
    if not re.fullmatch(r"[A-Z]{2}", region):
        raise RequestError("Choose a valid two-letter country/region code.")
    if region not in phonenumbers.SUPPORTED_REGIONS:
        raise RequestError("That country/region is not supported.")
    try:
        number = phonenumbers.parse(value, region)
    except phonenumbers.NumberParseException as exc:
        raise RequestError(str(exc)) from exc

    number_type = phonenumbers.number_type(number)
    type_names = {
        phonenumbers.PhoneNumberType.MOBILE: "Mobile",
        phonenumbers.PhoneNumberType.FIXED_LINE: "Fixed line",
        phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed line or mobile",
        phonenumbers.PhoneNumberType.TOLL_FREE: "Toll free",
        phonenumbers.PhoneNumberType.PREMIUM_RATE: "Premium rate",
        phonenumbers.PhoneNumberType.SHARED_COST: "Shared cost",
        phonenumbers.PhoneNumberType.VOIP: "VoIP",
        phonenumbers.PhoneNumberType.PERSONAL_NUMBER: "Personal number",
        phonenumbers.PhoneNumberType.PAGER: "Pager",
        phonenumbers.PhoneNumberType.UAN: "Universal access number",
        phonenumbers.PhoneNumberType.VOICEMAIL: "Voicemail",
    }
    return {
        "location": geocoder.description_for_number(number, "en"),
        "region_code": phonenumbers.region_code_for_number(number),
        "timezones": list(timezone.time_zones_for_number(number)),
        "carrier": carrier.name_for_number(number, "en"),
        "valid": phonenumbers.is_valid_number(number),
        "possible": phonenumbers.is_possible_number(number),
        "international": phonenumbers.format_number(
            number, phonenumbers.PhoneNumberFormat.INTERNATIONAL
        ),
        "mobile_format": phonenumbers.format_number_for_mobile_dialing(
            number, region, with_formatting=True
        ),
        "e164": phonenumbers.format_number(
            number, phonenumbers.PhoneNumberFormat.E164
        ),
        "country_code": number.country_code,
        "original_number": str(number.national_number),
        "national_number": str(number.national_number),
        "type": type_names.get(number_type, "Unknown"),
    }


def username_profiles(value):
    username = value.strip()
    if not username or len(username) > 64:
        raise RequestError("Enter a username between 1 and 64 characters.")
    if any(ord(char) < 32 for char in username):
        raise RequestError("The username contains unsupported characters.")
    encoded = quote(username, safe="")
    profiles = [(name, template.format(encoded)) for name, template in PROFILE_SITES]

    def check(profile):
        name, address = profile
        try:
            response = requests.get(address, timeout=5)
            return {
                "name": name,
                "url": address,
                "found": response.status_code == 200,
                "status": response.status_code,
            }
        except requests.RequestException:
            return {"name": name, "url": address, "found": False, "status": None}

    with ThreadPoolExecutor(max_workers=8) as executor:
        return list(executor.map(check, profiles))


class GhostTrackHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            try:
                body = PAGE.read_bytes()
            except OSError:
                self.send_error(500, "Application page could not be read.")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        query = parse_qs(parsed.query)
        try:
            if parsed.path == "/api/ip":
                value = query.get("ip", [""])[0].strip()
                if not value:
                    raise RequestError("Enter an IP address.")
                if value.lower() == "me":
                    try:
                        response = requests.get("https://api.ipify.org", timeout=TIMEOUT)
                        response.raise_for_status()
                        value = str(ipaddress.ip_address(response.text.strip()))
                    except (requests.RequestException, ValueError) as exc:
                        raise RequestError("Your public IP address could not be fetched.") from exc
                result = lookup_ip(value)
            elif parsed.path == "/api/my-ip":
                try:
                    response = requests.get("https://api.ipify.org", timeout=TIMEOUT)
                    response.raise_for_status()
                    result = {"ip": str(ipaddress.ip_address(response.text.strip()))}
                except (requests.RequestException, ValueError) as exc:
                    raise RequestError("Your public IP address could not be fetched.") from exc
            elif parsed.path == "/api/phone":
                value = query.get("number", [""])[0].strip()
                region = query.get("region", ["ID"])[0].upper()
                if not value:
                    raise RequestError("Enter a phone number.")
                result = lookup_phone(value, region)
            elif parsed.path == "/api/username":
                result = {"profiles": username_profiles(query.get("username", [""])[0])}
            else:
                self.send_json(404, {"error": "Not found."})
                return
        except RequestError as exc:
            self.send_json(400, {"error": str(exc)})
            return

        self.send_json(200, result)

    def log_message(self, _format, *_args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), GhostTrackHandler)
    print(f"GhostTrack is running at http://{HOST}:{PORT} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGhostTrack stopped.")
    finally:
        server.server_close()
