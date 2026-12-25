# Bluetooth.py
# Bluetooth driver for CircuitPython CAN Bus Monitor
#
# Supports two back-ends, selected by BT_MODE in settings.py:
#   "BLE"  — onboard Pico W BLE radio, Nordic UART Service (NUS)
#   "HC05" — external HC-05 UART module on GP8/GP9 (UART1), EN=GP6, STATE=GP7
#
# Both back-ends expose the same public interface:
#   connected          : bool property
#   scan_and_connect() : try to establish a connection
#   disconnect()       : drop the connection
#   check_connection() : poll and return current state
#   read_line()        : return next \r-terminated frame bytes or None
#   parse_frame()      : static — parse SLCAN frame → dict
#
# Factory:
#   create_client(device_name) → BluetoothCANClient  or  HC05CANClient

from settings import BT_MODE

# ===========================================================================
# BLE back-end — only imported when BT_MODE == "BLE"
# ===========================================================================
if BT_MODE == "BLE":
    import _bleio
    import adafruit_ble
    from adafruit_ble.advertising.standard import ProvideServicesAdvertisement
    from adafruit_ble.services.nordic import UARTService

# ===========================================================================
# HC-05 back-end — only imported when BT_MODE == "HC05"
# ===========================================================================
if BT_MODE == "HC05":
    import board
    import busio
    import digitalio
    from settings import HC05_TX, HC05_RX, HC05_EN, HC05_STATE, HC05_BAUD


# ===========================================================================
# Shared frame parser (used by both classes)
# ===========================================================================

def _parse_frame(raw: bytes):
    """Parse a SLCAN/CANHacker frame into a dict.

    Frame format (CANHacker / SLCAN):
      tIIILDD…DD\\r   standard 11-bit  (t = type char)
      TIIIIIIIILDD…DD\\r  extended 29-bit (T = type char)

    Returns dict with keys: id (int), dlc (int), data (bytearray)
    or None if the frame is malformed.
    """
    if not raw:
        return None
    try:
        s = raw.decode("ascii").strip()
    except Exception:
        return None
    if not s:
        return None

    frame_type = s[0]
    if frame_type == "T":           # extended 29-bit
        if len(s) < 10:
            return None
        can_id = int(s[1:9], 16)
        dlc    = int(s[9], 16)
        data_hex_start = 10
    elif frame_type == "t":         # standard 11-bit
        if len(s) < 5:
            return None
        can_id = int(s[1:4], 16)
        dlc    = int(s[4], 16)
        data_hex_start = 5
    else:
        return None

    expected_len = data_hex_start + dlc * 2
    if len(s) < expected_len:
        return None

    data_hex = s[data_hex_start:data_hex_start + dlc * 2]
    data = bytearray(int(data_hex[i:i+2], 16) for i in range(0, len(data_hex), 2))
    return {"id": can_id, "dlc": dlc, "data": data}


# ===========================================================================
# BLE back-end class
# ===========================================================================

class BluetoothCANClient:
    """BLE Central — connects to a NUS (Nordic UART Service) CAN Blackbox device.

    Used when BT_MODE == "BLE".
    """

    def __init__(self, device_name: str = "CANBlackbox"):
        self._target_name = device_name
        self._ble         = None   # lazy-initialised on first use
        self._connection  = None
        self._uart        = None
        self._buf         = b""
        self.connected    = False

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_radio(self):
        """Return the BLERadio, initialising it on first call."""
        if self._ble is None:
            try:
                self._ble = adafruit_ble.BLERadio()
            except RuntimeError as e:
                print(f"[BLE] Radio init failed: {e}")
                return None
        return self._ble

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def scan_and_connect(self, timeout: float = 10.0) -> bool:
        """Scan for the target device by name and connect."""
        if self.connected:
            return True
        ble = self._get_radio()
        if ble is None:
            return False
        print(f"[BLE] Scanning for '{self._target_name}'…")
        for adv in ble.start_scan(ProvideServicesAdvertisement, timeout=timeout):
            name = adv.complete_name or adv.short_name or ""
            if name == self._target_name:
                ble.stop_scan()
                try:
                    self._connection = ble.connect(adv)
                    self._uart       = self._connection[UARTService]
                    self.connected   = True
                    print(f"[BLE] Connected to {name}")
                    return True
                except Exception as e:
                    print(f"[BLE] Connect failed: {e}")
                    return False
        ble.stop_scan()
        print("[BLE] Device not found.")
        return False

    def connect_to_adv(self, adv, pin: str = "") -> bool:
        """Connect to a specific advertisement (used by BT settings screen)."""
        ble = self._get_radio()
        if ble is None:
            return False
        if self.connected:
            self.disconnect()
        try:
            self._connection = ble.connect(adv)
            self._uart       = self._connection[UARTService]
            self._target_name = (getattr(adv, "complete_name", None) or
                                 getattr(adv, "short_name", None) or "Unknown")
            self._buf      = b""
            self.connected = True
            print(f"[BLE] Connected to {self._target_name} (pin={pin!r})")
            return True
        except Exception as e:
            print(f"[BLE] Connect failed: {e}")
            self._connection = None
            self._uart       = None
            self.connected   = False
            return False

    def disconnect(self):
        if self._connection and self._connection.connected:
            self._connection.disconnect()
        self._connection = None
        self._uart       = None
        self._buf        = b""
        self.connected   = False
        print("[BLE] Disconnected.")

    def check_connection(self) -> bool:
        if self._connection and not self._connection.connected:
            self.connected = False
            self._uart     = None
        return self.connected

    # ------------------------------------------------------------------
    # Data reception
    # ------------------------------------------------------------------

    def read_line(self):
        """Return the next \\r-terminated frame as bytes, or None."""
        if not self.connected or self._uart is None:
            return None
        try:
            chunk = self._uart.read(64)
        except Exception:
            self.connected = False
            return None
        if chunk:
            self._buf += chunk
        if b"\r" in self._buf:
            idx  = self._buf.index(b"\r")
            line = self._buf[:idx]
            self._buf = self._buf[idx + 1:]
            return line
        return None

    @staticmethod
    def parse_frame(raw: bytes):
        return _parse_frame(raw)


# ===========================================================================
# HC-05 back-end class
# ===========================================================================

class HC05CANClient:
    """HC-05 UART Bluetooth module client.

    The HC-05 operates in slave mode; the remote end (CAN Blackbox) initiates
    the pairing and connection.  This class:
      - monitors the STATE pin to know when a connection is live
      - reads SLCAN/CANHacker frames from UART1
      - exposes the same interface as BluetoothCANClient

    Used when BT_MODE == "HC05".
    """

    def __init__(self, device_name: str = "CANBlackbox"):
        self._target_name = device_name
        self._buf         = b""
        self.connected    = False

        # EN pin — output, LOW during normal data mode
        self._en = digitalio.DigitalInOut(getattr(board, f"GP{HC05_EN}"))
        self._en.direction = digitalio.Direction.OUTPUT
        self._en.value = False

        # STATE pin — input, driven by HC-05 (HIGH = actively connected)
        self._state = digitalio.DigitalInOut(getattr(board, f"GP{HC05_STATE}"))
        self._state.direction = digitalio.Direction.INPUT

        # UART1 — GP{HC05_TX}=TX, GP{HC05_RX}=RX
        self._uart = busio.UART(
            tx=getattr(board, f"GP{HC05_TX}"),
            rx=getattr(board, f"GP{HC05_RX}"),
            baudrate=HC05_BAUD,
            timeout=0.05,
        )
        print(f"[HC05] Initialised UART1 TX=GP{HC05_TX} RX=GP{HC05_RX} "
              f"EN=GP{HC05_EN} STATE=GP{HC05_STATE} @ {HC05_BAUD} baud")

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_radio(self):
        """Stub — no BLE radio in HC-05 mode.  Returns None."""
        return None

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def scan_and_connect(self, timeout: float = 10.0) -> bool:
        """Wait up to `timeout` seconds for the STATE pin to go HIGH.

        In slave mode the remote device initiates the connection;
        we simply poll STATE until it asserts or we time out.
        """
        import time
        if self._state.value:
            self.connected = True
            return True
        print(f"[HC05] Waiting for connection (STATE pin)…  timeout={timeout:.0f}s")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self._state.value:
                self.connected = True
                print("[HC05] Remote device connected.")
                return True
            time.sleep(0.1)
        print("[HC05] No connection within timeout.")
        return False

    def connect_to_adv(self, adv, pin: str = "") -> bool:
        """Not applicable for HC-05 slave mode — always returns False."""
        print("[HC05] connect_to_adv not supported in HC-05 mode.")
        return False

    def disconnect(self):
        """HC-05 slave cannot actively disconnect; clears local state only."""
        self.connected = False
        self._buf      = b""
        print("[HC05] Local connection state cleared (HC-05 slave cannot force disconnect).")

    def check_connection(self) -> bool:
        """Read STATE pin to update and return connection state."""
        self.connected = bool(self._state.value)
        return self.connected

    # ------------------------------------------------------------------
    # Data reception
    # ------------------------------------------------------------------

    def read_line(self):
        """Return the next \\r-terminated frame as bytes, or None."""
        if not self.connected:
            return None
        try:
            chunk = self._uart.read(64)
        except Exception:
            return None
        if chunk:
            self._buf += chunk
        if b"\r" in self._buf:
            idx  = self._buf.index(b"\r")
            line = self._buf[:idx]
            self._buf = self._buf[idx + 1:]
            return line
        return None

    @staticmethod
    def parse_frame(raw: bytes):
        return _parse_frame(raw)


# ===========================================================================
# Factory
# ===========================================================================

def create_client(device_name: str = "CANBlackbox"):
    """Return the correct BT client for the configured BT_MODE.

    BT_MODE = "BLE"  → BluetoothCANClient  (onboard BLE radio)
    BT_MODE = "HC05" → HC05CANClient        (external HC-05 on UART1)
    """
    if BT_MODE == "BLE":
        print("[BT] Mode: onboard BLE (NUS)")
        return BluetoothCANClient(device_name)
    elif BT_MODE == "HC05":
        print("[BT] Mode: HC-05 UART module")
        return HC05CANClient(device_name)
    else:
        raise ValueError(f"Unknown BT_MODE '{BT_MODE}' — set 'BLE' or 'HC05' in settings.py")


    def __init__(self, device_name: str = "CANBlackbox"):
        self._target_name = device_name
        self._ble = None          # lazy-initialised on first use
        self._connection = None
        self._uart = None
        self._buf = b""          # partial-line accumulation buffer
        self.connected = False

    def _get_radio(self):
        """Return the BLERadio, initialising it on first call."""
        if self._ble is None:
            try:
                self._ble = adafruit_ble.BLERadio()
            except RuntimeError as e:
                print(f"[BT] Radio init failed: {e}")
                return None
        return self._ble

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def scan_and_connect(self, timeout: float = 10.0) -> bool:
        """Scan for the target device and connect.  Returns True on success."""
        if self.connected:
            return True
        ble = self._get_radio()
        if ble is None:
            return False
        print(f"[BT] Scanning for '{self._target_name}'…")
        for adv in ble.start_scan(ProvideServicesAdvertisement, timeout=timeout):
            name = adv.complete_name or adv.short_name or ""
            if name == self._target_name:
                ble.stop_scan()
                try:
                    self._connection = ble.connect(adv)
                    self._uart = self._connection[UARTService]
                    self.connected = True
                    print(f"[BT] Connected to {name}")
                    return True
                except Exception as e:
                    print(f"[BT] Connect failed: {e}")
                    return False
        ble.stop_scan()
        print("[BT] Device not found.")
        return False

    def disconnect(self):
        """Disconnect from the remote device."""
        if self._connection and self._connection.connected:
            self._connection.disconnect()
        self._connection = None
        self._uart = None
        self._buf = b""
        self.connected = False
        print("[BT] Disconnected.")

    def connect_to_adv(self, adv, pin: str = "") -> bool:
        """Connect to a specific BLE advertisement (from a scan result).

        Parameters
        ----------
        adv : advertisement object returned by scan_and_connect or _do_scan
        pin : optional PIN string (stored but not used by NUS — BLE pairing
              is handled transparently by the _bleio layer)

        Returns True on success.
        """
        ble = self._get_radio()
        if ble is None:
            return False
        if self.connected:
            self.disconnect()
        try:
            self._connection = ble.connect(adv)
            self._uart = self._connection[UARTService]
            self._target_name = (getattr(adv, "complete_name", None) or
                                 getattr(adv, "short_name", None) or "Unknown")
            self._buf = b""
            self.connected = True
            print(f"[BT] Connected to {self._target_name} (pin={pin!r})")
            return True
        except Exception as e:
            print(f"[BT] Connect failed: {e}")
            self._connection = None
            self._uart = None
            self.connected = False
            return False

    def check_connection(self) -> bool:
        """Update and return current connection state."""
        if self._connection and not self._connection.connected:
            self.connected = False
            self._uart = None
        return self.connected

    # ------------------------------------------------------------------
    # Data reception
    # ------------------------------------------------------------------

    def read_line(self):
        """Return the next complete '\r'-terminated frame as bytes, or None."""
        if not self.connected or self._uart is None:
            return None
        try:
            chunk = self._uart.read(64)
        except Exception:
            self.connected = False
            return None
        if chunk:
            self._buf += chunk
        if b"\r" in self._buf:
            idx = self._buf.index(b"\r")
            line = self._buf[:idx]
            self._buf = self._buf[idx + 1:]
            return line
        return None

    # ------------------------------------------------------------------
    # Frame parsing  (CANHacker / SLCAN format)
    # ------------------------------------------------------------------

    @staticmethod
    def parse_frame(raw: bytes):
        """Parse a SLCAN/CANHacker frame into a dict.

        Returns
        -------
        dict with keys: ``id`` (int), ``dlc`` (int), ``data`` (bytearray)
        or ``None`` if the frame is malformed.
        """
        if not raw:
            return None
        try:
            s = raw.decode("ascii").strip()
        except Exception:
            return None

        if not s:
            return None

        frame_type = s[0]
        if frame_type == "T":          # extended 29-bit
            if len(s) < 10:
                return None
            can_id = int(s[1:9], 16)
            dlc    = int(s[9], 16)
            data_hex_start = 10
        elif frame_type == "t":        # standard 11-bit
            if len(s) < 5:
                return None
            can_id = int(s[1:4], 16)
            dlc    = int(s[4], 16)
            data_hex_start = 5
        else:
            return None               # unsupported frame type

        expected_len = data_hex_start + dlc * 2
        if len(s) < expected_len:
            return None

        data_hex = s[data_hex_start:data_hex_start + dlc * 2]
        data = bytearray(int(data_hex[i:i+2], 16) for i in range(0, len(data_hex), 2))

        return {"id": can_id, "dlc": dlc, "data": data}
