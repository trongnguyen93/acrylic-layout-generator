# Acrylic Layout Generator

## Mô tả
Tool tự động tạo layout acrylic cho sản xuất với các tính năng:

- Tự động tải và xử lý ảnh design từ Excel
- Cắt ảnh thành phần in và phần cắt
- Tạo layout acrylic chuẩn 121x79cm với dấu tròn 6mm ở 4 góc
- Background trong suốt (RGBA)
- Tự động sắp xếp ảnh theo kích thước sản phẩm
- Tạo báo cáo Excel chi tiết

## Cài đặt
```bash
python3 -m venv venv
source venv/bin/activate
pip install pandas openpyxl Pillow requests
```

## Sử dụng
```bash
python create_correct_acrylic_layout.py
```

## Cấu trúc thư mục
- `excel_files/` - File Excel chứa dữ liệu đơn hàng
- `acrylic_layouts/` - Kết quả layout acrylic
- `*.py` - Các script Python

## Thông số kỹ thuật
- Kích thước acrylic: 121cm x 79cm
- DPI: 300
- Dấu tròn góc: 6mm đường kính
- Khoảng cách từ cạnh: 1cm
- Background: Trong suốt (RGBA)
