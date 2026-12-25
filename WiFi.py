import wifi, os
import socketpool
import mdns
import socketpool
import time
import rtc
import adafruit_ntp
import adafruit_requests
import adafruit_connection_manager

class WiFi():
    '''
    Creates a WiFi object for connecting to a WiFi network.
    The WiFi object is initialized with the specified SSID and password.
    The WiFi object can be used to connect to the WiFi network, check if connected, and get the socket pool for network operations.
    The WiFi object also provides methods to get authentication and data from a specified URL.'''
    def __init__(self, display=None, ssid=os.getenv("CIRCUITPY_WIFI_SSID"), password=os.getenv("CIRCUITPY_WIFI_PASSWORD")):
        self.ssid = ssid
        self.password = password
        self.display = display 
        self.pool = None
        self.connected = False
        self.ip_address = None
        self.responce = None
        self.displayActive=True
        if (self.display == None):
            self.displayActive = False
        self.__connect()
        
    def __connect(self):
        """Connect to the WiFi network."""
        print(f"Connecting to WiFi SSID: {self.ssid}")
        
        if self.displayActive:
            '''
            Creates a display group for the WiFi connection status.
            The display group is created using the displayio library and includes a label with the connection status text.
            The display group is shown on the display while the WiFi connection is being established.'''
            group = self.display.create_group()
            self.display.show(group)
            text = f"Connecting \nto WiFi \nSSID:\n{self.ssid}"
            connecting = self.display.text_label(text=text, x=2, y=10)
            connecting.scale = 2
            group.append(connecting)
        wifi.radio.connect(self.ssid, self.password)

        self.ip_address = wifi.radio.ipv4_address
        self.pool = socketpool.SocketPool(wifi.radio)
        mdns_server = mdns.Server(wifi.radio)
        mdns_server.hostname = "PicoPlus2W"
        mdns_server.advertise_service(service_type="_http", protocol="_tcp", port=80)

        self.connected = True
        print("WiFi connected successfully to")
        print("SSID: ", self.ssid)
        text = f"IP Address:"
        text1 = f"            {self.ip_address}"

        if self.displayActive:
            connecting.text = text
            my_scrolling_label = self.display.scrolling_label(text=text1, x=2, y=27)
            my_scrolling_label.scale = 2
            group.append(my_scrolling_label)
            while my_scrolling_label.current_index < len(text1):
                my_scrolling_label.update()
        print(text)
        print(text1)   
        # Set up HTTP requests
        self.pool = socketpool.SocketPool(wifi.radio)
        self.ssl_context = adafruit_connection_manager.get_radio_ssl_context(wifi.radio)
        self.requests = adafruit_requests.Session(self.pool, self.ssl_context)


    def get_socket_pool(self):
        """Return the socket pool for network operations."""
        if not self.connected:
            raise RuntimeError("WiFi is not connected.")
        return self.pool

    def is_connected(self):
        """Check if WiFi is connected."""
        return self.connected
        
    def setTime(self):
        '''
        Set the time using NTP (Network Time Protocol).
        The function uses the adafruit_ntp library to fetch the current time from an NTP server.
        The time is then set to the RTC (Real-Time Clock) module.'''
        timeupdated = False
        while not timeupdated:
            try:
                ntp = adafruit_ntp.NTP(self.pool, tz_offset=1, cache_seconds=3600)
                print("NTP time:", ntp.datetime)

                timeupdated = True
            except:
                print("NTP time error")
                time.sleep(1)
            
        # Set the RTC time to the NTP time
        # # NOTE: This changes the system time so make sure you aren't assuming that time
        # # doesn't jump.
        ntp.tm_isdst = 0
        #time.struct_time(ntp.datetime)
        rtc.RTC().datetime = ntp.datetime
        print("RTC set to NTP time")
        print(time.localtime())
    
    def get_location_from_wifi_macs(self, google_api_key=None):
        """Get location from WiFi access point MAC addresses (Option 2)."""
        try:
            print("Attempting WiFi MAC-based geolocation...")
            
            # Scan for WiFi networks
            networks = wifi.radio.start_scanning_networks()
            time.sleep(1)  # Give it time to scan
            wifi.radio.stop_scanning_networks()
            
            # Collect MAC addresses and signal strengths
            wifi_aps = []
            for network in list(networks)[:10]:  # Use top 10 strongest
                mac_address = ":".join(["{:02x}".format(b) for b in network.bssid])
                wifi_aps.append({
                    "macAddress": mac_address,
                    "signalStrength": network.rssi
                })
            
            print(f"Found {len(wifi_aps)} WiFi access points")
            
            if not google_api_key:
                print("No Google API key provided for WiFi geolocation")
                return None, None
            
            # Use Google Geolocation API (requires API key)
            url = f"https://www.googleapis.com/geolocation/v1/geolocate?key={google_api_key}"
            payload = {"wifiAccessPoints": wifi_aps}
            
            response = self.requests.post(url, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                lat = data["location"]["lat"]
                lon = data["location"]["lng"]
                print(f"WiFi MAC geolocation: {lat}, {lon}")
                return lat, lon
            else:
                print(f"Google Geolocation API error: {response.status_code}")
                return None, None
                
        except Exception as e:
            print(f"Error in WiFi MAC geolocation: {e}")
            return None, None
    
    def get_location_from_ip(self):
        """Get approximate location from public IP address (Option 1)."""
        try:
            print("Attempting IP-based geolocation...")
            
            # Use a free IP geolocation service
            url = "http://ip-api.com/json/"
            response = self.requests.get(url)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get("status") == "success":
                    lat = data.get("lat")
                    lon = data.get("lon")
                    city = data.get("city", "Unknown")
                    country = data.get("country", "")
                    
                    print(f"IP geolocation: {city}, {country}")
                    print(f"Coordinates: {lat}, {lon}")
                    
                    return lat, lon
                else:
                    print(f"IP geolocation failed: {data.get('message', 'Unknown error')}")
                    return None, None
            else:
                print(f"IP geolocation API error: {response.status_code}")
                return None, None
                
        except Exception as e:
            print(f"Error in IP geolocation: {e}")
            return None, None
    
    def get_Location(self, google_api_key=None):
        """
        Get location coordinates with fallback methods.
        Tries: 1) WiFi MAC-based, 2) IP-based, 3) Default from settings.toml
        Returns: (lat, lon) tuple
        """
        # Try Option 2: WiFi MAC-based geolocation
        if google_api_key:
            lat, lon = self.get_location_from_wifi_macs(google_api_key)
            if lat is not None and lon is not None:
                return lat, lon
        else:
            print("Skipping WiFi MAC geolocation (no API key)")
        
        # Try Option 1: IP-based geolocation
        lat, lon = self.get_location_from_ip()
        if lat is not None and lon is not None:
            return lat, lon
        
        # Fallback: Read default from settings.toml
        print("Falling back to default location from settings.toml")
        try:
            with open("settings.toml") as f:
                for line in f:
                    if line.strip().startswith("weatherLocation"):
                        # Example line: weatherLocation = [53.1438, 0.4037]
                        import re
                        match = re.search(r'\[(.*)\]', line)
                        if match:
                            latlon = match.group(1).split(',')
                            lat = float(latlon[0].strip())
                            lon = float(latlon[1].strip())
                            print(f"Using default location: {lat}, {lon}")
                            return lat, lon
        except Exception as e:
            print(f"Error reading default location: {e}")
        
        # Ultimate fallback
        print("Using hardcoded fallback location: 0, 0")
        return 0, 0
