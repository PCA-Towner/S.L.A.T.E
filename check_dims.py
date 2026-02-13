import os
import struct

def get_image_info(file_path):
    with open(file_path, 'rb') as f:
        data = f.read(24)
        if data.startswith(b'\x89PNG\r\n\x1a\n'):
            w, h = struct.unpack('>LL', data[16:24])
            return w, h
        # WebP check (RIFF....WEBPVP8 )
        if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
             # simplified webp parsing might be needed or just skip
             return "webp", "webp"
    return None, None

files = [
    'src/slate-landing/public/assets/branding_a.png',
    'src/slate-landing/public/assets/branding_b.png',
    'src/slate-landing/public/assets/branding_c.png',
    'src/slate-landing/public/assets/slate_logo.png'
]

print("Checking image dimensions:")
for p in files:
    try:
        w, h = get_image_info(p)
        print(f"{p}: {w}x{h}")
    except Exception as e:
        print(f"{p}: Error {e}")
