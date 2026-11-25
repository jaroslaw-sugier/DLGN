from nicegui import ui
import serial

# Default serial settings
DEFAULT_PORT = "COM7"
DEFAULT_BAUD = 115200


def send_and_read_serial():
  port = port_input.value
  baud = int(baud_input.value)

  try:
    # Open connection, send a byte, and read response
    # timeout=1 ensures read doesn't block indefinitely if no data returns
    with serial.Serial(port, baud, timeout=1) as ser:
      # Send a single byte (e.g., hex 0x01)
      byte_to_send = b"\x01"
      ser.write(byte_to_send)
      log_area.value += f"-> Sent byte (hex): 0x01 to {port}\n"

      # Read all available bytes received from the COM port
      incoming_data = ser.read_all()

      if incoming_data:
        # Display raw bytes and their hexadecimal representation
        log_area.value += (
            f"<- Received: {incoming_data} (Hex: {incoming_data.hex()})\n"
        )
      else:
        log_area.value += "<- Received: No data response\n"

  except Exception as e:
    log_area.value += f"[Error]: {e}\n"

  # Scroll the log down (optional polish)
  log_area.update()


# --- UI Layout ---
ui.markdown("# Simple COM Port Web App")

with ui.column().classes("w-full max-w-md gap-4 p-4"):
  port_input = ui.input("COM Port", value=DEFAULT_PORT)
  baud_input = ui.input("Baud Rate", value=str(DEFAULT_BAUD))

  ui.button(
      "Send Byte & Read Response", on_click=send_and_read_serial
  ).props("color=primary w-full")

  ui.label("Communication Log:")
  log_area = ui.textarea().props("readonly rows=10").classes("w-full")

# Start the local web server
ui.run(port=8080, native=False)