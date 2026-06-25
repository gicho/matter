# Matter Smart Plug Setup & Control Walkthrough

This guide details how to set up the Home Assistant Matter Server in Docker, commission your OSRAM/Ledvance Matter smart plug, and control it via the custom python/bash scripts on your Ubuntu PC.

---

## Files in this Directory

1. **client.py**: A clean client class mapping the Matter WebSocket API to helper functions.
2. **commission.py**: Onboards the plug to the Matter server using the setup code.
3. **control.py**: A CLI utility to turn the plug on/off, toggle, query status, and dump attributes.
4. **matter-plug**: A shell script wrapper that simplifies CLI control for automation and shell scripts.

---

## Step-by-Step Setup Guide

### 1. Launch the Matter WebSocket Server (Docker)

Run the following commands in this directory to start the server:

```bash
# Create directory to persist paired device information
mkdir -p data

# Start the Home Assistant Matter Server
docker run -d \
  --name matter-server \
  --restart=unless-stopped \
  --security-opt apparmor=unconfined \
  -v $(pwd)/data:/data \
  --network=host \
  ghcr.io/home-assistant-libs/python-matter-server:stable --storage-path /data
```

### 2. Install Python Dependencies

Install the required client packages:

```bash
pip3 install python-matter-server
```

*(If you encounter a PEP 668 environment error on Ubuntu, add the `--break-system-packages` flag to install it globally, or install it within a python venv).*

### 3. Retrieve the Setup Code from iOS

1. Open the **Home app** on your iPhone.
2. Long-press your **Smart Plug** -> tap the Settings icon.
3. Scroll down and tap **Turn On Pairing Mode** (under *Other Services*).
4. Copy the **11-digit Setup Code** (e.g., `00549600900`).

*Note: This code expires after 15 minutes.*

### 4. Commission the Plug

Run the commissioning script with your 11-digit setup code:

```bash
python3 commission.py --code <your-11-digit-code>
```

Upon completion, the script will output the assigned **Node ID** (usually `1`).

---

## Controlling the Plug

Make the shell script wrapper executable first:

```bash
chmod +x matter-plug
```

You can now use `matter-plug` in terminal commands or inside bash scripts:

```bash
# Turn ON the plug
./matter-plug on 1

# Turn OFF the plug
./matter-plug off 1

# Toggle the plug state
./matter-plug toggle 1

# Check current power state and real-time metrics
./matter-plug status 1

# Dump all raw attributes currently stored in the server's cache
./matter-plug dump 1

# List all paired Matter devices
./matter-plug list
```

---

## Exploring Matter Attributes on the Plug

Here is a breakdown of the key fields you can read or write on this plug. In Matter, attributes are indexed in the format: **`Endpoint / Cluster ID / Attribute ID`**.

### 1. Control & Switch State (Cluster `6` - OnOff)

These attributes control the plug's relay state and start-up configuration.

| Path | Name | Type | Value | Explanation |
| :--- | :--- | :--- | :--- | :--- |
| **`1/6/0`** | **OnOff** | **Read / Write** | `True` (ON) / `False` (OFF) | **The main switch state.** Writing `True` turns the plug ON; writing `False` turns it OFF. |
| **`1/6/16384`** | **StartUpOnOff** | **Read / Write** | `True` / `False` / `None` | **Power-on recovery state.** Configures what the plug does after losing and regaining power: `True` = Turn ON, `False` = Stay OFF, `None` = Keep last state. |
| `1/6/16385` | **OnTime** | Read Only | `0` | The time (in 1/10ths of a second) the plug will remain ON before automatically turning off. |

### 2. Real-Time Electrical Telemetry (Cluster `144` & `145` - Power & Energy)

These attributes report real-time voltage, current, power usage, and cumulative consumption.

| Path | Name | Type | Value | Explanation |
| :--- | :--- | :--- | :--- | :--- |
| **`1/144/4`** | **RMS Voltage** | Read Only | e.g. `238200` | **RMS AC Voltage** in millivolts (divide by 1000 for Volts, e.g. **238.2 V**). |
| **`1/144/5`** | **RMS Current** | Read Only | e.g. `49` | **RMS AC Current** in milliamperes (divide by 1000 for Amps, e.g. **0.049 A**). |
| **`1/144/8`** | **Active Power** | Read Only | e.g. `5300` | **Active Power Draw** in milliwatts (divide by 1000 for Watts, e.g. **5.3 W**). |
| `1/145/0` | **Energy Imported** | Read Only | `...` | **Cumulative energy consumption** (accumulated total in watt-hours). |

### 3. Device Identification (Cluster `40` - Basic Information)

These attributes report hardware, software, and vendor metadata.

| Path | Name | Type | Value | Explanation |
| :--- | :--- | :--- | :--- | :--- |
| `0/40/1` | **VendorName** | Read Only | `'LEDVANCE'` | The manufacturer name. |
| `0/40/3` | **ProductName** | Read Only | `'LEDVANCE MATTER PLUG EU BK'` | The model identifier. |
| `0/40/8` | **HardwareVersionString** | Read Only | `'1.0'` | Hardware release version. |
| `0/40/10` | **SoftwareVersionString** | Read Only | `'1.1.0'` | Running firmware version. |
| `0/40/15` | **SerialNumber** | Read Only | e.g. `'HMBGG11CP00341'` | The device's physical serial number. |
| `0/40/22` | **RebootCount** | Read Only | e.g. `1` | Number of times the plug has rebooted since its last factory reset. |

### 4. Network & Diagnostics (Cluster `49` & `51`)

Useful for network troubleshooting.

| Path | Name | Type | Value | Explanation |
| :--- | :--- | :--- | :--- | :--- |
| `0/49/1` | **SSID (Network)** | Read Only | e.g. `[{'0': 'TXlJb1Q=', '1': True}]` | The SSID of your Wi-Fi network base64-encoded (`"TXlJb1Q="` decodes to **`MyIoT`**). |
| `0/51/2` | **UpTime** | Read Only | e.g. `53947` | The current uptime in seconds. |
| `0/51/3` | **TotalOperationalHours**| Read Only | e.g. `14` | Cumulative hours the device has been powered on since manufacturing. |
