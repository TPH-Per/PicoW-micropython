# IoT Pharmaceutical Storage Monitoring System

A Raspberry Pi Pico W-based environmental monitoring system for pharmaceutical storage facilities. This device monitors temperature and humidity to ensure optimal storage conditions and alerts staff to potentially hazardous conditions that could compromise drug quality.

## Table of Contents
- [Overview](#overview)
- [Features](#features)
- [Hardware Requirements](#hardware-requirements)
- [Software Dependencies](#software-dependencies)
- [Installation](#installation)
- [Configuration](#configuration)
- [Operation](#operation)
- [Web Interface](#web-interface)
- [API Endpoints](#api-endpoints)
- [Threshold Settings](#threshold-settings)
- [LED Indicators](#led-indicators)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Overview

This project creates a standalone wireless monitoring station that measures ambient temperature and humidity in pharmaceutical storage areas. It operates in Access Point (AP) mode, allowing users to connect directly to the device's Wi-Fi network and access real-time environmental data through a built-in web interface.

The system is specifically calibrated for pharmaceutical storage requirements and provides visual and digital alerts when environmental conditions approach or exceed acceptable thresholds.

## Features

- **Wireless Standalone Operation**: Creates its own Wi-Fi network (AP mode)
- **Real-time Environmental Monitoring**: Continuously tracks temperature and humidity
- **Visual Status Indicators**: Dual LED system for immediate status feedback
- **Web-based Dashboard**: Interactive UI for monitoring conditions
- **JSON API**: Machine-readable endpoint for integration
- **Automatic Alerts**: Visual warnings for hazardous conditions
- **Error Handling**: Robust sensor failure detection and reporting
- **Responsive Design**: Mobile-friendly web interface

## Hardware Requirements

- Raspberry Pi Pico W
- DHT11 Temperature/Humidity Sensor
- 2x LEDs (different colors recommended)
- 2x 220Ω Resistors
- Breadboard (optional)
- Jumper wires
- Micro USB cable for power

### Wiring Diagram

| Component | Pico W Pin |
|-----------|------------|
| DHT11 Data | GP2 (Pin 4) |
| Product Hazard LED | GP15 (Pin 20) |
| Onboard LED | Internal |
| Power | 3.3V and GND pins |

## Software Dependencies

All dependencies are part of the standard MicroPython installation on the Pico W:
- `network` - For Wi-Fi management
- `uasyncio` - Asynchronous task handling
- `machine` - Hardware control
- `dht` - DHT sensor library
- `json` - JSON data formatting
- `time` - Time management

## Installation

1. Install MicroPython on your Raspberry Pi Pico W:
   - Download the latest MicroPython UF2 file for Raspberry Pi Pico W from [micropython.org](https://micropython.org/download/rp2-pico-w/)
   - Connect the Pico W while holding the BOOTSEL button
   - Drag and drop the UF2 file to the RPI-RP2 drive that appears

2. Upload the code:
   - Copy the [main.py](main.py) file to the Pico W using your preferred tool (Thonny, VS Code with Pico-W-Go extension, etc.)

3. Power cycle the device:
   - Disconnect and reconnect power to the Pico W
   - The device will automatically start and create its Wi-Fi network

## Configuration

All configuration parameters are located at the top of [main.py](main.py):

### Network Settings
```python
AP_SSID = "PicoPharma"      # Wi-Fi network name
AP_PASS = "12345678"        # Password (minimum 8 characters)
```

### Sensor Settings
```python
READ_PERIOD_S = 2           # Seconds between sensor readings (min 2 for DHT11)
BLINK_MS = 150              # LED blink speed for fire alert
```

### Threshold Values
```python
THRESH_SAFE_T_MAX = 25.0    # Maximum safe temperature (°C)
THRESH_SAFE_H_MAX = 60.0    # Maximum safe humidity (%RH)
THRESH_FIRE_T     = 55.0    # Fire alert temperature (°C)
THRESH_FIRE_H     = 90.0    # Fire alert humidity (%RH)
```

### Hardware Pins
```python
DHT_PIN = 2                 # Data pin for DHT sensor
LED_PRODUCT_PIN = 15        # External LED for product hazard warning
```

## Operation

After powering on the device:
1. The Pico W will create a Wi-Fi access point named "PicoPharma"
2. Connect to this network using the password configured in [AP_PASS](main.py#L6)
3. Open a web browser and navigate to `http://192.168.4.1`
4. The dashboard will automatically refresh every 3 seconds

The device continuously monitors environmental conditions and updates its status indicators accordingly.

## Web Interface

The web interface provides a real-time dashboard showing:
- Current temperature and humidity readings
- System status (Normal, Product Hazard, Fire Alert, Sensor Error)
- Last update timestamp
- Recent error information
- Error counter

The interface is responsive and works on both desktop and mobile devices. Data automatically refreshes every 3 seconds without requiring a page reload.

## API Endpoints

### Main Dashboard
```
GET /
```
Returns the main HTML dashboard page.

### JSON Data Endpoint
```
GET /json
```
Returns current sensor data and system status in JSON format:
```json
{
  "temp": 23.5,
  "hum": 55.0,
  "mode": "BÌNH THƯỜNG",
  "updated": 1678901234,
  "err": null,
  "err_count": 0,
  "ok_streak": 12
}
```

Fields:
- `temp`: Temperature in Celsius (null if sensor error)
- `hum`: Humidity percentage (null if sensor error)
- `mode`: Current system status
- `updated`: Unix timestamp of last successful reading
- `err`: Latest error message (null if no error)
- `err_count`: Consecutive error count
- `ok_streak`: Consecutive successful readings

## Threshold Settings

The system uses four threshold levels to determine status:

| Condition | Temperature | Humidity | Status |
|-----------|-------------|----------|--------|
| Normal | < 25.0°C | < 60.0%RH | Green indicator |
| Product Hazard | ≥ 25.0°C or ≥ 60.0%RH | ≥ 25.0°C or ≥ 60.0%RH | Yellow indicator |
| Fire Alert | ≥ 55.0°C or ≥ 90.0%RH | ≥ 55.0°C or ≥ 90.0%RH | Rapid blinking red |
| Sensor Error | N/A | N/A | Off indicators |

These thresholds follow pharmaceutical storage guidelines but can be adjusted in the configuration section of [main.py](main.py).

## LED Indicators

The device uses two LEDs to provide immediate visual feedback:

1. **Onboard LED (Fire Alert)**:
   - Solid OFF: Normal conditions or sensor error
   - Rapid Blinking: Fire alert condition (>55°C or >90%RH)

2. **External LED (Product Hazard)**:
   - Solid OFF: Normal conditions
   - Solid ON: Product hazard condition (25-55°C or 60-90%RH)
   - Solid ON (with blinking onboard LED): Fire alert condition

## Troubleshooting

### Cannot Connect to Wi-Fi Network
- Ensure the device is powered on (LED activity should be visible)
- Check that you're connecting to the correct SSID ("PicoPharma" by default)
- Verify the password matches your [AP_PASS](main.py#L6) setting
- Try rebooting the device

### Web Interface Not Loading
- Confirm you're accessing `http://192.168.4.1`
- Check that you're connected to the device's Wi-Fi network
- Try refreshing the page or clearing your browser cache

### Sensor Readings Show "--.-"
- Check physical connections to the DHT11 sensor
- Ensure the sensor is receiving proper power (3.3V)
- Verify the data pin connection matches your [DHT_PIN](main.py#L13) setting
- The system will show "LỖI CẢM BIẾN" when sensor readings fail

### Inaccurate Readings
- The DHT11 has ±2°C temperature accuracy and ±5%RH humidity accuracy
- For higher precision, consider upgrading to DHT22 or SHT31 sensors
- Ensure the sensor is not exposed to direct sunlight or heat sources
- Allow time for stabilization after moving the device

### Constant Error Messages
- If [err_count](main.py#L30) keeps increasing, there may be a hardware issue
- Check all wiring connections
- Try replacing the sensor if problems persist
- Review console logs for specific error details

## Contributing

Contributions to improve this project are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

*Note: This system is intended for monitoring purposes only and should not be used as the sole method for ensuring pharmaceutical storage safety. Always follow local regulations and guidelines for pharmaceutical storage.*