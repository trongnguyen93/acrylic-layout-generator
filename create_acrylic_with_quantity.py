#!/usr/bin/env python3
import pandas as pd
import requests
from PIL import Image, ImageDraw
import os
import math
import time
from io import BytesIO
import glob

# Kích thước chuẩn acrylic (121cm x 79cm) - chuyển sang pixel với DPI 300
ACRYLIC_WIDTH_CM = 121
ACRYLIC_HEIGHT_CM = 79
DPI = 300
ACRYLIC_WIDTH_PX = int(ACRYLIC_WIDTH_CM * DPI / 2.54)  # 121cm = 14291px
ACRYLIC_HEIGHT_PX = int(ACRYLIC_HEIGHT_CM * DPI / 2.54)  # 79cm = 9331px

# Kích thước góc tròn (6mm) và khoảng cách từ cạnh (1cm)
CORNER_DIAMETER_MM = 6  # Đường kính 6mm
CORNER_DIAMETER_PX = int(CORNER_DIAMETER_MM * DPI / 25.4)  # 6mm = 71px
MARGIN_FROM_EDGE_CM = 1  # 1cm từ cạnh
MARGIN_FROM_EDGE_PX = int(MARGIN_FROM_EDGE_CM * DPI / 2.54)  # 1cm = 118px

# Kích thước ảnh theo loại sản phẩm (inch -> pixel với DPI 300)
PRODUCT_SIZES = {
    'VerticalOrnament': 4,  # 4 inch
    'VerticalOrnament-6inch': 6,  # 6 inch  
    'VerticalOrnament-size5': 5,  # 5 inch
    'HorizontalOrnament13-size4-sample': 4,  # 4 inch
    'HorizontalOrnament13-size5-sample': 5,  # 5 inch
    'HorizontalOrnament13-size6-sample': 6,  # 6 inch
}

def inch_to_pixel(inches, dpi=300):
    """Chuyển đổi inch sang pixel"""
    return int(inches * dpi)

def create_transparent_acrylic_template():
    """Tạo template acrylic trong suốt với 4 góc tròn 6mm"""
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

def resize_image_for_product(image, product_type):
    """Resize ảnh theo kích thước sản phẩm"""
    size_inches = PRODUCT_SIZES.get(product_type, 4)
    size_pixels = inch_to_pixel(size_inches)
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
            
            content = b''
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                if len(content) > 10 * 1024 * 1024:
                    break
            
            return content
        except Exception as e:
            if attempt == max_retries - 1:
                print(f"    ❌ Thất bại sau {max_retries} lần thử: {str(e)}")
                return None
            time.sleep(0.3)
    return None

def read_data_files(folder_path):
    """Đọc tất cả file CSV và Excel trong folder"""
    all_data = []
    
    # Tìm tất cả file CSV và Excel
    csv_files = glob.glob(os.path.join(folder_path, "*.csv"))
    excel_files = glob.glob(os.path.join(folder_path, "*.xlsx"))
    
    print(f"📁 Tìm thấy {len(csv_files)} file CSV và {len(excel_files)} file Excel")
    
    # Đọc file CSV
    for csv_file in csv_files:
        try:
            print(f"  📄 Đọc CSV: {os.path.basename(csv_file)}")
            df = pd.read_csv(csv_file)
            all_data.append(df)
        except Exception as e:
            print(f"  ❌ Lỗi đọc CSV {csv_file}: {e}")
    
    # Đọc file Excel
    for excel_file in excel_files:
        try:
            print(f"  📄 Đọc Excel: {os.path.basename(excel_file)}")
            df = pd.read_excel(excel_file)
            all_data.append(df)
        except Exception as e:
            print(f"  ❌ Lỗi đọc Excel {excel_file}: {e}")
    
    # Gộp tất cả data lại
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        print(f"✅ Tổng cộng: {len(combined_df)} đơn hàng từ {len(all_data)} file")
        return combined_df
    else:
        print("❌ Không có dữ liệu!")
        return None

def process_all_designs_for_acrylic():
    """Xử lý tất cả ảnh design cho layout acrylic"""
    
    output_folder = "/Users/troyenguyen/121x79/acrylic_layouts"
    os.makedirs(output_folder, exist_ok=True)
    
    excel_folder = "/Users/troyenguyen/121x79/excel_files"
    
    # Đọc tất cả file
    df = read_data_files(excel_folder)
    if df is None:
        return
    
    # Nhóm ảnh theo loại sản phẩm
    product_groups = {}
    for product in df['product'].unique():
        if product in PRODUCT_SIZES:
            product_groups[product] = {'print': [], 'cut': []}
    
    layout_reports = []
    
    print("\n🔄 Đang tải và phân loại ảnh theo sản phẩm...")
    print("="*60)
    
    total_orders = len(df)
    processed_orders = 0
    failed_orders = 0
    total_images = 0  # Tổng số ảnh sau khi nhân với quantity
    
    print(f"📊 Tổng số đơn hàng: {total_orders}")
    print("="*60)
    
    for idx, row in df.iterrows():
        order_number = row['order_number']
        product = row['product']
        design_url = row['design']
        quantity = int(row['quantity']) if pd.notna(row['quantity']) else 1
        name = row['name']
        phone = row['phone']
        address1 = row['address1']
        city = row['city']
        state = row['state']
        zip_code = row['zip']
        country = row['country']
        
        if product not in product_groups:
            print(f"  ⚠️  Bỏ qua sản phẩm không hỗ trợ: {product}")
            continue
        
        processed_orders += 1
        print(f"  📥 [{processed_orders}/{total_orders}] {order_number} - {product} - Quantity: {quantity}")
        
        try:
            # Tải ảnh
            content = download_image_fast(design_url)
            if content is None:
                failed_orders += 1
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
                'quantity': quantity,
                'name': name,
                'phone': phone,
                'address1': address1,
                'city': city,
                'state': state,
                'zip': zip_code,
                'country': country
            }
            
            # Lưu vào nhóm tương ứng với số lượng theo quantity
            for i in range(quantity):
                product_groups[product]['print'].append({
                    'image': print_part.copy(),
                    'order_info': order_info,
                    'copy_number': i + 1
                })
                product_groups[product]['cut'].append({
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
    
    print(f"\n✅ Hoàn thành tải ảnh:")
    print(f"   - Đơn hàng thành công: {processed_orders - failed_orders}/{total_orders}")
    print(f"   - Đơn hàng thất bại: {failed_orders}")
    print(f"   - Tổng số ảnh (sau khi nhân quantity): {total_images}")
    print("="*60)
    
    # Tạo layout cho từng loại sản phẩm
    for product_type, groups in product_groups.items():
        if not groups['print'] and not groups['cut']:
            continue
            
        print(f"\n🎨 Tạo layout cho {product_type}...")
        print("-" * 40)
        
        # Kích thước ảnh cho loại sản phẩm này
        image_size = inch_to_pixel(PRODUCT_SIZES[product_type])
        
        # Khoảng cách an toàn
        safe_margin = inch_to_pixel(0.4)
        available_width = ACRYLIC_WIDTH_PX - (MARGIN_FROM_EDGE_PX * 2) - (safe_margin * 2)
        available_height = ACRYLIC_HEIGHT_PX - (MARGIN_FROM_EDGE_PX * 2) - (safe_margin * 2)
        
        # Tính layout lưới
        cols, rows = calculate_grid_layout(available_width, available_height, image_size)
        max_images_per_page = cols * rows
        
        print(f"  📏 Kích thước ảnh: {image_size}x{image_size}px")
        print(f"  📐 Layout: {cols} cột x {rows} dòng = {max_images_per_page} ảnh/trang")
        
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

def create_acrylic_pages(images, product_type, part_type, image_size, cols, rows, max_per_page, margin, output_folder, layout_reports):
    """Tạo các trang acrylic cho nhóm ảnh"""
    
    total_images = len(images)
    total_pages = math.ceil(total_images / max_per_page)
    
    print(f"    📄 Tạo {total_pages} trang...")
    
    for page in range(total_pages):
        print(f"      🔄 Đang tạo trang {page+1}/{total_pages}...")
        
        template = create_transparent_acrylic_template()
        
        start_idx = page * max_per_page
        end_idx = min(start_idx + max_per_page, total_images)
        page_images = images[start_idx:end_idx]
        
        page_orders = []
        
        for i, img_data in enumerate(page_images):
            row = i // cols
            col = i % cols
            
            x = MARGIN_FROM_EDGE_PX + margin + (col * image_size)
            y = MARGIN_FROM_EDGE_PX + margin + (row * image_size)
            
            template.paste(img_data['image'], (x, y))
            page_orders.append(img_data['order_info'])
        
        filename = f"{product_type}_{part_type}_page_{page+1:02d}.png"
        filepath = os.path.join(output_folder, filename)
        template.save(filepath)
        
        # Tạo danh sách order với quantity
        order_summary = {}
        for order in page_orders:
            key = order['order_number']
            if key not in order_summary:
                order_summary[key] = {'order': order, 'count': 0}
            order_summary[key]['count'] += 1
        
        layout_reports.append({
            'file_name': filename,
            'product_type': product_type,
            'part_type': part_type,
            'page_number': page + 1,
            'total_pages': total_pages,
            'images_in_page': len(page_images),
            'unique_orders': len(order_summary),
            'order_summary': ', '.join([f"{k} (x{v['count']})" for k, v in order_summary.items()])
        })
        
        # Chi tiết từng đơn hàng
        for order_num, data in order_summary.items():
            order = data['order']
            layout_reports.append({
                'file_name': filename,
                'product_type': product_type,
                'part_type': part_type,
                'page_number': page + 1,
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
        
        print(f"      ✅ Trang {page+1}/{total_pages}: {filename} ({len(page_images)} ảnh từ {len(order_summary)} đơn hàng)")

def create_excel_report(layout_reports, output_folder):
    """Tạo file Excel báo cáo layout"""
    print(f"\n📊 Tạo báo cáo Excel...")
    
    df = pd.DataFrame(layout_reports)
    excel_path = os.path.join(output_folder, "acrylic_layout_report.xlsx")
    
    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        # Sheet tổng quan
        summary_df = df[df.get('unique_orders').notna()].copy()
        if not summary_df.empty:
            summary_df = summary_df[['file_name', 'product_type', 'part_type', 'page_number', 'total_pages', 'images_in_page', 'unique_orders', 'order_summary']]
            summary_df.to_excel(writer, sheet_name='Tổng quan', index=False)
        
        # Sheet chi tiết
        detail_df = df[df.get('order_number').notna()].copy()
        if not detail_df.empty:
            detail_df = detail_df[['file_name', 'product_type', 'part_type', 'page_number', 'order_number', 'quantity_in_page', 'total_quantity', 'customer_name', 'phone', 'address', 'city', 'state', 'zip', 'country']]
            detail_df.to_excel(writer, sheet_name='Chi tiết đơn hàng', index=False)
    
    print(f"  ✅ Đã lưu báo cáo: {excel_path}")

def main():
    print("🚀 TẠO LAYOUT ACRYLIC VỚI XỬ LÝ QUANTITY")
    print("="*70)
    print(f"📏 Kích thước acrylic: {ACRYLIC_WIDTH_CM}cm x {ACRYLIC_HEIGHT_CM}cm")
    print(f"⚫ Đường kính góc tròn: {CORNER_DIAMETER_MM}mm ({CORNER_DIAMETER_PX}px)")
    print(f"📊 DPI: {DPI}")
    print(f"🎨 Background: Trong suốt (RGBA)")
    print(f"📁 Hỗ trợ: CSV và Excel")
    print(f"🔢 Xử lý quantity: Nhân bản ảnh theo số lượng")
    print("="*70)
    
    process_all_designs_for_acrylic()
    
    print(f"\n🎉 HOÀN THÀNH!")
    print("="*70)

if __name__ == "__main__":
    main()
