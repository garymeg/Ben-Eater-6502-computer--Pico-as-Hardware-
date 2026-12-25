"""
Temperature & Humidity Display with Analog Gauges
Displays temperature and humidity as analog gauges from BME280/BMP280 sensor
Shows current time digitally at the top
Supports both BME280 (temp/humidity/pressure) and BMP280 (temp/pressure only)

I2C Connection: GP26 (SDA) and GP27 (SCL)
Note: GP8/GP9 are used by Bluetooth and cannot be used for I2C
"""

import time
import board
import busio
import displayio
import terminalio
import math
from adafruit_display_text import label
from adafruit_display_shapes.circle import Circle
from adafruit_display_shapes.line import Line
from adafruit_display_shapes.rect import Rect

try:
    from adafruit_bme280 import basic as adafruit_bme280
    BME280_AVAILABLE = True
except ImportError:
    BME280_AVAILABLE = False

try:
    import adafruit_bmp280
    BMP280_AVAILABLE = True
except ImportError:
    BMP280_AVAILABLE = False

class TempHumidityClock:
    def __init__(self, display_obj):
        """
        Initialize the temperature/humidity gauge display
        Supports BME280 (temp/humidity/pressure) and BMP280 (temp/pressure)
        
        I2C pins: GP26 (SDA) and GP27 (SCL)
        
        Args:
            display_obj: Display object from Display module
        """
        self.display = display_obj
        self.width = display_obj.width
        self.height = display_obj.height
        
        # Sensor tracking
        self.sensor = None
        self.sensor_type = None  # 'BME280' or 'BMP280'
        self.sensor_available = False
        
        # Initialize BME280/BMP280 sensor
        # Using GP26 (SDA) and GP27 (SCL) for I2C1 to avoid conflict with Bluetooth on GP8/GP9
        i2c = None
        try:
            print("Initializing I2C on GP27 (SCL) and GP26 (SDA)...")
            
            # Try to create I2C bus on I2C1
            i2c = busio.I2C(board.GP27, board.GP26)  # SCL, SDA
            print("I2C bus created successfully")
            
            # Perform I2C scan to detect devices
            print("Scanning I2C bus...")
            while not i2c.try_lock():
                pass
            
            try:
                devices = i2c.scan()
                print(f"I2C devices found: {[hex(device) for device in devices]}")
                
                # BME280/BMP280 typical addresses are 0x76 or 0x77
                sensor_addresses = [0x76, 0x77]
                found_sensor = any(addr in devices for addr in sensor_addresses)
                
                sensor_addr = None
                if found_sensor:
                    sensor_addr = next(addr for addr in sensor_addresses if addr in devices)
                    print(f"Sensor detected at address: {hex(sensor_addr)}")
                else:
                    print("Warning: BME280/BMP280 not found at expected addresses (0x76 or 0x77)")
                    if devices:
                        print(f"Available devices: {[hex(d) for d in devices]}")
                    else:
                        print("No I2C devices detected. Check wiring.")
            finally:
                i2c.unlock()
            
            # Try to initialize BME280 first (has humidity), then BMP280
            # Use the detected address
            if sensor_addr and BME280_AVAILABLE:
                try:
                    print(f"Attempting BME280 initialization at {hex(sensor_addr)}...")
                    self.sensor = adafruit_bme280.Adafruit_BME280_I2C(i2c, address=sensor_addr)
                    self.sensor_type = 'BME280'
                    self.sensor_available = True
                    print("BME280 sensor initialized successfully")
                except Exception as e:
                    print(f"BME280 initialization failed: {e}")
            
            if not self.sensor_available and sensor_addr and BMP280_AVAILABLE:
                try:
                    print(f"Attempting BMP280 initialization at {hex(sensor_addr)}...")
                    self.sensor = adafruit_bmp280.Adafruit_BMP280_I2C(i2c, address=sensor_addr)
                    self.sensor_type = 'BMP280'
                    self.sensor_available = True
                    print("BMP280 sensor initialized successfully (no humidity sensor)")
                except Exception as e:
                    print(f"BMP280 initialization failed: {e}")
            
            if not self.sensor_available:
                print("No compatible sensor found (BME280 or BMP280)")
                
        except Exception as e:
            print(f"Sensor initialization failed: {e}")
            self.sensor_available = False
        
        # Clock settings
        self.clock_radius = 90  # Max 190x190, so 90 pixel radius gives 180 diameter
        self.clock1_x = 120  # Left clock center
        self.clock2_x = 360  # Right clock center
        self.clock_y = 200   # Vertical center for clocks
        
        # Colors
        self.bg_color = 0x000000
        self.clock_face_color = 0x1a1a2e
        self.clock_border_color = 0x16213e
        self.hour_hand_color = 0xffffff
        self.minute_hand_color = 0x00d9ff
        self.second_hand_color = 0xff0066
        self.text_color = 0xffffff
        self.temp_color = 0xff6b35
        self.humidity_color = 0x4ecdc4
        
        # Create display group
        self.group = displayio.Group()
    
    def interpolate_color(self, color1, color2, ratio):
        """
        Interpolate between two RGB colors
        
        Args:
            color1: Starting color (24-bit RGB)
            color2: Ending color (24-bit RGB)
            ratio: Interpolation ratio (0.0 to 1.0)
        
        Returns:
            Interpolated color (24-bit RGB)
        """
        r1 = (color1 >> 16) & 0xFF
        g1 = (color1 >> 8) & 0xFF
        b1 = color1 & 0xFF
        
        r2 = (color2 >> 16) & 0xFF
        g2 = (color2 >> 8) & 0xFF
        b2 = color2 & 0xFF
        
        r = int(r1 + (r2 - r1) * ratio)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio)
        
        return (r << 16) | (g << 8) | b
    
    def get_temp_color(self, temp_value):
        """
        Get color for a temperature value based on zones
        -30 to +5: Blue (0x0066ff)
        +5 to +10: Blue to Yellow transition
        +10 to +20: Yellow to Green transition
        +20 to +28: Green to Red transition
        +28+: Red (0xff0000)
        """
        if temp_value <= 5:
            return 0x0066ff  # Blue
        elif temp_value <= 10:
            ratio = (temp_value - 5) / 5.0
            return self.interpolate_color(0x0066ff, 0xffff00, ratio)  # Blue to Yellow
        elif temp_value <= 20:
            ratio = (temp_value - 10) / 10.0
            return self.interpolate_color(0xffff00, 0x00ff00, ratio)  # Yellow to Green
        elif temp_value <= 28:
            ratio = (temp_value - 20) / 8.0
            return self.interpolate_color(0x00ff00, 0xff0000, ratio)  # Green to Red
        else:
            return 0xff0000  # Red
    
    def get_humidity_color(self, humidity_value):
        """
        Get color for a humidity value based on comfort zones
        0-30%: Red (too dry/uncomfortable)
        30-40%: Red to Yellow transition
        40-60%: Yellow to Green (comfortable)
        60-70%: Green to Yellow transition
        70-100%: Yellow to Red (too humid/uncomfortable)
        """
        if humidity_value <= 30:
            return 0xff0000  # Red (too dry)
        elif humidity_value <= 40:
            ratio = (humidity_value - 30) / 10.0
            return self.interpolate_color(0xff0000, 0xffff00, ratio)  # Red to Yellow
        elif humidity_value <= 60:
            ratio = (humidity_value - 40) / 20.0
            return self.interpolate_color(0xffff00, 0x00ff00, ratio)  # Yellow to Green
        elif humidity_value <= 70:
            ratio = (humidity_value - 60) / 10.0
            return self.interpolate_color(0x00ff00, 0xffff00, ratio)  # Green to Yellow
        else:
            ratio = min(1.0, (humidity_value - 70) / 30.0)
            return self.interpolate_color(0xffff00, 0xff0000, ratio)  # Yellow to Red
        
    def draw_gauge(self, group, center_x, center_y, value, min_val, max_val, 
                   title="", unit="", gauge_color=0xffffff, tick_interval=5, color_mode=None):
        """
        Draw an analog gauge at the specified position
        
        Args:
            group: Display group to add elements to
            center_x: X coordinate of gauge center
            center_y: Y coordinate of gauge center
            value: Current value to display
            min_val: Minimum value on the gauge
            max_val: Maximum value on the gauge
            title: Title above the gauge
            unit: Unit string to display
            gauge_color: Color of the gauge needle
            tick_interval: Interval for tick marks (default 5)
            color_mode: 'temperature' or 'humidity' to draw color bands, None for no colors
        """
        radius = self.clock_radius
        
        # Draw gauge background circle
        bg_circle = Circle(center_x, center_y, radius, fill=self.clock_face_color, 
                          outline=self.clock_border_color, stroke=3)
        group.append(bg_circle)
        
        # Draw color bands if requested
        if color_mode in ['temperature', 'humidity']:
            # Draw colored arcs between ticks to represent zones
            arc_segments = 54  # Number of segments for smooth color gradient
            arc_radius = radius - 25  # Position of colored arc
            
            for i in range(arc_segments):
                # Calculate value for this segment
                segment_ratio = i / float(arc_segments)
                segment_value = min_val + (segment_ratio * (max_val - min_val))
                
                # Get color for this value based on mode
                if color_mode == 'temperature':
                    segment_color = self.get_temp_color(segment_value)
                else:  # humidity
                    segment_color = self.get_humidity_color(segment_value)
                
                # Calculate start and end angles for this segment
                angle1 = math.radians(-225 + (segment_ratio * 270))
                angle2 = math.radians(-225 + ((i + 1) / float(arc_segments) * 270))
                
                # Draw thick arc segment using multiple lines
                for thickness in range(6):  # Make arc band thicker
                    r = arc_radius + thickness - 3
                    x1 = center_x + int(r * math.cos(angle1))
                    y1 = center_y + int(r * math.sin(angle1))
                    x2 = center_x + int(r * math.cos(angle2))
                    y2 = center_y + int(r * math.sin(angle2))
                    
                    arc_line = Line(x1, y1, x2, y2, color=segment_color)
                    group.append(arc_line)
        
        # Draw gauge arc marks with labeled ticks at intervals
        # Gauge sweeps from -225° (top left) to +45° (top right) = 270° total (rotated 90° CCW)
        value_range = max_val - min_val
        num_ticks = int(value_range / tick_interval) + 1
        
        for i in range(num_ticks):
            tick_value = min_val + (i * tick_interval)
            if tick_value > max_val:
                break
                
            # Calculate angle for this tick (rotated 90° CCW from standard gauge)
            value_ratio = (tick_value - min_val) / value_range
            angle = math.radians(-225 + (value_ratio * 270))
            
            # Determine tick size
            is_major = (tick_value % (tick_interval * 2)) == 0  # Every 10 for major ticks
            
            marker_distance = radius - 15
            if is_major:
                marker_length = 12
                marker_color = 0x888888
            else:
                marker_length = 8
                marker_color = 0x555555
            
            marker_x1 = center_x + int((marker_distance - marker_length) * math.cos(angle))
            marker_y1 = center_y + int((marker_distance - marker_length) * math.sin(angle))
            marker_x2 = center_x + int(marker_distance * math.cos(angle))
            marker_y2 = center_y + int(marker_distance * math.sin(angle))
            
            marker = Line(marker_x1, marker_y1, marker_x2, marker_y2, color=marker_color)
            group.append(marker)
            
            # Add label for major ticks (outside ticks, inside dial)
            if is_major:
                label_distance = radius - 5  # Just inside the dial edge
                label_x = center_x + int(label_distance * math.cos(angle))
                label_y = center_y + int(label_distance * math.sin(angle))
                
                tick_label = label.Label(terminalio.FONT, text=str(int(tick_value)), 
                                        color=0x888888, scale=1)
                tick_label.anchor_point = (0.5, 0.5)
                tick_label.anchored_position = (label_x, label_y)
                group.append(tick_label)
        
        # Calculate needle angle based on value (rotated 90° CCW)
        # Clamp value to range
        value = max(min_val, min(max_val, value))
        value_ratio = (value - min_val) / (max_val - min_val)
        needle_angle = math.radians(-225 + (value_ratio * 270))
        
        # Determine needle and text color based on value and color mode
        if color_mode == 'temperature':
            needle_color = self.get_temp_color(value)
        elif color_mode == 'humidity':
            needle_color = self.get_humidity_color(value)
        else:
            needle_color = gauge_color
        
        # Draw center dot
        center_dot = Circle(center_x, center_y, 8, fill=needle_color)
        group.append(center_dot)
        
        # Draw needle (thicker at base, pointing to value)
        needle_length = radius * 0.7
        needle_x = center_x + int(needle_length * math.cos(needle_angle))
        needle_y = center_y + int(needle_length * math.sin(needle_angle))
        
        # Create thick needle with multiple lines
        for offset in range(-3, 4):
            offset_x = int(offset * math.sin(needle_angle))
            offset_y = int(-offset * math.cos(needle_angle))
            alpha = 1.0 - abs(offset) / 4.0  # Taper effect
            needle = Line(center_x + offset_x, center_y + offset_y,
                         needle_x + int(offset_x * 0.3), needle_y + int(offset_y * 0.3),
                         color=needle_color)
            group.append(needle)
        
        # Use same color for text
        
        # Draw digital value in center
        value_text = f"{value:.1f}"
        value_label = label.Label(terminalio.FONT, text=value_text, 
                                 color=needle_color, scale=3)
        value_label.anchor_point = (0.5, 0.5)
        value_label.anchored_position = (center_x, center_y  +25)
        group.append(value_label)
        
        # Draw unit below value
        if unit:
            unit_label = label.Label(terminalio.FONT, text=unit, 
                                    color=needle_color, scale=1)
            unit_label.anchor_point = (0.5, 0.0)
            unit_label.anchored_position = (center_x, center_y + 8)
            group.append(unit_label)
        
        # Add title if provided
        if title:
            title_label = label.Label(terminalio.FONT, text=title, color=needle_color, scale=2)
            title_label.anchor_point = (0.5, 1.0)
            title_label.anchored_position = (center_x, center_y - radius - 10)
            group.append(title_label)
    
    def draw_sensor_data(self, group):
        """
        Draw time and date at the top of the screen
        
        Args:
            group: Display group to add elements to
        """
        # Get current time
        current_time = time.localtime()
        hours = current_time.tm_hour
        minutes = current_time.tm_min
        seconds = current_time.tm_sec
        
        # Draw background bar
        bg_bar = Rect(0, 0, self.width, 80, fill=0x0d1b2a)
        group.append(bg_bar)
        
        # Draw current time (large, center)
        hour_12 = hours % 12
        if hour_12 == 0:
            hour_12 = 12
        am_pm = "AM" if hours < 12 else "PM"
        time_text = f"{hour_12}:{minutes:02d}:{seconds:02d} {am_pm}"
        time_label = label.Label(terminalio.FONT, text=time_text, 
                                color=self.text_color, scale=4)
        time_label.anchor_point = (0.5, 0.5)
        time_label.anchored_position = (self.width // 2, 30)
        group.append(time_label)
        
        # Draw date below time
        date_text = f"{current_time.tm_mon:02d}/{current_time.tm_mday:02d}/{current_time.tm_year}"
        date_label = label.Label(terminalio.FONT, text=date_text, 
                                color=0x888888, scale=2)
        date_label.anchor_point = (0.5, 0.0)
        date_label.anchored_position = (self.width // 2, 52)
        group.append(date_label)
    
    def update_display(self):
        """
        Update the entire display with current time and sensor data
        """
        # Create new group for this frame
        self.group = displayio.Group()
        
        # Draw background
        bg = Rect(0, 0, self.width, self.height, fill=self.bg_color)
        self.group.append(bg)
        
        # Draw time/date at top
        self.draw_sensor_data(self.group)
        
        # Draw separator line
        separator = Line(0, 90, self.width, 90, color=0x333333)
        self.group.append(separator)
        
        # Check if sensor is available
        if not self.sensor_available:
            error_label = label.Label(terminalio.FONT, 
                                     text="BME280/BMP280 Sensor Not Available", 
                                     color=0xff0000, scale=2)
            error_label.anchor_point = (0.5, 0.5)
            error_label.anchored_position = (self.width // 2, self.height // 2)
            self.group.append(error_label)
            self.display.show(self.group)
            return
        
        try:
            # Read sensor data
            temperature_c = self.sensor.temperature
            pressure = self.sensor.pressure
            
            # Read humidity if available (BME280 only)
            if self.sensor_type == 'BME280':
                humidity = self.sensor.humidity
            else:
                humidity = None  # BMP280 doesn't have humidity
            
            # Draw temperature gauge (left)
            # Range: -30°C to 55°C with ticks every 5°C, with temperature color bands
            self.draw_gauge(self.group, self.clock1_x, self.clock_y,
                          temperature_c, -30, 55, 
                          "TEMPERATURE", "°C", self.temp_color, tick_interval=5, color_mode='temperature')
            
            # Draw humidity gauge (right)
            if humidity is not None:
                # Range: 0% to 100% with ticks every 5%, with humidity comfort color bands
                self.draw_gauge(self.group, self.clock2_x, self.clock_y,
                              humidity, 0, 100,
                              "HUMIDITY", "%", self.humidity_color, tick_interval=5, color_mode='humidity')
            else:
                # Show "No Humidity Sensor" message for BMP280
                no_humidity_label = label.Label(terminalio.FONT, 
                                               text="BMP280\nNo Humidity\nSensor", 
                                               color=0x666666, scale=2)
                no_humidity_label.anchor_point = (0.5, 0.5)
                no_humidity_label.anchored_position = (self.clock2_x, self.clock_y)
                self.group.append(no_humidity_label)
            
            # Draw pressure at bottom center
            pressure_text = f"Pressure: {pressure:.1f} hPa  |  Sensor: {self.sensor_type}"
            pressure_label = label.Label(terminalio.FONT, text=pressure_text,
                                        color=0x888888, scale=1)
            pressure_label.anchor_point = (0.5, 1.0)
            pressure_label.anchored_position = (self.width // 2, self.height - 5)
            self.group.append(pressure_label)
            
        except Exception as e:
            print(f"Error reading sensor: {e}")
            error_label = label.Label(terminalio.FONT, 
                                     text="Sensor Read Error", 
                                     color=0xff0000, scale=2)
            error_label.anchor_point = (0.5, 0.5)
            error_label.anchored_position = (self.width // 2, self.height // 2)
            self.group.append(error_label)
        
        # Show the group
        self.display.show(self.group)
    
    def run(self, update_interval=1.0):
        """
        Main loop to continuously update the display
        
        Args:
            update_interval: Time in seconds between updates (default 1.0)
        """
        print("Starting Temperature/Humidity Gauge Display")
        print(f"Display: {self.width}x{self.height}")
        print(f"Sensor: {self.sensor_type if self.sensor_available else 'None'}")
        print(f"Update interval: {update_interval}s")
        
        while True:
            try:
                self.update_display()
                time.sleep(update_interval)
            except KeyboardInterrupt:
                print("\nStopping display...")
                break
            except Exception as e:
                print(f"Error in main loop: {e}")
                time.sleep(update_interval)

def run_temp_humidity_clock(display_obj):
    """
    Convenience function to create and run the gauge display
    
    Args:
        display_obj: Display object from Display module
    """
    clock = TempHumidityClock(display_obj)
    clock.run()
