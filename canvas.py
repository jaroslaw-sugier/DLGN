import tkinter
import serial

SCALE = 16
WIDTH, HEIGHT = 28 * SCALE, 28 * SCALE

root = tkinter.Tk()
root.title("Import from DLGN")

canvas = tkinter.Canvas(root, width=WIDTH, height=HEIGHT, highlightthickness=0)
canvas.pack()

# Create an empty bitmap image and attach it to the canvas
img = tkinter.PhotoImage(width=WIDTH, height=HEIGHT)
canvas.create_image((0, 0), image=img, anchor="nw")

# UART: open serial port
ser = serial.Serial("COM9", 115200, timeout=1)

def ReloadImg(event) -> None:
    # send the DLGN command
    ser.write( b"\x01" )

    # read the whole packet
    buf = ser.read( 3 + 2 + 28 * 28 // 8 + 3 * 10 )

    # Convert the data to the image
    idx_byte = 5    # skip 3B header & pos_x|y
    idx_bit = 0
    for y in range(0, 28*SCALE, SCALE):
        for x in range(0, 28*SCALE, SCALE):
            # get pixel color
            if ( buf[idx_byte] >> idx_bit ) & 1  == 1:    # Get the bit value (0 or 1)
                fill = "#ff0000"
            else:
                fill = "#000000"
            # mark the pixel
            canvas.create_rectangle(x, y, x + SCALE, y + SCALE, outline="#ffffff", width=0, fill=fill)
            # increment the pixel index
            if idx_bit == 7:
                idx_byte += 1
                idx_bit = 0
            else:
                idx_bit += 1

    cursor_X = buf[3]
    cursor_Y = buf[4]
    canvas.create_rectangle(cursor_X*SCALE, cursor_Y*SCALE, cursor_X*SCALE + SCALE, \
                            cursor_Y*SCALE + SCALE, outline="#0000ff", width=SCALE//4, fill="")


canvas.bind("<Button-1>", ReloadImg)
ReloadImg(None)  # initial load
root.mainloop()
