#!/usr/bin/env python3
import pandas as pd
import requests
from PIL import Image
import os
from urllib.parse import urlparse

def download_and_split_design_image():
    """Tải một file design và cắt đôi theo chiều dọc"""
    
    # Đọc file Excel để lấy URL design
    excel_file = "/Users/troyenguyen/121x79/excel_files/Aluffm_WL_01.10.2025_100.xlsx"
    df = pd.read_excel(excel_file)
    
    # Lấy URL design đầu tiên
    design_url = df.iloc[0]['design']
    order_number = df.iloc[0]['order_number']
    
    print(f"Đang tải ảnh design cho đơn hàng: {order_number}")
    print(f"URL: {design_url}")
    
    try:
        # Tải ảnh từ URL
        response = requests.get(design_url, timeout=30)
        response.raise_for_status()
        
        # Tạo folder để lưu kết quả
        output_folder = "/Users/troyenguyen/121x79/split_images"
        os.makedirs(output_folder, exist_ok=True)
        
        # Lưu ảnh gốc
        original_filename = f"{order_number}_original.png"
        original_path = os.path.join(output_folder, original_filename)
        
        with open(original_path, 'wb') as f:
            f.write(response.content)
        
        print(f"Đã tải ảnh gốc: {original_path}")
        
        # Mở ảnh với PIL
        image = Image.open(original_path)
        width, height = image.size
        
        print(f"Kích thước ảnh gốc: {width} x {height} pixels")
        
        # Cắt đôi theo chiều dọc (chia width làm 2)
        left_half = image.crop((0, 0, width // 2, height))
        right_half = image.crop((width // 2, 0, width, height))
        
        # Lưu 2 phần đã cắt
        left_filename = f"{order_number}_print_part.png"  # Phần bên trái - ảnh in
        right_filename = f"{order_number}_cut_part.png"    # Phần bên phải - ảnh cắt
        
        left_path = os.path.join(output_folder, left_filename)
        right_path = os.path.join(output_folder, right_filename)
        
        left_half.save(left_path)
        right_half.save(right_path)
        
        print(f"Đã cắt ảnh thành 2 phần:")
        print(f"  - Ảnh in (trái): {left_path} - Kích thước: {width // 2} x {height}")
        print(f"  - Ảnh cắt (phải): {right_path} - Kích thước: {width // 2} x {height}")
        
        return {
            'original': original_path,
            'print_part': left_path,
            'cut_part': right_path,
            'dimensions': {'width': width, 'height': height}
        }
        
    except requests.exceptions.RequestException as e:
        print(f"Lỗi khi tải ảnh: {e}")
        return None
    except Exception as e:
        print(f"Lỗi khi xử lý ảnh: {e}")
        return None

if __name__ == "__main__":
    result = download_and_split_design_image()
    if result:
        print("\n✅ Hoàn thành! Đã cắt ảnh design thành 2 phần.")
    else:
        print("\n❌ Có lỗi xảy ra khi xử lý ảnh.")
