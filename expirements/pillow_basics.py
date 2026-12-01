from PIL import Image

# Create a blank image
image = Image.new("RGB", (800, 600), color="blue")

# Save it
image.save("sample.jpg")

# Open the saved image
opened_image = Image.open("sample.jpg")

# Print its properties
print(opened_image.format)
print(opened_image.size)
print(opened_image.width)
print(opened_image.height)
