from PIL import Image

# 1. Create a 1bpp bitmap image (28x28), filled with white (1/255)
width, height = 28, 28
img = Image.new("1", (width, height), color=1)

# 2. Set 1-pixel dots in the 4 corners to black (0) so they are visible on white
img.putpixel((2, 2), 0)  # Top-left
img.putpixel((width - 3, 2), 0)  # Top-right
img.putpixel((2, height - 3), 0)  # Bottom-left
img.putpixel((width - 3, height - 3), 0)  # Bottom-right

# 3. Display it in a window (opens the default Windows photo viewer)
img.show()

# 4. Save as PNG in the current directory
img.save("bitmap_28x28.png")
print("Image saved successfully as 'bitmap_28x28.png'!")
