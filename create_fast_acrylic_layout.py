#!/usr/bin/env python3
import pandas as pd
import requests
from PIL import Image, ImageDraw
import os
import math
from urllib.parse import urlparse
import time
from io import BytesIO

# Kích thước chuẩn acrylic (121cm x 79cm) - chuyển sang pixel với DPI 300
ACRYLIC_WIDTH_CM = 121
ACRYLIC_HEIGHT_CM = 79
DPI = 300
ACRYLIC_WIDTH_PX = int(ACRYLIC_WIDTH_CM * DPI / 2.54)  # 121cm = 14291px
ACRYLIC_HEIGHT_PX = int(ACRYLIC_HEIGHT_CM * DPI / 2.54)  # 79cm = 9331px

# Kích thước góc tròn (6mm) và khoảng cách từ cạnh (1cm)
CORNER_RADIUS_MM = 6
CORNER_RADIUS_PX = int(CORNER_RADIUS_MM * DPI / 25.4)  # 6mm = 71px
MARGIN_FROM_EDGE_CM = 1  # 1cm từ cạnh
MARGIN_FROM_EDGE_PX = int(MARGIN_FROM_EDGE_CM * DPI / 2.54)  # 1cm = 118px

# Kích thước ảnh theo loại sản phẩm (inch -> pixel với DPI 300)
PRODUCT_SIZES = {
    'VerticalOrnament': 4,  # 4 inch
    'VerticalOrnament-6inch': 6,  # 6 inch  
    'VerticalOrnament-size5': 5   # 5 inch
}

def inch_to_pixel(inches, dpi=300):
    """Chuyển đổi inch sang pixel"""
    return int(inches * dpi)

def create_transparent_acrylic_template():
    """Tạo template acrylic trong suốt với 4 góc tròn"""
    # Tạo ảnh trong suốt (RGBA)
    template = Image.new('RGBA', (ACRYLIC_WIDTH_PX, ACRYLIC_HEIGHT_PX), (0, 0, 0, 0))
    draw = ImageDraw.Draw(template)
    
    # Vẽ 4 góc tròn màu đen với khoảng cách 1cm từ cạnh
    corner_positions = [
        (MARGIN_FROM_EDGE_PX, MARGIN_FROM_EDGE_PX),  # Góc trên trái
        (ACRYLIC_WIDTH_PX - MARGIN_FROM_EDGE_PX - CORNER_RADIUS_PX * 2, MARGIN_FROM_EDGE_PX),  # Góc trên phải
        (MARGIN_FROM_EDGE_PX, ACRYLIC_HEIGHT_PX - MARGIN_FROM_EDGE_PX - CORNER_RADIUS_PX * 2),  # Góc dưới trái
        (ACRYLIC_WIDTH_PX - MARGIN_FROM_EDGE_PX - CORNER_RADIUS_PX * 2, ACRYLIC_HEIGHT_PX - MARGIN_FROM_EDGE_PX - CORNER_RADIUS_PX * 2)  # Góc dưới phải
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

def download_image_fast(url, max_retries=3):
    """Tải ảnh với retry và timeout ngắn"""
    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=5, stream=True)
            response.raise_for_status()
            
            # Đọc content trong chunks nhỏ
            content = b''
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                if len(content) > 10 * 1024 * 1024:  # Giới hạn 10MB
                    break
            
            return content
        except Exception as e:
            if attempt == max_retries - 1:
                print(f"    ❌ Thất bại sau {max_retries} lần thử: {str(e)}")
                return None
            time.sleep(0.5)
    return None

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
    
    # Lưu thông tin chi tiết cho báo cáo Excel
    layout_reports = []
    
    print("🔄 Đang tải và phân loại ảnh theo sản phẩm...")
    print("="*60)
    
    total_orders = 0
    processed_orders = 0
    failed_orders = 0
    
    # Đếm tổng số đơn hàng trước
    for excel_file in excel_files:
        df = pd.read_excel(excel_file)
        total_orders += len(df)
    
    print(f"📊 Tổng số đơn hàng cần xử lý: {total_orders}")
    print("="*60)
    
    for file_idx, excel_file in enumerate(excel_files, 1):
        print(f"\n📁 Xử lý file {file_idx}: {os.path.basename(excel_file)}")
        
        try:
            df = pd.read_excel(excel_file)
            file_processed = 0
            file_failed = 0
            
            for idx, row in df.iterrows():
                order_number = row['order_number']
                product = row['product']
                design_url = row['design']
                name = row['name']
                phone = row['phone']
                address1 = row['address1']
                city = row['city']
                state = row['state']
                zip_code = row['zip']
                country = row['country']
                
                if product not in product_groups:
                    continue
                
                processed_orders += 1
                print(f"  📥 [{processed_orders}/{total_orders}] {order_number} - {product}")
                
                try:
                    # Tải ảnh với timeout ngắn
                    content = download_image_fast(design_url)
                    if content is None:
                        failed_orders += 1
                        file_failed += 1
                        continue
                    
                    # Mở và cắt ảnh
                    image = Image.open(BytesIO(content))
                    width, height = image.size
                    
                    # Cắt đôi theo chiều dọc
                    left_half = image.crop((0, 0, width // 2, height))
                    right_half = image.crop((width // 2, 0, width, height))
                    
                    # Resize theo kích thước sản phẩm
                    print_part = resize_image_for_product(left_half, product)
                    cut_part = resize_image_for_product(right_half, product)
                    
                    # Thông tin đơn hàng
                    order_info = {
                        'order_number': order_number,
                        'product': product,
                        'name': name,
                        'phone': phone,
                        'address1': address1,
                        'city': city,
                        'state': state,
                        'zip': zip_code,
                        'country': country
                    }
                    
                    # Lưu vào nhóm tương ứng
                    product_groups[product]['print'].append({
                        'image': print_part,
                        'order_info': order_info
                    })
                    product_groups[product]['cut'].append({
                        'image': cut_part,
                        'order_info': order_info
                    })
                    
                    file_processed += 1
                    print(f"    ✅ Thành công ({file_processed} ảnh)")
                    
                except Exception as e:
                    failed_orders += 1
                    file_failed += 1
                    print(f"    ❌ Lỗi: {str(e)}")
                    continue
            
            print(f"\n  📊 File {file_idx} hoàn thành: {file_processed} thành công, {file_failed} thất bại")
                    
        except Exception as e:
            print(f"\n❌ Lỗi đọc file Excel: {str(e)}")
            continue
    
    print(f"\n✅ Hoàn thành tải ảnh: {processed_orders - failed_orders}/{total_orders} thành công, {failed_orders} thất bại")
    print("="*60)
    
    # Tạo layout cho từng loại sản phẩm
    for product_type, groups in product_groups.items():
        if not groups['print'] and not groups['cut']:
            continue
            
        print(f"\n🎨 Tạo layout cho {product_type}...")
        print("-" * 40)
        
        # Kích thước ảnh cho loại sản phẩm này
        image_size = inch_to_pixel(PRODUCT_SIZES[product_type])
        
        # Khoảng cách an toàn từ góc tròn (thêm 10mm buffer)
        safe_margin = inch_to_pixel(0.4)  # 10mm
        available_width = ACRYLIC_WIDTH_PX - (MARGIN_FROM_EDGE_PX * 2) - (safe_margin * 2)
        available_height = ACRYLIC_HEIGHT_PX - (MARGIN_FROM_EDGE_PX * 2) - (safe_margin * 2)
        
        # Tính layout lưới
        cols, rows = calculate_grid_layout(available_width, available_height, image_size)
        max_images_per_page = cols * rows
        
        print(f"  📏 Kích thước ảnh: {image_size}x{image_size}px")
        print(f"  📐 Layout: {cols} cột x {rows} dòng = {max_images_per_page} ảnh/trang")
        print(f"  📏 Khoảng cách từ cạnh: {MARGIN_FROM_EDGE_CM}cm")
        print(f"  ⚫ Bán kính góc tròn: {CORNER_RADIUS_MM}mm")
        
        # Xử lý phần in
        if groups['print']:
            print(f"\n  🖨️  Xử lý phần IN ({len(groups['print'])} ảnh)...")
            create_acrylic_pages(groups['print'], product_type, 'print', image_size, 
                               cols, rows, max_images_per_page, safe_margin, output_folder, layout_reports)
        
        # Xử lý phần cắt
        if groups['cut']:
            print(f"\n  ✂️  Xử lý phần CẮT ({len(groups['cut'])} ảnh)...")
            create_acrylic_pages(groups['cut'], product_type, 'cut', image_size,
                               cols, rows, max_images_per_page, safe_margin, output_folder, layout_reports)
    
    # Tạo file Excel báo cáo
    create_excel_report(layout_reports, output_folder)
    
    return layout_reports

def create_acrylic_pages(images, product_type, part_type, image_size, cols, rows, max_per_page, margin, output_folder, layout_reports):
    """Tạo các trang acrylic cho nhóm ảnh"""
    
    total_images = len(images)
    total_pages = math.ceil(total_images / max_per_page)
    
    print(f"    📄 Tạo {total_pages} trang...")
    
    for page in range(total_pages):
        print(f"      🔄 Đang tạo trang {page+1}/{total_pages}...")
        
        # Tạo template acrylic trong suốt
        template = create_transparent_acrylic_template()
        
        # Tính ảnh cho trang này
        start_idx = page * max_per_page
        end_idx = min(start_idx + max_per_page, total_images)
        page_images = images[start_idx:end_idx]
        
        # Lưu thông tin cho báo cáo
        page_orders = []
        
        # Sắp xếp ảnh vào layout
        for i, img_data in enumerate(page_images):
            row = i // cols
            col = i % cols
            
            # Vị trí đặt ảnh (cộng thêm margin từ cạnh)
            x = MARGIN_FROM_EDGE_PX + margin + (col * image_size)
            y = MARGIN_FROM_EDGE_PX + margin + (row * image_size)
            
            # Paste ảnh vào template
            template.paste(img_data['image'], (x, y))
            
            # Lưu thông tin đơn hàng
            page_orders.append(img_data['order_info'])
        
        # Lưu file
        filename = f"{product_type}_{part_type}_page_{page+1:02d}.png"
        filepath = os.path.join(output_folder, filename)
        template.save(filepath)
        
        # Lưu thông tin layout vào báo cáo
        layout_reports.append({
            'file_name': filename,
            'product_type': product_type,
            'part_type': part_type,
            'page_number': page + 1,
            'total_pages': total_pages,
            'images_in_page': len(page_images),
            'order_numbers': ', '.join([order['order_number'] for order in page_orders]),
            'total_orders': len(page_orders)
        })
        
        # Thêm chi tiết từng đơn hàng
        for order in page_orders:
            layout_reports.append({
                'file_name': filename,
                'product_type': product_type,
                'part_type': part_type,
                'page_number': page + 1,
                'total_pages': total_pages,
                'images_in_page': len(page_images),
                'order_numbers': order['order_number'],
                'total_orders': 1,
                'customer_name': order['name'],
                'phone': order['phone'],
                'address': order['address1'],
                'city': order['city'],
                'state': order['state'],
                'zip': order['zip'],
                'country': order['country']
            })
        
        print(f"      ✅ Trang {page+1}/{total_pages}: {filename} ({len(page_images)} ảnh)")

def create_excel_report(layout_reports, output_folder):
    """Tạo file Excel báo cáo layout"""
    print(f"\n📊 Tạo báo cáo Excel...")
    
    # Tạo DataFrame từ layout_reports
    df = pd.DataFrame(layout_reports)
    
    # Lưu file Excel
    excel_path = os.path.join(output_folder, "acrylic_layout_report.xlsx")
    
    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        # Sheet tổng quan
        summary_df = df[df['total_orders'] > 1].drop_duplicates(subset=['file_name'])
        summary_df = summary_df[['file_name', 'product_type', 'part_type', 'page_number', 'total_pages', 'images_in_page', 'total_orders', 'order_numbers']]
        summary_df.to_excel(writer, sheet_name='Tổng quan', index=False)
        
        # Sheet chi tiết
        detail_df = df[df['total_orders'] == 1]
        detail_df = detail_df[['file_name', 'product_type', 'part_type', 'page_number', 'order_numbers', 'customer_name', 'phone', 'address', 'city', 'state', 'zip', 'country']]
        detail_df.to_excel(writer, sheet_name='Chi tiết đơn hàng', index=False)
        
        # Sheet thống kê
        stats_data = []
        for product in df['product_type'].unique():
            for part in df['part_type'].unique():
                product_part_df = df[(df['product_type'] == product) & (df['part_type'] == part) & (df['total_orders'] > 1)]
                if not product_part_df.empty:
                    total_pages = product_part_df['total_pages'].iloc[0]
                    total_images = product_part_df['images_in_page'].sum()
                    total_orders = product_part_df['total_orders'].sum()
                    stats_data.append({
                        'Sản phẩm': product,
                        'Loại': part,
                        'Số trang': total_pages,
                        'Tổng ảnh': total_images,
                        'Tổng đơn hàng': total_orders
                    })
        
        stats_df = pd.DataFrame(stats_data)
        stats_df.to_excel(writer, sheet_name='Thống kê', index=False)
    
    print(f"  ✅ Đã lưu báo cáo: {excel_path}")

def main():
    print("🚀 TẠO LAYOUT ACRYLIC TRONG SUỐT CHUẨN (PHIÊN BẢN NHANH)")
    print("="*70)
    print(f"📏 Kích thước acrylic: {ACRYLIC_WIDTH_CM}cm x {ACRYLIC_HEIGHT_CM}cm")
    print(f"📐 Kích thước pixel: {ACRYLIC_WIDTH_PX} x {ACRYLIC_HEIGHT_PX}px")
    print(f"⚫ Bán kính góc tròn: {CORNER_RADIUS_MM}mm ({CORNER_RADIUS_PX}px)")
    print(f"📏 Khoảng cách từ cạnh: {MARGIN_FROM_EDGE_CM}cm ({MARGIN_FROM_EDGE_PX}px)")
    print(f"📊 DPI: {DPI}")
    print(f"🎨 Background: Trong suốt (RGBA)")
    print(f"⚡ Timeout: 5 giây, Retry: 3 lần")
    print("="*70)
    
    layout_reports = process_all_designs_for_acrylic()
    
    print(f"\n🎉 HOÀN THÀNH!")
    print("="*70)
    print("📁 Kết quả được lưu trong: /Users/troyenguyen/121x79/acrylic_layouts/")
    print("📋 Các file được tạo:")
    print("   - {product_type}_{print/cut}_page_{số_trang}.png (Layout ảnh)")
    print("   - acrylic_layout_report.xlsx (Báo cáo chi tiết)")
    print("\n📊 Báo cáo Excel bao gồm:")
    print("   - Sheet 'Tổng quan': Thông tin từng trang layout")
    print("   - Sheet 'Chi tiết đơn hàng': Thông tin khách hàng trong mỗi layout")
    print("   - Sheet 'Thống kê': Thống kê tổng quan theo sản phẩm")

if __name__ == "__main__":
    main()
