#!/usr/bin/env python3
import pandas as pd
import os

def read_excel_files():
    """Đọc và phân tích 2 file Excel"""
    excel_files = [
        "/Users/troyenguyen/121x79/excel_files/Aluffm_WL_01.10.2025_100.xlsx",
        "/Users/troyenguyen/121x79/excel_files/Aluffm_WL_02.10.2025_120.xlsx"
    ]
    
    for i, file_path in enumerate(excel_files, 1):
        print(f"\n{'='*60}")
        print(f"PHÂN TÍCH FILE {i}: {os.path.basename(file_path)}")
        print(f"{'='*60}")
        
        try:
            # Đọc file Excel
            excel_file = pd.ExcelFile(file_path)
            
            print(f"Số sheet trong file: {len(excel_file.sheet_names)}")
            print(f"Tên các sheet: {excel_file.sheet_names}")
            
            # Đọc từng sheet
            for sheet_name in excel_file.sheet_names:
                print(f"\n--- SHEET: {sheet_name} ---")
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                
                print(f"Số dòng: {len(df)}")
                print(f"Số cột: {len(df.columns)}")
                print(f"Tên các cột: {list(df.columns)}")
                
                # Hiển thị 5 dòng đầu
                print("\n5 dòng đầu tiên:")
                print(df.head().to_string())
                
                # Thống kê cơ bản cho các cột số
                numeric_columns = df.select_dtypes(include=['number']).columns
                if len(numeric_columns) > 0:
                    print(f"\nThống kê cho các cột số:")
                    print(df[numeric_columns].describe().to_string())
                
                # Kiểm tra giá trị null
                null_counts = df.isnull().sum()
                if null_counts.sum() > 0:
                    print(f"\nSố giá trị null trong mỗi cột:")
                    print(null_counts[null_counts > 0].to_string())
                else:
                    print("\nKhông có giá trị null trong dữ liệu")
                
        except Exception as e:
            print(f"Lỗi khi đọc file {file_path}: {str(e)}")

if __name__ == "__main__":
    read_excel_files()
