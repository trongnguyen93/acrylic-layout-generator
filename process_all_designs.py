#!/usr/bin/env python3
import pandas as pd
import requests
from PIL import Image
import os
from urllib.parse import urlparse
import time

def download_and_split_all_designs():
    """Tải và cắt tất cả ảnh design từ cả 2 file Excel"""
    
    # Danh sách file Excel
    excel_files = [
        "/Users/troyenguyen/121x79/excel_files/Aluffm_WL_01.10.2025_100.xlsx",
        "/Users/troyenguyen/121x79/excel_files/Aluffm_WL_02.10.2025_120.xlsx"
    ]
    
    # Tạo folder để lưu kết quả
    output_folder = "/Users/troyenguyen/121x79/all_split_images"
    print_folder = "/Users/troyenguyen/121x79/print_parts"
    cut_folder = "/Users/troyenguyen/121x79/cut_parts"
    
    os.makedirs(output_folder, exist_ok=True)
    os.makedirs(print_folder, exist_ok=True)
    os.makedirs(cut_folder, exist_ok=True)
    
    all_print_parts = []
    all_cut_parts = []
    processed_count = 0
    failed_count = 0
    
    for file_idx, excel_file in enumerate(excel_files, 1):
        print(f"\n{'='*60}")
        print(f"XỬ LÝ FILE EXCEL {file_idx}: {os.path.basename(excel_file)}")
        print(f"{'='*60}")
        
        try:
            df = pd.read_excel(excel_file)
            print(f"Số đơn hàng trong file: {len(df)}")
            
            for idx, row in df.iterrows():
                order_number = row['order_number']
                design_url = row['design']
                
                print(f"\nĐang xử lý đơn hàng {idx+1}/{len(df)}: {order_number}")
                
                try:
                    # Tải ảnh
                    response = requests.get(design_url, timeout=30)
                    response.raise_for_status()
                    
                    # Lưu ảnh gốc
                    original_filename = f"{order_number}_original.png"
                    original_path = os.path.join(output_folder, original_filename)
                    
                    with open(original_path, 'wb') as f:
                        f.write(response.content)
                    
                    # Mở và cắt ảnh
                    image = Image.open(original_path)
                    width, height = image.size
                    
                    # Cắt đôi theo chiều dọc
                    left_half = image.crop((0, 0, width // 2, height))
                    right_half = image.crop((width // 2, 0, width, height))
                    
                    # Lưu phần in (trái)
                    print_filename = f"{order_number}_print.png"
                    print_path = os.path.join(print_folder, print_filename)
                    left_half.save(print_path)
                    all_print_parts.append(print_path)
                    
                    # Lưu phần cắt (phải)
                    cut_filename = f"{order_number}_cut.png"
                    cut_path = os.path.join(cut_folder, cut_filename)
                    right_half.save(cut_path)
                    all_cut_parts.append(cut_path)
                    
                    processed_count += 1
                    print(f"  ✅ Thành công - Kích thước: {width}x{height}")
                    
                    # Nghỉ một chút để tránh spam server
                    time.sleep(0.5)
                    
                except Exception as e:
                    failed_count += 1
                    print(f"  ❌ Lỗi: {str(e)}")
                    continue
                    
        except Exception as e:
            print(f"Lỗi khi đọc file Excel {excel_file}: {str(e)}")
            continue
    
    print(f"\n{'='*60}")
    print(f"TỔNG KẾT XỬ LÝ")
    print(f"{'='*60}")
    print(f"✅ Thành công: {processed_count} ảnh")
    print(f"❌ Thất bại: {failed_count} ảnh")
    print(f"📁 Phần in: {len(all_print_parts)} ảnh")
    print(f"📁 Phần cắt: {len(all_cut_parts)} ảnh")
    
    return all_print_parts, all_cut_parts

def combine_images(image_paths, output_path, direction='vertical'):
    """Ghép các ảnh lại với nhau"""
    if not image_paths:
        print("Không có ảnh để ghép!")
        return None
    
    print(f"\nĐang ghép {len(image_paths)} ảnh...")
    
    # Mở ảnh đầu tiên để lấy kích thước
    first_image = Image.open(image_paths[0])
    width, height = first_image.size
    
    if direction == 'vertical':
        # Ghép theo chiều dọc
        total_height = height * len(image_paths)
        combined_image = Image.new('RGB', (width, total_height))
        
        for i, image_path in enumerate(image_paths):
            img = Image.open(image_path)
            combined_image.paste(img, (0, i * height))
            print(f"  Đã ghép ảnh {i+1}/{len(image_paths)}")
            
    else:  # horizontal
        # Ghép theo chiều ngang
        total_width = width * len(image_paths)
        combined_image = Image.new('RGB', (total_width, height))
        
        for i, image_path in enumerate(image_paths):
            img = Image.open(image_path)
            combined_image.paste(img, (i * width, 0))
            print(f"  Đã ghép ảnh {i+1}/{len(image_paths)}")
    
    # Lưu ảnh ghép
    combined_image.save(output_path)
    print(f"✅ Đã lưu ảnh ghép: {output_path}")
    print(f"📏 Kích thước: {combined_image.size}")
    
    return output_path

def main():
    print("🚀 BẮT ĐẦU XỬ LÝ TẤT CẢ ẢNH DESIGN")
    print("="*60)
    
    # Xử lý tất cả ảnh
    all_print_parts, all_cut_parts = download_and_split_all_designs()
    
    if all_print_parts:
        print(f"\n🖨️  GHÉP TẤT CẢ PHẦN IN")
        print("="*40)
        print_output = "/Users/troyenguyen/121x79/combined_print_parts.png"
        combine_images(all_print_parts, print_output, 'vertical')
    
    if all_cut_parts:
        print(f"\n✂️  GHÉP TẤT CẢ PHẦN CẮT")
        print("="*40)
        cut_output = "/Users/troyenguyen/121x79/combined_cut_parts.png"
        combine_images(all_cut_parts, cut_output, 'vertical')
    
    print(f"\n🎉 HOÀN THÀNH!")
    print("="*60)
    print("📁 Các file đã tạo:")
    print("  - combined_print_parts.png: Tất cả phần in ghép lại")
    print("  - combined_cut_parts.png: Tất cả phần cắt ghép lại")
    print("  - all_split_images/: Folder chứa ảnh gốc")
    print("  - print_parts/: Folder chứa tất cả phần in riêng lẻ")
    print("  - cut_parts/: Folder chứa tất cả phần cắt riêng lẻ")

if __name__ == "__main__":
    main()
