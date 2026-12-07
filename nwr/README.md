# DeerNWR (prototype)

A NOAA Weather Radio **style** simulator. It reads real conditions and forecasts from the National Weather Service
(api.weather.gov) in a loop, and when a warning for your area appears it interrupts with the SAME header, the
1050 Hz tone, the message and the EOM - like a weather radio transmitter. Output goes to your speakers and/or an
Icecast stream. Hobby / online use only: never feed it into a broadcast or over-the-air path.

This is a first version for **one station**. It reuses DeerDec's SAME, voice and Icecast code.

## The station
WXJ85, Clarksburg WV, 162.55 MHz is built in: the 12 counties it covers (Barbour, Doddridge, Harrison, Lewis, Marion,
Preston, Randolph, Ritchie, Taylor, Tyler, Upshur, Wetzel), one town per county for the forecasts, and current conditions
for Clarksburg, Fairmont and Elkins. The list is in `nwrlib/defaults.py`.

## Run (Windows)
1. `setup.bat` - installs the packages and makes a small `nwr_config.json` (it opens it so you can set Icecast).
2. `record-test.bat` - makes `test.wav`: one trip round the cycle with no real-time wait. Listen to it first.
3. `start.bat` - runs the station until you close the window or press Ctrl+C.

By hand: `pip install -r requirements.txt`, then `python nwr.py` or `python nwr.py --record test.wav`.

## nwr_config.json (optional - only what you want to change)
Anything in it replaces the built-in value. Handy keys:
- `voice` - part of a Windows voice name (`Paul`, `Tom`...). `rate` - speed. `tone_seconds` - length of the 1050 Hz tone.
- `intro` - first line of each cycle (`{station}`, `{callsign}`, `{frequency}` are filled in).
- `forecast_periods` - how many forecast periods to read per zone (default 3). `update_minutes`, `alert_poll_seconds`.
- `local_audio` - play on this PC (needs `sounddevice`); `icecast` - host, port, mount, user, password (needs ffmpeg).
- `same_callsign` - the station ID in the SAME header (8 characters, `KRLX/NWS`).
- `places`, `same_codes` - to build a different station (see `nwr_config.example.json`, a copy of the built-in settings).

## Speechify Tom (the old NOAA Weather Radio voice)
Tom only exists as a 32-bit Windows voice, which Python cannot see, so DeerDec runs Speechify's own command-line tool instead.
1. Get the patched Speechify package (see its README), extract it (for example to `C:\Speechify`) and run `BalRegisterVoice.bat` once as administrator.
2. Run `python patch_speed.py` inside its `bin` folder once (with Speechify.exe stopped). Without it every message takes about 40 seconds to voice, which is far too slow for a live alert.
3. Tom is already the default: DeerNWR is preset to `C:\Users\Tankhunter360\Desktop\speachify\bin`. If Speechify lives elsewhere, set `tts_command` (spfy_dumpwav.exe) and `tts_server` (Speechify.exe) in `nwr_config.json` (double backslashes). DeerNWR starts the server itself if it is not running.
To change the Speechify voice, edit `config\SWIttsConfig.xml` in that folder and restart Speechify.exe. Leave the path blank to go back to the normal Windows voices.


Warnings and watches with an EAS code interrupt the cycle: SAME header x3, 1050 Hz tone, the NWS wording read by the
voice, EOM x3. **Special Weather Statements** are read in the cycle with no header and no tone. Alerts already active
when you start are not toned again, but they are read at the start of every cycle.

## RealSpeak Tom (ScanSoft Tom_Full_22kHz)
This is a SAPI 4 voice, which Python cannot see. Use Balabolka's console tool: put `balcon.exe` somewhere, then in `nwr_config.json` set
`"tts_balcon": "C:\\Balabolka\\balcon.exe"` and `"tts_balcon_voice": "ScanSoft Tom_Full_22kHz"`. When `tts_balcon` is set it is used before Speechify.

## Choosing the voice
Set `"tts_engine"` in `nwr_config.json` to `"Default"` (the Windows voice in `"voice"`), `"Balabolka"` or `"Speechify"`. If you leave it out, DeerNWR uses Balabolka when `tts_balcon` is set, else Speechify when `tts_command` is set, else the Windows voice.
