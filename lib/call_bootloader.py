import microcontroller as mc

# Set the bootloader pin high to enter bootloader mode
mc.on_next_reset(mc.RunMode.BOOTLOADER)
mc.reset()

