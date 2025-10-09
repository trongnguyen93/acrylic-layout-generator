#!/usr/bin/env python3
import pandas as pd
import requests
from PIL import Image, ImageDraw
import os
import math
import time
from io import BytesIO
import glob

# Kích thước chuẩn acrylic (121cm x 79cm)
ACRYLIC_WIDTH_CM = 121
ACRYLIC_HEIGHT_CM = 79
DPI = 300
ACRYLIC_WIDTH_PX = int(ACRYLIC_WIDTH_CM * DPI / 2.54)
ACRYLIC_HEIGHT_PX = int(ACRYLIC_HEIGHT_CM * DPI / 2.54)

# Kích thước góc tròn (6mm) và khoảng cách từ cạnh (1cm)
CORNER_DIAMETER_MM = 6
CORNER_DIAMETER_PX = int(CORNER_DIAMETER_MM * DPI / 25.4)
MARGIN_FROM_EDGE_CM = 1
MARGIN_FROM_EDGE_PX = int(MARGIN_FROM_EDGE_CM * DPI / 2.54)

# Kích thước ảnh theo loại sản phẩm
PRODUCT_SIZES = {
    'VerticalOrnament': 4,
    'VerticalOrnament-6inch': 6,
    'VerticalOrnament-size5': 5,
    'HorizontalOrnament13-size4-sample': 4,
    'HorizontalOrnament13-size5-sample': 5,
    'HorizontalOrnament13-size6-sample': 6,
}

# Cấu hình cắt ảnh theo product family
PRODUCT_SPLIT_CONFIG = {
    'HorizontalOrnament13': {
        'type': 'horizontal_3parts',  # Chia theo chiều cao (ngang) thành 3 phần
        'parts': {
            'cut': 0,    # Phần 1 (trên) là shape cắt
            'print': 1,  # Phần 2 (giữa) là hình in
            'unused': 2  # Phần 3 (dưới) không dùng
        }
    },
    'VerticalOrnament': {
        'type': 'vertical_2parts',  # Chia theo chiều dọc thành 2 phần
        'parts': {
            'print': 0,  # Phần trái là in
            'cut': 1     # Phần phải là cắt
        }
    }
}

def inch_to_pixel(inches, dpi=300):
    return int(inches * dpi)

def create_transparent_acrylic_template():
    template = Image.new('RGBA', (ACRYLIC_WIDTH_PX, ACRYLIC_HEIGHT_PX), (0, 0, 0, 0))
    draw = ImageDraw.Draw(template)
    
    corner_positions = [
        (MARGIN_FROM_EDGE_PX, MARGIN_FROM_EDGE_PX),
        (ACRYLIC_WIDTH_PX - MARGIN_FROM_EDGE_PX - CORNER_DIAMETER_PX, MARGIN_FROM_EDGE_PX),
        (MARGIN_FROM_EDGE_PX, ACRYLIC_HEIGHT_PX - MARGIN_FROM_EDGE_PX - CORNER_DIAMETER_PX),
        (ACRYLIC_WIDTH_PX - MARGIN_FROM_EDGE_PX - CORNER_DIAMETER_PX, ACRYLIC_HEIGHT_PX - MARGIN_FROM_EDGE_PX - CORNER_DIAMETER_PX)
    ]
    
    for x, y in corner_positions:
        draw.ellipse([x, y, x + CORNER_DIAMETER_PX, y + CORNER_DIAMETER_PX], fill='black')
    
    return template

def get_product_family(product_name):
    """Lấy product family từ tên sản phẩm"""
    for family in PRODUCT_SPLIT_CONFIG.keys():
        if product_name.startswith(family):
            return family
    return None

def split_image_by_config(image, product_name, part_type):
    """Cắt ảnh theo cấu hình của product family"""
    family = get_product_family(product_name)
    
    if not family or family not in PRODUCT_SPLIT_CONFIG:
        # Mặc định: chia đôi theo chiều dọc
        width, height = image.size
        if part_type == 'print':
            return image.crop((0, 0, width // 2, height))
        else:
            return image.crop((width // 2, 0, width, height))
    
    config = PRODUCT_SPLIT_CONFIG[family]
    width, height = image.size
    
    if config['type'] == 'horizontal_3parts':
        # Chia thành 3 phần theo chiều cao (ngang)
        part_height = height // 3
        part_index = config['parts'].get(part_type, 0)
        
        y_start = part_height * part_index
        y_end = y_start + part_height
        
        return image.crop((0, y_start, width, y_end))
    
    elif config['type'] == 'vertical_2parts':
        # Chia đôi theo chiều dọc
        part_index = config['parts'].get(part_type, 0)
        
        if part_index == 0:
            return image.crop((0, 0, width // 2, height))
        else:
            return image.crop((width // 2, 0, width, height))
    
    return image

def resize_image_for_product(image, product_type):
    size_inches = PRODUCT_SIZES.get(product_type, 4)
    size_pixels = inch_to_pixel(size_inches)
    resized = image.resize((size_pixels, size_pixels), Image.Resampling.LANCZOS)
    return resized

def download_image_fast(url, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=5, stream=True)
            response.raise_for_status()
            
            content = b''
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                if len(content) > 10 * 1024 * 1024:
                    break
            
            return content
        except Exception as e:
            if attempt == max_retries - 1:
                print(f"    ❌ Thất bại: {str(e)}")
                return None
            time.sleep(0.3)
    return None

def read_data_files(folder_path):
    all_data = []
    
    csv_files = glob.glob(os.path.join(folder_path, "*.csv"))
    excel_files = glob.glob(os.path.join(folder_path, "*.xlsx"))
    
    print(f"📁 Tìm thấy {len(csv_files)} file CSV và {len(excel_files)} file Excel")
    
    for csv_file in csv_files:
        try:
            print(f"  📄 Đọc CSV: {os.path.basename(csv_file)}")
            df = pd.read_csv(csv_file)
            all_data.append(df)
        except Exception as e:
            print(f"  ❌ Lỗi: {e}")
    
    for excel_file in excel_files:
        try:
            print(f"  📄 Đọc Excel: {os.path.basename(excel_file)}")
            df = pd.read_excel(excel_file)
            all_data.append(df)
        except Exception as e:
            print(f"  ❌ Lỗi: {e}")
    
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        print(f"✅ Tổng: {len(combined_df)} đơn hàng từ {len(all_data)} file")
        return combined_df
    return None

def process_all_designs_for_acrylic():
    output_folder = "/Users/troyenguyen/121x79/acrylic_layouts"
    os.makedirs(output_folder, exist_ok=True)
    
    excel_folder = "/Users/troyenguyen/121x79/excel_files"
    
    df = read_data_files(excel_folder)
    if df is None:
        return
    
    # Nhóm ảnh theo product family để gộp layout
    family_groups = {}
    
    layout_reports = []
    
    print("\n🔄 Đang tải và phân loại ảnh...")
    print("="*60)
    
    total_orders = len(df)
    processed_orders = 0
    failed_orders = 0
    total_images = 0
    
    print(f"📊 Tổng số đơn hàng: {total_orders}")
    print("="*60)
    
    for idx, row in df.iterrows():
        order_number = row['order_number']
        product = row['product']
        design_url = row['design']
        quantity = int(row['quantity']) if pd.notna(row['quantity']) else 1
        
        if product not in PRODUCT_SIZES:
            print(f"  ⚠️  Bỏ qua: {product}")
            continue
        
        # Xác định product family
        family = get_product_family(product)
        if not family:
            family = product
        
        # Khởi tạo nhóm nếu chưa có
        if family not in family_groups:
            family_groups[family] = {}
        
        # Khởi tạo size group
        size = PRODUCT_SIZES[product]
        if size not in family_groups[family]:
            family_groups[family][size] = {'print': [], 'cut': []}
        
        processed_orders += 1
        print(f"  📥 [{processed_orders}/{total_orders}] {order_number} - {product} - Qty: {quantity}")
        
        try:
            content = download_image_fast(design_url)
            if content is None:
                failed_orders += 1
                continue
            
            image = Image.open(BytesIO(content))
            
            # Cắt ảnh theo cấu hình
            print_part_raw = split_image_by_config(image, product, 'print')
            cut_part_raw = split_image_by_config(image, product, 'cut')
            
            # Resize theo kích thước sản phẩm
            print_part = resize_image_for_product(print_part_raw, product)
            cut_part = resize_image_for_product(cut_part_raw, product)
            
            order_info = {
                'order_number': order_number,
                'product': product,
                'quantity': quantity,
                'name': row['name'],
                'phone': row['phone'],
                'address1': row['address1'],
                'city': row['city'],
                'state': row['state'],
                'zip': row['zip'],
                'country': row['country']
            }
            
            # Nhân bản theo quantity
            for i in range(quantity):
                family_groups[family][size]['print'].append({
                    'image': print_part.copy(),
                    'order_info': order_info,
                    'copy_number': i + 1
                })
                family_groups[family][size]['cut'].append({
                    'image': cut_part.copy(),
                    'order_info': order_info,
                    'copy_number': i + 1
                })
                total_images += 1
            
            print(f"    ✅ Thành công - Đã tạo {quantity} bản copy")
            
        except Exception as e:
            failed_orders += 1
            print(f"    ❌ Lỗi: {str(e)}")
            continue
    
    print(f"\n✅ Hoàn thành:")
    print(f"   - Thành công: {processed_orders - failed_orders}/{total_orders}")
    print(f"   - Thất bại: {failed_orders}")
    print(f"   - Tổng ảnh: {total_images}")
    print("="*60)
    
    # Tạo layout thông minh: gộp các size lại
    for family, size_groups in family_groups.items():
        print(f"\n🎨 Tạo layout cho {family}...")
        print("-" * 40)
        
        # Gộp tất cả size vào cùng 1 layout để tiết kiệm
        for part_type in ['print', 'cut']:
            all_images = []
            
            # Thu thập tất cả ảnh từ các size
            for size, groups in size_groups.items():
                if groups[part_type]:
                    all_images.extend(groups[part_type])
            
            if not all_images:
                continue
            
            print(f"\n  {'🖨️  IN' if part_type == 'print' else '✂️  CẮT'}: {len(all_images)} ảnh từ {len(size_groups)} size khác nhau")
            
            # Tạo layout thông minh
            create_smart_mixed_layout(all_images, family, part_type, output_folder, layout_reports)
    
    create_excel_report(layout_reports, output_folder)

def create_smart_mixed_layout(images, family, part_type, output_folder, layout_reports):
    """Tạo layout thông minh với nhiều kích thước ảnh khác nhau"""
    
    # Sắp xếp ảnh theo kích thước giảm dần
    images_sorted = sorted(images, key=lambda x: x['image'].size[0], reverse=True)
    
    safe_margin = inch_to_pixel(0.4)
    available_width = ACRYLIC_WIDTH_PX - (MARGIN_FROM_EDGE_PX * 2) - (safe_margin * 2)
    available_height = ACRYLIC_HEIGHT_PX - (MARGIN_FROM_EDGE_PX * 2) - (safe_margin * 2)
    
    pages = []
    current_page = []
    current_y = 0
    current_row_height = 0
    current_x = 0
    
    for img_data in images_sorted:
        img_size = img_data['image'].size[0]
        
        # Kiểm tra xem có đủ chỗ trong dòng hiện tại không
        if current_x + img_size > available_width:
            # Xuống dòng mới
            current_y += current_row_height
            current_x = 0
            current_row_height = 0
            
            # Kiểm tra xem có đủ chỗ trong trang không
            if current_y + img_size > available_height:
                # Tạo trang mới
                if current_page:
                    pages.append(current_page)
                current_page = []
                current_y = 0
        
        # Thêm ảnh vào vị trí hiện tại
        current_page.append({
            'image_data': img_data,
            'x': current_x,
            'y': current_y,
            'size': img_size
        })
        
        current_x += img_size
        current_row_height = max(current_row_height, img_size)
    
    # Thêm trang cuối
    if current_page:
        pages.append(current_page)
    
    print(f"    📄 Tạo {len(pages)} trang với layout tối ưu")
    
    # Render các trang
    for page_num, page_images in enumerate(pages, 1):
        print(f"      🔄 Trang {page_num}/{len(pages)}...")
        
        template = create_transparent_acrylic_template()
        page_orders = []
        
        for item in page_images:
            x = MARGIN_FROM_EDGE_PX + safe_margin + item['x']
            y = MARGIN_FROM_EDGE_PX + safe_margin + item['y']
            
            template.paste(item['image_data']['image'], (x, y))
            page_orders.append(item['image_data']['order_info'])
        
        filename = f"{family}_{part_type}_page_{page_num:02d}.png"
        filepath = os.path.join(output_folder, filename)
        template.save(filepath)
        
        # Thống kê order
        order_summary = {}
        for order in page_orders:
            key = order['order_number']
            if key not in order_summary:
                order_summary[key] = {'order': order, 'count': 0}
            order_summary[key]['count'] += 1
        
        layout_reports.append({
            'file_name': filename,
            'product_family': family,
            'part_type': part_type,
            'page_number': page_num,
            'total_pages': len(pages),
            'images_in_page': len(page_images),
            'unique_orders': len(order_summary),
            'order_summary': ', '.join([f"{k} (x{v['count']})" for k, v in order_summary.items()])
        })
        
        for order_num, data in order_summary.items():
            order = data['order']
            layout_reports.append({
                'file_name': filename,
                'product_family': family,
                'part_type': part_type,
                'page_number': page_num,
                'order_number': order['order_number'],
                'quantity_in_page': data['count'],
                'total_quantity': order['quantity'],
                'customer_name': order['name'],
                'phone': order['phone'],
                'address': order['address1'],
                'city': order['city'],
                'state': order['state'],
                'zip': order['zip'],
                'country': order['country']
            })
        
        print(f"      ✅ {filename} ({len(page_images)} ảnh từ {len(order_summary)} đơn)")

def create_excel_report(layout_reports, output_folder):
    print(f"\n📊 Tạo báo cáo Excel...")
    
    df = pd.DataFrame(layout_reports)
    excel_path = os.path.join(output_folder, "acrylic_layout_report.xlsx")
    
    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        summary_df = df[df.get('unique_orders').notna()].copy()
        if not summary_df.empty:
            summary_df = summary_df[['file_name', 'product_family', 'part_type', 'page_number', 'total_pages', 'images_in_page', 'unique_orders', 'order_summary']]
            summary_df.to_excel(writer, sheet_name='Tổng quan', index=False)
        
        detail_df = df[df.get('order_number').notna()].copy()
        if not detail_df.empty:
            detail_df = detail_df[['file_name', 'product_family', 'part_type', 'page_number', 'order_number', 'quantity_in_page', 'total_quantity', 'customer_name', 'phone', 'address', 'city', 'state', 'zip', 'country']]
            detail_df.to_excel(writer, sheet_name='Chi tiết', index=False)
    
    print(f"  ✅ Đã lưu: {excel_path}")

def main():
    print("🚀 TẠO LAYOUT ACRYLIC THÔNG MINH")
    print("="*70)
    print(f"📏 Kích thước: {ACRYLIC_WIDTH_CM}x{ACRYLIC_HEIGHT_CM}cm")
    print(f"⚫ Góc tròn: {CORNER_DIAMETER_MM}mm")
    print(f"🔢 Xử lý quantity: Nhân bản ảnh")
    print(f"🎯 HorizontalOrnament13: Chia 3 phần dọc (cắt-in-bỏ)")
    print(f"📦 Gộp layout: Tiết kiệm nguyên liệu")
    print("="*70)
    
    process_all_designs_for_acrylic()
    
    print(f"\n🎉 HOÀN THÀNH!")

if __name__ == "__main__":
    main()
