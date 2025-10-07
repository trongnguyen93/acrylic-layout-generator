#!/usr/bin/env python3
import pandas as pd
import requests
from PIL import Image, ImageDraw
import os
import math
from urllib.parse import urlparse
import time

# Kích thước chuẩn acrylic (121cm x 79cm) - chuyển sang pixel với DPI 300
ACRYLIC_WIDTH_CM = 121
ACRYLIC_HEIGHT_CM = 79
DPI = 300
ACRYLIC_WIDTH_PX = int(ACRYLIC_WIDTH_CM * DPI / 2.54)  # 121cm = 14291px
ACRYLIC_HEIGHT_PX = int(ACRYLIC_HEIGHT_CM * DPI / 2.54)  # 79cm = 9331px

# Kích thước góc tròn (6mm)
CORNER_RADIUS_MM = 6
CORNER_RADIUS_PX = int(CORNER_RADIUS_MM * DPI / 25.4)  # 6mm = 71px

# Kích thước ảnh theo loại sản phẩm (inch -> pixel với DPI 300)
PRODUCT_SIZES = {
    'VerticalOrnament': 4,  # 4 inch
    'VerticalOrnament-6inch': 6,  # 6 inch  
    'VerticalOrnament-size5': 5   # 5 inch
}

def inch_to_pixel(inches, dpi=300):
    """Chuyển đổi inch sang pixel"""
    return int(inches * dpi)

def create_acrylic_template():
    """Tạo template acrylic với 4 góc tròn"""
    # Tạo ảnh trắng
    template = Image.new('RGB', (ACRYLIC_WIDTH_PX, ACRYLIC_HEIGHT_PX), 'white')
    draw = ImageDraw.Draw(template)
    
    # Vẽ 4 góc tròn màu đen
    corner_positions = [
        (0, 0),  # Góc trên trái
        (ACRYLIC_WIDTH_PX - CORNER_RADIUS_PX * 2, 0),  # Góc trên phải
        (0, ACRYLIC_HEIGHT_PX - CORNER_RADIUS_PX * 2),  # Góc dưới trái
        (ACRYLIC_WIDTH_PX - CORNER_RADIUS_PX * 2, ACRYLIC_HEIGHT_PX - CORNER_RADIUS_PX * 2)  # Góc dưới phải
    ]
    
    for x, y in corner_positions:
        draw.ellipse([x, y, x + CORNER_RADIUS_PX * 2, y + CORNER_RADIUS_PX * 2], fill='black')
    
    return template

def resize_image_for_product(image, product_type):
    """Resize ảnh theo kích thước sản phẩm"""
    size_inches = PRODUCT_SIZES.get(product_type, 4)
    size_pixels = inch_to_pixel(size_inches)
    
    # Resize ảnh thành hình vuông
    resized = image.resize((size_pixels, size_pixels), Image.Resampling.LANCZOS)
    return resized

def calculate_grid_layout(available_width, available_height, image_size):
    """Tính toán layout lưới cho ảnh"""
    cols = available_width // image_size
    rows = available_height // image_size
    return cols, rows

def process_all_designs_for_acrylic():
    """Xử lý tất cả ảnh design cho layout acrylic"""
    
    # Tạo folder kết quả
    output_folder = "/Users/troyenguyen/121x79/acrylic_layouts"
    os.makedirs(output_folder, exist_ok=True)
    
    # Đọc dữ liệu từ cả 2 file Excel
    excel_files = [
        "/Users/troyenguyen/121x79/excel_files/Aluffm_WL_01.10.2025_100.xlsx",
        "/Users/troyenguyen/121x79/excel_files/Aluffm_WL_02.10.2025_120.xlsx"
    ]
    
    # Nhóm ảnh theo loại sản phẩm
    product_groups = {
        'VerticalOrnament': {'print': [], 'cut': []},
        'VerticalOrnament-6inch': {'print': [], 'cut': []},
        'VerticalOrnament-size5': {'print': [], 'cut': []}
    }
    
    print("🔄 Đang tải và phân loại ảnh theo sản phẩm...")
    
    for file_idx, excel_file in enumerate(excel_files, 1):
        print(f"\n📁 Xử lý file {file_idx}: {os.path.basename(excel_file)}")
        
        try:
            df = pd.read_excel(excel_file)
            
            for idx, row in df.iterrows():
                order_number = row['order_number']
                product = row['product']
                design_url = row['design']
                
                if product not in product_groups:
                    continue
                
                print(f"  📥 {order_number} - {product}")
                
                try:
                    # Tải ảnh
                    response = requests.get(design_url, timeout=30)
                    response.raise_for_status()
                    
                    # Mở và cắt ảnh
                    from io import BytesIO
                    image = Image.open(BytesIO(response.content))
                    width, height = image.size
                    
                    # Cắt đôi theo chiều dọc
                    left_half = image.crop((0, 0, width // 2, height))
                    right_half = image.crop((width // 2, 0, width, height))
                    
                    # Resize theo kích thước sản phẩm
                    print_part = resize_image_for_product(left_half, product)
                    cut_part = resize_image_for_product(right_half, product)
                    
                    # Lưu vào nhóm tương ứng
                    product_groups[product]['print'].append({
                        'image': print_part,
                        'order': order_number
                    })
                    product_groups[product]['cut'].append({
                        'image': cut_part,
                        'order': order_number
                    })
                    
                    time.sleep(0.3)  # Nghỉ để tránh spam server
                    
                except Exception as e:
                    print(f"    ❌ Lỗi: {str(e)}")
                    continue
                    
        except Exception as e:
            print(f"❌ Lỗi đọc file Excel: {str(e)}")
            continue
    
    # Tạo layout cho từng loại sản phẩm
    for product_type, groups in product_groups.items():
        if not groups['print'] and not groups['cut']:
            continue
            
        print(f"\n🎨 Tạo layout cho {product_type}...")
        
        # Kích thước ảnh cho loại sản phẩm này
        image_size = inch_to_pixel(PRODUCT_SIZES[product_type])
        
        # Khoảng cách an toàn từ góc tròn (thêm 10mm buffer)
        safe_margin = inch_to_pixel(0.4)  # 10mm
        available_width = ACRYLIC_WIDTH_PX - (safe_margin * 2)
        available_height = ACRYLIC_HEIGHT_PX - (safe_margin * 2)
        
        # Tính layout lưới
        cols, rows = calculate_grid_layout(available_width, available_height, image_size)
        max_images_per_page = cols * rows
        
        print(f"  📏 Kích thước ảnh: {image_size}x{image_size}px")
        print(f"  📐 Layout: {cols} cột x {rows} dòng = {max_images_per_page} ảnh/trang")
        
        # Xử lý phần in
        if groups['print']:
            create_acrylic_pages(groups['print'], product_type, 'print', image_size, 
                               cols, rows, max_images_per_page, safe_margin, output_folder)
        
        # Xử lý phần cắt
        if groups['cut']:
            create_acrylic_pages(groups['cut'], product_type, 'cut', image_size,
                               cols, rows, max_images_per_page, safe_margin, output_folder)

def create_acrylic_pages(images, product_type, part_type, image_size, cols, rows, max_per_page, margin, output_folder):
    """Tạo các trang acrylic cho nhóm ảnh"""
    
    total_images = len(images)
    total_pages = math.ceil(total_images / max_per_page)
    
    print(f"  📄 {part_type.upper()}: {total_images} ảnh -> {total_pages} trang")
    
    for page in range(total_pages):
        # Tạo template acrylic
        template = create_acrylic_template()
        
        # Tính ảnh cho trang này
        start_idx = page * max_per_page
        end_idx = min(start_idx + max_per_page, total_images)
        page_images = images[start_idx:end_idx]
        
        # Sắp xếp ảnh vào layout
        for i, img_data in enumerate(page_images):
            row = i // cols
            col = i % cols
            
            # Vị trí đặt ảnh
            x = margin + (col * image_size)
            y = margin + (row * image_size)
            
            # Paste ảnh vào template
            template.paste(img_data['image'], (x, y))
        
        # Lưu file
        filename = f"{product_type}_{part_type}_page_{page+1:02d}.png"
        filepath = os.path.join(output_folder, filename)
        template.save(filepath)
        
        print(f"    💾 Đã lưu: {filename} ({len(page_images)} ảnh)")

def main():
    print("🚀 TẠO LAYOUT ACRYLIC CHUẨN")
    print("="*50)
    print(f"📏 Kích thước acrylic: {ACRYLIC_WIDTH_CM}cm x {ACRYLIC_HEIGHT_CM}cm")
    print(f"📐 Kích thước pixel: {ACRYLIC_WIDTH_PX} x {ACRYLIC_HEIGHT_PX}px")
    print(f"⚫ Bán kính góc tròn: {CORNER_RADIUS_MM}mm ({CORNER_RADIUS_PX}px)")
    print(f"📊 DPI: {DPI}")
    print("="*50)
    
    process_all_designs_for_acrylic()
    
    print(f"\n🎉 HOÀN THÀNH!")
    print("="*50)
    print("📁 Kết quả được lưu trong: /Users/troyenguyen/121x79/acrylic_layouts/")
    print("📋 Các file được tạo theo format:")
    print("   - {product_type}_{print/cut}_page_{số_trang}.png")

if __name__ == "__main__":
    main()
