#!/usr/bin/env python3
import os
import glob
from PIL import Image, ImageDraw
import re

def find_matching_files(acrylic_layouts_folder):
    """Tìm các cặp file in và file cắt tương ứng"""
    
    # Tìm tất cả file print và cut
    print_files = glob.glob(os.path.join(acrylic_layouts_folder, "*_print_*.png"))
    cut_files = glob.glob(os.path.join(acrylic_layouts_folder, "*_cut_*.png"))
    
    print(f"📁 Tìm thấy {len(print_files)} file print và {len(cut_files)} file cut")
    
    # Tạo dictionary để ghép cặp
    print_dict = {}
    cut_dict = {}
    
    # Phân loại file print theo product_type và page
    for print_file in print_files:
        filename = os.path.basename(print_file)
        # Extract product_type và page từ tên file
        # Format: {product_type}_print_page_{page}.png
        match = re.match(r'(.+)_print_page_(\d+)\.png', filename)
        if match:
            product_type = match.group(1)
            page = match.group(2)
            key = f"{product_type}_page_{page}"
            print_dict[key] = print_file
    
    # Phân loại file cut theo product_type và page
    for cut_file in cut_files:
        filename = os.path.basename(cut_file)
        # Extract product_type và page từ tên file
        # Format: {product_type}_cut_page_{page}.png
        match = re.match(r'(.+)_cut_page_(\d+)\.png', filename)
        if match:
            product_type = match.group(1)
            page = match.group(2)
            key = f"{product_type}_page_{page}"
            cut_dict[key] = cut_file
    
    # Tìm các cặp khớp
    matching_pairs = []
    for key in print_dict:
        if key in cut_dict:
            matching_pairs.append({
                'key': key,
                'print_file': print_dict[key],
                'cut_file': cut_dict[key],
                'product_type': key.split('_page_')[0],
                'page': key.split('_page_')[1]
            })
        else:
            print(f"⚠️  Không tìm thấy file cut tương ứng cho: {key}")
    
    for key in cut_dict:
        if key not in print_dict:
            print(f"⚠️  Không tìm thấy file print tương ứng cho: {key}")
    
    print(f"✅ Tìm thấy {len(matching_pairs)} cặp file khớp")
    return matching_pairs

def create_overlay_image(print_file, cut_file, output_file, opacity=70):
    """Tạo ảnh overlay từ file print và cut với opacity"""
    
    try:
        # Mở ảnh print và cut
        print_img = Image.open(print_file).convert('RGBA')
        cut_img = Image.open(cut_file).convert('RGBA')
        
        # Kiểm tra kích thước
        if print_img.size != cut_img.size:
            print(f"⚠️  Kích thước khác nhau: Print {print_img.size} vs Cut {cut_img.size}")
            # Resize cut_img để khớp với print_img
            cut_img = cut_img.resize(print_img.size, Image.Resampling.LANCZOS)
        
        # Tạo ảnh nền trong suốt
        overlay = Image.new('RGBA', print_img.size, (0, 0, 0, 0))
        
        # Paste ảnh print làm nền
        overlay.paste(print_img, (0, 0))
        
        # Tạo ảnh cut với opacity
        cut_with_opacity = Image.new('RGBA', cut_img.size, (0, 0, 0, 0))
        
        # Áp dụng opacity cho ảnh cut
        alpha = int(255 * opacity / 100)
        cut_alpha = cut_img.copy()
        cut_alpha.putalpha(alpha)
        
        # Paste ảnh cut lên ảnh print
        overlay = Image.alpha_composite(overlay, cut_alpha)
        
        # Lưu ảnh overlay
        overlay.save(output_file, 'PNG')
        
        return True
        
    except Exception as e:
        print(f"❌ Lỗi tạo overlay: {str(e)}")
        return False

def create_overlay_check():
    """Tạo tất cả ảnh overlay để kiểm tra"""
    
    # Đường dẫn folder
    acrylic_layouts_folder = "/Users/troyenguyen/121x79/acrylic_layouts"
    overlay_folder = "/Users/troyenguyen/121x79/overlay_check"
    
    # Tạo folder output
    os.makedirs(overlay_folder, exist_ok=True)
    
    print("🔍 KIỂM TRA OVERLAY FILE IN VÀ FILE CẮT")
    print("="*60)
    print(f"📁 Folder input: {acrylic_layouts_folder}")
    print(f"📁 Folder output: {overlay_folder}")
    print(f"🎨 Opacity: 70%")
    print("="*60)
    
    # Tìm các cặp file khớp
    matching_pairs = find_matching_files(acrylic_layouts_folder)
    
    if not matching_pairs:
        print("❌ Không tìm thấy cặp file nào để xử lý!")
        return
    
    print(f"\n🔄 Bắt đầu tạo overlay cho {len(matching_pairs)} cặp file...")
    print("-" * 60)
    
    success_count = 0
    failed_count = 0
    
    for i, pair in enumerate(matching_pairs, 1):
        print(f"\n[{i}/{len(matching_pairs)}] Xử lý: {pair['key']}")
        print(f"  📄 Print: {os.path.basename(pair['print_file'])}")
        print(f"  ✂️  Cut: {os.path.basename(pair['cut_file'])}")
        
        # Tạo tên file output
        output_filename = f"{pair['key']}_overlay_70opacity.png"
        output_path = os.path.join(overlay_folder, output_filename)
        
        # Tạo overlay
        if create_overlay_image(pair['print_file'], pair['cut_file'], output_path, opacity=70):
            print(f"  ✅ Thành công: {output_filename}")
            success_count += 1
        else:
            print(f"  ❌ Thất bại: {output_filename}")
            failed_count += 1
    
    print(f"\n📊 KẾT QUẢ")
    print("="*60)
    print(f"✅ Thành công: {success_count} file")
    print(f"❌ Thất bại: {failed_count} file")
    print(f"📁 Kết quả lưu tại: {overlay_folder}")
    
    # Tạo file báo cáo
    create_overlay_report(matching_pairs, overlay_folder, success_count, failed_count)

def create_overlay_report(matching_pairs, overlay_folder, success_count, failed_count):
    """Tạo báo cáo overlay"""
    
    report_path = os.path.join(overlay_folder, "overlay_check_report.txt")
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("BÁO CÁO KIỂM TRA OVERLAY FILE IN VÀ FILE CẮT\n")
        f.write("="*60 + "\n\n")
        f.write(f"Tổng số cặp file: {len(matching_pairs)}\n")
        f.write(f"Thành công: {success_count}\n")
        f.write(f"Thất bại: {failed_count}\n")
        f.write(f"Opacity: 70%\n\n")
        
        f.write("CHI TIẾT CÁC CẶP FILE:\n")
        f.write("-" * 60 + "\n")
        
        for i, pair in enumerate(matching_pairs, 1):
            f.write(f"\n{i}. {pair['key']}\n")
            f.write(f"   Sản phẩm: {pair['product_type']}\n")
            f.write(f"   Trang: {pair['page']}\n")
            f.write(f"   File print: {os.path.basename(pair['print_file'])}\n")
            f.write(f"   File cut: {os.path.basename(pair['cut_file'])}\n")
            f.write(f"   File overlay: {pair['key']}_overlay_70opacity.png\n")
    
    print(f"📄 Đã tạo báo cáo: {report_path}")

def analyze_overlap_patterns(overlay_folder):
    """Phân tích các pattern trùng lặp trong ảnh overlay"""
    
    print(f"\n🔍 PHÂN TÍCH PATTERN TRÙNG LẶP")
    print("-" * 40)
    
    overlay_files = glob.glob(os.path.join(overlay_folder, "*_overlay_70opacity.png"))
    
    if not overlay_files:
        print("❌ Không tìm thấy file overlay nào!")
        return
    
    print(f"📊 Phân tích {len(overlay_files)} file overlay...")
    
    # Tạo folder để lưu ảnh phân tích
    analysis_folder = os.path.join(overlay_folder, "analysis")
    os.makedirs(analysis_folder, exist_ok=True)
    
    for overlay_file in overlay_files:
        try:
            # Mở ảnh overlay
            img = Image.open(overlay_file)
            
            # Chuyển sang grayscale để phân tích
            gray = img.convert('L')
            
            # Tính toán histogram
            histogram = gray.histogram()
            
            # Tìm các vùng có độ sáng cao (có thể là vùng trùng lặp)
            bright_pixels = sum(histogram[200:])  # Pixel có độ sáng > 200
            total_pixels = img.size[0] * img.size[1]
            bright_ratio = bright_pixels / total_pixels
            
            filename = os.path.basename(overlay_file)
            print(f"  📄 {filename}: {bright_ratio:.2%} vùng sáng (có thể trùng lặp)")
            
            # Tạo ảnh highlight vùng sáng
            highlight = img.copy()
            highlight_draw = ImageDraw.Draw(highlight)
            
            # Vẽ border đỏ quanh vùng sáng
            for y in range(0, img.height, 50):
                for x in range(0, img.width, 50):
                    pixel = gray.getpixel((x, y))
                    if pixel > 200:
                        highlight_draw.rectangle([x-5, y-5, x+5, y+5], outline='red', width=2)
            
            # Lưu ảnh highlight
            highlight_filename = filename.replace('_overlay_70opacity.png', '_highlight.png')
            highlight_path = os.path.join(analysis_folder, highlight_filename)
            highlight.save(highlight_path)
            
        except Exception as e:
            print(f"  ❌ Lỗi phân tích {overlay_file}: {str(e)}")
    
    print(f"📁 Ảnh phân tích được lưu tại: {analysis_folder}")

def main():
    print("🚀 TẠO OVERLAY KIỂM TRA FILE IN VÀ FILE CẮT")
    print("="*70)
    
    # Tạo overlay
    create_overlay_check()
    
    # Phân tích pattern trùng lặp
    overlay_folder = "/Users/troyenguyen/121x79/overlay_check"
    analyze_overlap_patterns(overlay_folder)
    
    print(f"\n🎉 HOÀN THÀNH!")
    print("="*70)
    print("📁 Kết quả được lưu trong:")
    print("   - /Users/troyenguyen/121x79/overlay_check/ (Ảnh overlay)")
    print("   - /Users/troyenguyen/121x79/overlay_check/analysis/ (Ảnh phân tích)")
    print("   - /Users/troyenguyen/121x79/overlay_check/overlay_check_report.txt (Báo cáo)")
    print("\n💡 Hướng dẫn xem kết quả:")
    print("   - Ảnh overlay: File in (nền) + File cắt (70% opacity)")
    print("   - Vùng sáng: Có thể là vùng trùng lặp giữa in và cắt")
    print("   - Ảnh highlight: Vùng sáng được đánh dấu bằng viền đỏ")

if __name__ == "__main__":
    main()

