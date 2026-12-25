import board
import busio
import displayio
import os
import terminalio
import Pico_P2w_settings

from adafruit_display_text import label
from adafruit_display_text.scrolling_label import ScrollingLabel

class display():
    '''Creates a display object for the ST7796S HDMI or RGBMatrix display.
    The display object is initialized with the specified type and the display width and height are set based on environment variables.
    The display object can be used to create groups, show groups, refresh the display, and print text on the display.
    The display object is designed to work with CircuitPython and requires the appropriate libraries to be installed.
    '''
    
    def __init__(self):
        """Initializes the display object with the specified type."""
        self.width = None
        self.height = None
        self.scale = 1
        self.display = None
        self.group = None
        displayio.release_displays()
   
    def get_display(self):
        '''
        Returns the display object.
        The display object is created using the busio and displayio libraries.
        '''
        return self.display

    def create_group(self):
        """Creates and returns a new display group.
        This group can be used to hold display elements like images, text, etc."""
        return displayio.Group()

    def show(self, group):
        """Sets the given group as the root group for the display.
        This will display the contents of the group on the screen."""
        self.display.root_group = group  # Keep track of the root group

    def get_group(self):
        """Returns the current display group.
        """
        return self.group    
    
    def Refresh(self,target_frames_per_second=30, minimum_frames_per_second=0):
        """Refreshes the display.
        """
        self.display.refresh(target_frames_per_second=30, minimum_frames_per_second=0)
    

    def text_label(self, text="Hello World",x= 0, y=0, font=terminalio.FONT, color=0xffffff,scale=1, line_spacing=1.0):
        """Creates a text label with the given text, font, color, and line spacing."""
        #self.group = group
        txt_label =  label.Label(text=text, font=font, color=color, line_spacing=line_spacing)
        txt_label.x = x
        txt_label.y = y
        txt_label.scale = scale*self.scale
        #self.group.append(txt_label)
        return txt_label
    
    def scrolling_label(self, text="Hello World",x= 0, y=0, font=terminalio.FONT, color=0xffffff, width=11, speed=0.25, Scale=1, line_spacing=1.0):
        """Creates a scrolling text label with the given text, font, color, and line spacing."""
        #self.group = group
        scrolling_label =  ScrollingLabel(
                terminalio.FONT, 
                text=text, 
                max_characters=width, 
                animate_time=speed, 
                scale=Scale*self.scale,
            )
        scrolling_label.x = x
        scrolling_label.y = y
        scrolling_label.color = color
        scrolling_label.anchor_point = (0, 0)
        #self.group.append(txt_label)
        return scrolling_label


class ST7796S(display):
    '''
    Initializes the ST7796S display object with the specified width and height.
    The display object is created using the busio and displayio libraries.
    The display object is designed to work with CircuitPython and requires the appropriate libraries to be installed.
    '''
    def __init__(self, width=480, height=320):
        super().__init__()     
        from circuitpython_st7796s import ST7796S
        self.width = width
        self.height = height
        self.scale = 1
        displayio.release_displays()  # Release any existing displays
        try:
            from fourwire import FourWire
        except ImportError:
            from displayio import FourWire
        spi = busio.SPI(
            clock=getattr(board, f"GP{Pico_P2w_settings.DSP_CLK}"),
            MOSI=getattr(board, f"GP{Pico_P2w_settings.DSP_MOSI}"),
            MISO=getattr(board, f"GP{Pico_P2w_settings.DSP_MISO}"),
        )
        display_bus = FourWire(
            spi,
            command=getattr(board, f"GP{Pico_P2w_settings.DSP_DC}"),
            chip_select=getattr(board, f"GP{Pico_P2w_settings.DSP_CHIP_SEL}"),
            reset=getattr(board, f"GP{Pico_P2w_settings.DSP_RST}"),
        )
        
        self.display = ST7796S(display_bus, width=self.width, height=self.height)
        #self.root_group = displayio.Group()  # Create a root group for the display

class HDMI(display):    
    '''
    Initializes the HDMI display object with the specified width and height.
    The display object is created using the videocore and framebufferio libraries.
    The display object is designed to work with CircuitPython and requires the appropriate libraries to be installed.
    '''
    def __init__(self, width=1920, height=1080, scale=1):
        super().__init__()  
        import displayio
        import framebufferio
        import videocore
        displayio.release_displays()
        fb = videocore.Framebuffer(width, height)
        self.display = framebufferio.Framebufferdisplay(fb)

    

class RGBMatrix(display):    
    '''
    Initializes the RGBMatrix display object with the specified width and height.
    The display object is created using the rgbmatrix and framebufferio libraries.
    The display object is designed to work with CircuitPython and requires the appropriate libraries to be installed.
    '''
    def __init__(self, width=1920, height=1080):
        super().__init__()  
        import rgbmatrix
        import framebufferio
        self.width = 64
        self.height = 64
        self.scale = 3
        matrix = rgbmatrix.RGBMatrix(
        width=self.width, height=self.height, bit_depth=1,
        rgb_pins=Pico_P2w_settings.RGB_PINS,
        addr_pins=Pico_P2w_settings.ADDR_PINS,
        clock_pin=Pico_P2w_settings.CLK_PIN, 
        latch_pin=Pico_P2w_settings.LATCH_PIN, 
        output_enable_pin=Pico_P2w_settings.OE_PIN,
        doublebuffer=True
        )
        self.display = framebufferio.Framebufferdisplay(matrix, auto_refresh=True)

    