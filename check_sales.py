import pandas as pd
import os

# โหลดไฟล์ยอดขาย (ที่รวมทุกอย่างไว้แล้ว)
df = pd.read_csv('cleaned_data/clean_sale_cash.csv')

print("--- 📊 รายงานยอดขายแยกประเภท ---")

# 1. กรองเอาเฉพาะ "พริก" (รหัสขึ้นต้นด้วย CH)
# ใช้ .str.startswith('CH') คือคำสั่งเดียวกับ SQL WHERE LIKE 'CH%'
chili_sales = df[df['product_id'].str.startswith('CH', na=False)]
total_chili = chili_sales['amount'].sum()

print(f"🌶️ ยอดขายพริก (CH): {total_chili:,.2f} บาท")

# 2. กรองเอาเฉพาะ "อะโวคาโด" (รหัสขึ้นต้นด้วย AV)
avo_sales = df[df['product_id'].str.startswith('AV', na=False)]
total_avo = avo_sales['amount'].sum()

print(f"🥑 ยอดขายอะโวคาโด (AV): {total_avo:,.2f} บาท")