"""The built-in station: WXJ85, Clarksburg WV (162.55 MHz). nwr_config.json only has to hold what you want to change."""

TOWNS = [  # (name, lat, lon, read current conditions?)  one town per county covered
    ("Clarksburg", 39.2806, -80.3445, True), ("Fairmont", 39.4851, -80.1426, True), ("Elkins", 38.9262, -79.8467, True),
    ("Weston", 39.0384, -80.4670, False), ("Buckhannon", 38.9984, -80.2323, False), ("Philippi", 39.1534, -80.0420, False),
    ("Grafton", 39.3412, -80.0159, False), ("Kingwood", 39.4701, -79.6840, False), ("Middlebourne", 39.4946, -80.8987, False),
    ("New Martinsville", 39.6445, -80.8579, False), ("West Union", 39.2967, -80.7743, False), ("Harrisville", 39.2073, -81.0420, False),
]

DEFAULTS = {
    "station_name": "Clarksburg, West Virginia",
    "callsign": "W X J 85",
    "frequency": "162.55",
    "intro": "This is the DeerNWR weather radio simulator for station {callsign}, {station}, on {frequency} megahertz.",
    "same_callsign": "KRLX/NWS",
    # Barbour, Doddridge, Harrison, Lewis, Marion, Preston, Randolph, Ritchie, Taylor, Tyler, Upshur, Wetzel
    "same_codes": ["054001", "054017", "054033", "054041", "054049", "054077", "054083", "054085", "054091", "054095",
                   "054097", "054103"],
    "places": [{"name": n, "lat": la, "lon": lo, "conditions": c} for n, la, lo, c in TOWNS],
    "forecast_periods": 3,
    "voice": "Paul",
    "tts_command": r"C:\Users\Tankhunter360\Desktop\speachify\bin\spfy_dumpwav.exe",           # Speechify: full path to spfy_dumpwav.exe (for Tom)
    "tts_balcon": "",            # Balabolka balcon.exe path, for RealSpeak Tom (SAPI 4); set this to use it before Speechify
    "tts_balcon_args": "",       # e.g. "-s 2" = a bit faster (-10..10)
    "tts_balcon_speed": 0,       # -10 slowest .. 10 fastest
    "tts_balcon_volume": 100,    # 1..100; lower it if Tom distorts
    "tts_balcon_chunk": 400,     # longest piece of text per request; shorter = fewer glitches
    "tts_balcon_voice": "ScanSoft Tom_Full_22kHz",
    "tts_python": "",            # 32-bit python.exe (with pyttsx3) for 32-bit voices like VoiceText Paul; blank = normal
    "tts_server": r"C:\Users\Tankhunter360\Desktop\speachify\bin\Speechify.exe",            # Speechify: full path to Speechify.exe (started for you if not running)
    "rate": 150,
    "tone_seconds": 8,
    "update_minutes": 15,
    "alert_poll_seconds": 30,
    "local_audio": True,
    "audio_device": "",
    "icecast": {"host": "", "port": 8000, "mount": "wxj85", "user": "source", "password": "", "kbps": 128,
                "name": "WXJ85 Clarksburg (DeerNWR simulator)"},
}
