from PIL import Image
import sys

input_path = sys.argv[1]
output_path = sys.argv[2]

if len(sys.argv) != 3:
    print(f"Usage: {sys.argv[0]} <input_path> <output_path>")
    exit()

img = Image.open(input_path)
bbox = img.getbbox()
img.crop(bbox).save(output_path)