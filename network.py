# network.py
# Handles WiFi connection using settings.toml
import os
import wifi
import socketpool
import adafruit_requests

class NetworkManager:
    def __init__(self):
        self.ssid = os.getenv('CIRCUITPY_WIFI_SSID')
        self.password = os.getenv('CIRCUITPY_WIFI_PASSWORD')
        self.requests = None

    def connect(self):
        wifi.radio.connect(self.ssid, self.password)
        pool = socketpool.SocketPool(wifi.radio)
        self.requests = adafruit_requests.Session(pool, wifi.radio)
        return self.requests
