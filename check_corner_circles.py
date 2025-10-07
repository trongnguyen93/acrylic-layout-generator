#!/usr/bin/env python3
import os
import glob
from PIL import Image, ImageDraw
import numpy as np

def detect_corner_circles(image_path):
    """Phát hiện và đo kích thước hình tròn ở 4 góc"""
    
    try:
        # Mở ảnh
        img = Image.open(image_path)
        width, height = img.size
        
        print(f"📄 File: {os.path.basename(image_path)}")
        print(f"   Kích thước ảnh: {width} x {height} pixels")
        
        # Chuyển sang grayscale để dễ xử lý
        gray = img.convert('L')
        
        # Tìm các pixel đen (hình tròn)
        black_pixels = []
        for y in range(height):
            for x in range(width):
                if gray.getpixel((x, y)) < 50:  # Pixel đen
                    black_pixels.append((x, y))
        
        if not black_pixels:
            print("   ❌ Không tìm thấy pixel đen nào!")
            return None
        
        # Phân nhóm pixel đen thành 4 cụm (4 góc)
        corners = []
        
        # Góc trên trái
        top_left = [p for p in black_pixels if p[0] < width//2 and p[1] < height//2]
        if top_left:
            min_x = min(p[0] for p in top_left)
            max_x = max(p[0] for p in top_left)
            min_y = min(p[1] for p in top_left)
            max_y = max(p[1] for p in top_left)
            corners.append({
                'name': 'Góc trên trái',
                'center': ((min_x + max_x) // 2, (min_y + max_y) // 2),
                'diameter': max(max_x - min_x, max_y - min_y),
                'width': max_x - min_x,
                'height': max_y - min_y,
                'pixel_count': len(top_left)
            })
        
        # Góc trên phải
        top_right = [p for p in black_pixels if p[0] >= width//2 and p[1] < height//2]
        if top_right:
            min_x = min(p[0] for p in top_right)
            max_x = max(p[0] for p in top_right)
            min_y = min(p[1] for p in top_right)
            max_y = max(p[1] for p in top_right)
            corners.append({
                'name': 'Góc trên phải',
                'center': ((min_x + max_x) // 2, (min_y + max_y) // 2),
                'diameter': max(max_x - min_x, max_y - min_y),
                'width': max_x - min_x,
                'height': max_y - min_y,
                'pixel_count': len(top_right)
            })
        
        # Góc dưới trái
        bottom_left = [p for p in black_pixels if p[0] < width//2 and p[1] >= height//2]
        if bottom_left:
            min_x = min(p[0] for p in bottom_left)
            max_x = max(p[0] for p in bottom_left)
            min_y = min(p[1] for p in bottom_left)
            max_y = max(p[1] for p in bottom_left)
            corners.append({
                'name': 'Góc dưới trái',
                'center': ((min_x + max_x) // 2, (min_y + max_y) // 2),
                'diameter': max(max_x - min_x, max_y - min_y),
                'width': max_x - min_x,
                'height': max_y - min_y,
                'pixel_count': len(bottom_left)
            })
        
        # Góc dưới phải
        bottom_right = [p for p in black_pixels if p[0] >= width//2 and p[1] >= height//2]
        if bottom_right:
            min_x = min(p[0] for p in bottom_right)
            max_x = max(p[0] for p in bottom_right)
            min_y = min(p[1] for p in bottom_right)
            max_y = max(p[1] for p in bottom_right)
            corners.append({
                'name': 'Góc dưới phải',
                'center': ((min_x + max_x) // 2, (min_y + max_y) // 2),
                'diameter': max(max_x - min_x, max_y - min_y),
                'width': max_x - min_x,
                'height': max_y - min_y,
                'pixel_count': len(bottom_right)
            })
        
        # Hiển thị kết quả
        print(f"   🔍 Tìm thấy {len(corners)} hình tròn:")
        
        for corner in corners:
            # Chuyển đổi pixel sang mm (DPI 300)
            dpi = 300
            diameter_mm = corner['diameter'] * 25.4 / dpi
            width_mm = corner['width'] * 25.4 / dpi
            height_mm = corner['height'] * 25.4 / dpi
            
            print(f"      {corner['name']}:")
            print(f"         Tâm: {corner['center']}")
            print(f"         Đường kính: {corner['diameter']}px ({diameter_mm:.2f}mm)")
            print(f"         Kích thước: {corner['width']}x{corner['height']}px ({width_mm:.2f}x{height_mm:.2f}mm)")
            print(f"         Số pixel: {corner['pixel_count']}")
        
        return corners
        
    except Exception as e:
        print(f"   ❌ Lỗi: {str(e)}")
        return None

def check_all_acrylic_files():
    """Kiểm tra tất cả file acrylic layout"""
    
    acrylic_folder = "/Users/troyenguyen/121x79/acrylic_layouts"
    
    print("🔍 KIỂM TRA KÍCH THƯỚC HÌNH TRÒN 4 GÓC")
    print("="*70)
    print(f"📁 Folder: {acrylic_folder}")
    print("="*70)
    
    # Tìm tất cả file PNG trong folder
    png_files = glob.glob(os.path.join(acrylic_folder, "*.png"))
    
    if not png_files:
        print("❌ Không tìm thấy file PNG nào!")
        return
    
    print(f"📊 Tìm thấy {len(png_files)} file PNG")
    print("="*70)
    
    all_corners = []
    
    for i, file_path in enumerate(png_files, 1):
        print(f"\n[{i}/{len(png_files)}]")
        corners = detect_corner_circles(file_path)
        if corners:
            all_corners.extend(corners)
        print("-" * 50)
    
    # Thống kê tổng quan
    if all_corners:
        print(f"\n📊 THỐNG KÊ TỔNG QUAN")
        print("="*70)
        
        diameters = [c['diameter'] for c in all_corners]
        diameters_mm = [d * 25.4 / 300 for d in diameters]
        
        print(f"Tổng số hình tròn: {len(all_corners)}")
        print(f"Đường kính trung bình: {np.mean(diameters):.1f}px ({np.mean(diameters_mm):.2f}mm)")
        print(f"Đường kính nhỏ nhất: {min(diameters)}px ({min(diameters_mm):.2f}mm)")
        print(f"Đường kính lớn nhất: {max(diameters)}px ({max(diameters_mm):.2f}mm)")
        print(f"Độ lệch chuẩn: {np.std(diameters):.1f}px ({np.std(diameters_mm):.2f}mm)")
        
        # Kiểm tra xem có đúng 6mm không
        expected_diameter_mm = 6.0
        expected_diameter_px = int(expected_diameter_mm * 300 / 25.4)  # ~71px
        
        print(f"\n🎯 SO SÁNH VỚI KÍCH THƯỚC MONG MUỐN:")
        print(f"Kích thước mong muốn: {expected_diameter_mm}mm ({expected_diameter_px}px)")
        
        correct_size = [d for d in diameters if abs(d - expected_diameter_px) <= 2]
        print(f"Số hình tròn đúng kích thước (±2px): {len(correct_size)}/{len(diameters)} ({len(correct_size)/len(diameters)*100:.1f}%)")
        
        if len(correct_size) == len(diameters):
            print("✅ Tất cả hình tròn đều đúng kích thước 6mm!")
        else:
            print("⚠️  Một số hình tròn không đúng kích thước 6mm")

def main():
    check_all_acrylic_files()

if __name__ == "__main__":
    main()
