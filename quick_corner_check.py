#!/usr/bin/env python3
import os
import glob
from PIL import Image, ImageDraw

def quick_corner_check(image_path):
    """Kiểm tra nhanh kích thước hình tròn ở 4 góc"""
    
    try:
        # Mở ảnh
        img = Image.open(image_path)
        width, height = img.size
        
        print(f"📄 {os.path.basename(image_path)} ({width}x{height}px)")
        
        # Kiểm tra 4 góc với vùng nhỏ
        corner_size = 200  # Chỉ kiểm tra vùng 200x200px ở mỗi góc
        
        corners = [
            ("Góc trên trái", (0, 0)),
            ("Góc trên phải", (width - corner_size, 0)),
            ("Góc dưới trái", (0, height - corner_size)),
            ("Góc dưới phải", (width - corner_size, height - corner_size))
        ]
        
        for name, (x, y) in corners:
            # Crop vùng góc
            corner_img = img.crop((x, y, x + corner_size, y + corner_size))
            
            # Chuyển sang grayscale
            gray = corner_img.convert('L')
            
            # Tìm pixel đen
            black_pixels = []
            for py in range(corner_img.height):
                for px in range(corner_img.width):
                    if gray.getpixel((px, py)) < 50:
                        black_pixels.append((px, py))
            
            if black_pixels:
                # Tính kích thước
                min_x = min(p[0] for p in black_pixels)
                max_x = max(p[0] for p in black_pixels)
                min_y = min(p[1] for p in black_pixels)
                max_y = max(p[1] for p in black_pixels)
                
                diameter = max(max_x - min_x, max_y - min_y)
                diameter_mm = diameter * 25.4 / 300  # DPI 300
                
                print(f"   {name}: {diameter}px ({diameter_mm:.2f}mm)")
            else:
                print(f"   {name}: Không tìm thấy hình tròn")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Lỗi: {str(e)}")
        return False

def main():
    print("🔍 KIỂM TRA NHANH KÍCH THƯỚC HÌNH TRÒN 4 GÓC")
    print("="*60)
    
    acrylic_folder = "/Users/troyenguyen/121x79/acrylic_layouts"
    png_files = glob.glob(os.path.join(acrylic_folder, "*.png"))
    
    if not png_files:
        print("❌ Không tìm thấy file PNG nào!")
        return
    
    print(f"📊 Kiểm tra {len(png_files)} file...")
    print("="*60)
    
    for i, file_path in enumerate(png_files, 1):
        print(f"\n[{i}/{len(png_files)}]")
        quick_corner_check(file_path)
    
    print(f"\n🎯 KÍCH THƯỚC MONG MUỐN: 6mm (~71px)")
    print("="*60)

if __name__ == "__main__":
    main()
