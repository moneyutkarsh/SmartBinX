import serial
import time
import threading
from utils.logger import get_logger

logger = get_logger("SerialHandler")

class SerialHandler:
    """
    Handles serial communication with the Arduino for sending sorting commands
    and receiving fill level data. Includes automatic reconnection logic.
    """
    def __init__(self, port, baud_rate=9600):
        """
        Initializes the SerialHandler.

        Args:
            port (str): The COM port (e.g., 'COM3' or '/dev/ttyUSB0').
            baud_rate (int): The baud rate for serial communication (default 9600).
        """
        self.port = port
        self.baud_rate = baud_rate
        self.connection = None
        self.latest_fill_level = 0
        self.stop_event = threading.Event()
        self.read_thread = None
        self._connect()

    def _connect(self):
        """Attempts an initial connection to the serial port."""
        try:
            self.connection = serial.Serial(self.port, self.baud_rate, timeout=1)
            time.sleep(2)  # Allow Arduino to reset
            logger.info(f"Successfully connected to Arduino on {self.port}")
            self.start_reading()
        except serial.SerialException as e:
            logger.error(f"Failed to connect to {self.port}: {e}")
            self.connection = None
            # Start thread anyway to handle automatic reconnection
            self.start_reading(force=True)

    def start_reading(self, force=False):
        """Starts the background thread to read from the Arduino."""
        if force or (self.connection and self.connection.is_open):
            if self.read_thread is None or not self.read_thread.is_alive():
                self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
                self.read_thread.start()
                logger.info("Started background thread to read from Arduino")

    def _read_loop(self):
        """Loop running in background thread to continually read incoming serial data."""
        while not self.stop_event.is_set():
            if self.connection and self.connection.is_open:
                try:
                    if self.connection.in_waiting > 0:
                        line = self.connection.readline().decode('utf-8').strip()
                        if line.startswith("FILL:"):
                            try:
                                # Example: "FILL:45%"
                                fill_str = line.split(":")[1].replace("%", "")
                                self.latest_fill_level = int(fill_str)
                                # Cap it between 0 and 100
                                self.latest_fill_level = max(0, min(100, self.latest_fill_level))
                            except ValueError:
                                logger.warning(f"Failed to parse fill level from Arduino: {line}")
                except Exception as e:
                    logger.error(f"Error reading from Serial: {e}")
                    self._handle_disconnect()
            else:
                self._reconnect_loop()
            time.sleep(0.5)

    def _handle_disconnect(self):
        """Handles disconnection fallback logic."""
        logger.warning(f"Connection to Arduino on {self.port} lost. Disconnecting cleanly...")
        if self.connection:
            try:
                self.connection.close()
            except Exception:
                pass
        self.connection = None

    def _reconnect_loop(self):
        """Attempts to reconnect to the Arduino."""
        try:
            self.connection = serial.Serial(self.port, self.baud_rate, timeout=1)
            time.sleep(2)
            logger.info(f"Reconnected to Arduino on {self.port}")
        except serial.SerialException:
            # Silently wait to retry
            pass

    def send_signal(self, signal_char):
        """
        Sends a single character signal to the Arduino.

        Args:
            signal_char (str): The character representing the desired action (e.g., '1' for Plastic).
        """
        if self.connection and self.connection.is_open:
            try:
                self.connection.write(signal_char.encode('utf-8'))
                logger.debug(f"Sent signal '{signal_char}' to Arduino")
            except Exception as e:
                logger.error(f"Error writing to Serial: {e}")
                self._handle_disconnect()
        else:
            logger.debug(f"Would send signal '{signal_char}', but Arduino is not connected.")

    def get_fill_level(self):
        """
        Returns the latest parsed fill level.

        Returns:
            int: The most recent fill level percentage (0-100).
        """
        return self.latest_fill_level

    def close(self):
        """Stops the background thread and safely closes the serial connection."""
        self.stop_event.set()
        if self.read_thread and self.read_thread.is_alive():
            self.read_thread.join(timeout=2)
        if self.connection and self.connection.is_open:
            self.connection.close()
            logger.info("Closed Serial connection")
