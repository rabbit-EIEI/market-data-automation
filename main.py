import pandas as pd
import os
import glob

# ตั้งค่าโฟลเดอร์
RAW_DIR = 'raw_data'
CLEAN_DIR = 'cleaned_data'

print("🚀 เริ่มต้นระบบจัดการข้อมูล Market Project (Version: Full Data)...")

# สร้างโฟลเดอร์ปลายทาง
os.makedirs(CLEAN_DIR, exist_ok=True)

# ฟังก์ชันอ่านไฟล์พร้อมแก้ชื่อ Column ที่มักจะผิด
def read_and_normalize(filepath):
    try:
        df = pd.read_csv(filepath)
        # Dictionary แก้คำผิด (Typos Fixing)
        corrections = {
            'unti': 'unit', 'pricr': 'unit_price', 'price': 'unit_price',
            'amnount': 'amount', 'buil_id': 'bill_id', 'buil_sale_number': 'bill_id',
            'vender': 'vendor_name', 'product': 'product_name', 
            'cus_id': 'customer_id', 'buyer_id': 'vendor_id', 'vender_id': 'vendor_id'
        }
        df.rename(columns=corrections, inplace=True)
        return df
    except Exception as e:
        print(f"❌ อ่านไฟล์ {os.path.basename(filepath)} ไม่ได้: {e}")
        return pd.DataFrame()

# 1. โหลดข้อมูลทั้งหมด
print("\n📦 1. กำลังโหลดและตรวจสอบข้อมูล...")
all_files = glob.glob(os.path.join(RAW_DIR, '*.csv'))
data_store = {} # เก็บ DataFrame แยกตามชื่อไฟล์

for f in all_files:
    fname = os.path.basename(f)
    data_store[fname] = read_and_normalize(f)

# ==========================================
# 2. สร้าง Master Data (สินค้า, ลูกค้า, ผู้ขาย)
# ==========================================
print("\n📦 2. กำลังสร้าง Master Data จากข้อมูลที่มี...")

# --- 2.1 Master Products (ฉลาดขึ้น: หาชื่อสินค้าจริง) ---
product_map = {} # เก็บ id -> name
all_pids = set()

for fname, df in data_store.items():
    if 'product_id' in df.columns:
        # เก็บ ID ทั้งหมดก่อน
        ids = df['product_id'].dropna().unique()
        all_pids.update(ids)
        
        # ถ้าไฟล์นี้มีชื่อสินค้าด้วย ให้จำชื่อไว้!
        if 'product_name' in df.columns:
            temp = df[['product_id', 'product_name']].dropna().drop_duplicates()
            for _, row in temp.iterrows():
                # ถ้ายังไม่มีชื่อ หรือชื่อใหม่ยาวกว่า(น่าจะครบกว่า) ให้เมมทับ
                pid, pname = row['product_id'], row['product_name']
                if pid not in product_map or len(str(pname)) > len(str(product_map[pid])):
                    product_map[pid] = pname

# สร้าง DataFrame สินค้า
master_products = pd.DataFrame({'product_id': list(all_pids)})
master_products['product_name'] = master_products['product_id'].map(product_map)
# ถ้าตัวไหนหาชื่อไม่เจอจริงๆ ให้ใช้ชื่อ "Product รหัส" แก้ขัดไปก่อน
master_products['product_name'].fillna('Product ' + master_products['product_id'], inplace=True)
master_products.to_csv(os.path.join(CLEAN_DIR, 'master_products.csv'), index=False)
print(f"   ✅ สินค้า: พบ {len(master_products)} รายการ (ดึงชื่อจริงเรียบร้อย)")

# --- 2.2 Master Customers ---
cust_list = []
# กวาดลูกค้าที่มีรหัสอยู่แล้ว (จาก Sale Cash)
for fname, df in data_store.items():
    if 'sale_cash' in fname and 'customer_id' in df.columns:
        # สมมติใช้ Customer ID เป็นชื่อไปก่อนถ้าไม่มีชื่อ
        temp = df[['customer_id']].copy()
        temp['customer_name'] = temp['customer_id'] 
        cust_list.append(temp)

# กวาดลูกค้าที่เป็นชื่อไทย (จาก Sale Credit)
cust_map = {}
for fname, df in data_store.items():
    if 'sale_credit' in fname and 'customer' in df.columns:
        names = df['customer'].dropna().unique()
        temp = pd.DataFrame({'customer_name': names})
        # สร้างรหัสใหม่ CUS-XXX
        temp['customer_id'] = [f'CUS-{i+1:03d}' for i in range(len(temp))]
        cust_list.append(temp)
        # จำไว้ว่าชื่อไทยนี้ = รหัสอะไร
        cust_map.update(dict(zip(temp['customer_name'], temp['customer_id'])))

if cust_list:
    master_customers = pd.concat(cust_list).drop_duplicates(subset='customer_id')
    master_customers.to_csv(os.path.join(CLEAN_DIR, 'master_customers.csv'), index=False)
    print(f"   ✅ ลูกค้า: พบ {len(master_customers)} รายการ")

# --- 2.3 Master Vendors ---
vend_list = []
for fname, df in data_store.items():
    if 'buy' in fname and 'vendor_id' in df.columns:
        cols = ['vendor_id']
        if 'vendor_name' in df.columns:
            cols.append('vendor_name')
        
        temp = df[cols].dropna(subset=['vendor_id']).drop_duplicates()
        if 'vendor_name' not in temp.columns:
            temp['vendor_name'] = temp['vendor_id'] # ใช้ ID แทนชื่อถ้าหาไม่เจอ
        vend_list.append(temp)

if vend_list:
    master_vendors = pd.concat(vend_list).drop_duplicates(subset='vendor_id')
    master_vendors.to_csv(os.path.join(CLEAN_DIR, 'master_vendors.csv'), index=False)
    print(f"   ✅ ผู้ขาย: พบ {len(master_vendors)} รายการ")

# ==========================================
# 3. Clean Transaction Data & Save
# ==========================================
print("\n💰 3. กำลังปรับปรุงข้อมูลรายการขาย (Cleaning)...")

# กำหนดคอลัมน์มาตรฐานที่ Database ต้องการ
STD_COLS = {
    'buy': ['date', 'bill_id', 'vendor_id', 'bill_number', 'product_id', 'unit', 'unit_price', 'amount'],
    'sale': ['date', 'bill_id', 'customer_id', 'item', 'product_id', 'unit', 'unit_price', 'amount'],
    'expenses': ['date', 'expense_id', 'branch_code', 'item', 'detail', 'amount']
}

def process_and_save(category_name, pattern):
    # รวมไฟล์ทุกอันที่ตรงกับ pattern (เช่น 'buy_cash') ไม่ว่าจะ chili หรือ avo
    combined_df = pd.DataFrame()
    for fname, df in data_store.items():
        if pattern in fname:
            df_clean = df.copy()
            
            # แปลงชื่อลูกค้าไทย -> รหัส (เฉพาะไฟล์ขาย)
            if 'customer' in df_clean.columns:
                df_clean['customer_id'] = df_clean['customer'].map(cust_map)
            
            # เติมคอลัมน์ที่ขาดให้ครบ
            target_cols = STD_COLS['expenses'] if 'expenses' in pattern else (STD_COLS['buy'] if 'buy' in pattern else STD_COLS['sale'])
            
            for col in target_cols:
                if col not in df_clean.columns:
                    df_clean[col] = 0 # เติม 0 หรือค่าว่าง
            
            # เลือกเฉพาะคอลัมน์ที่ใช้
            df_clean = df_clean[target_cols]
            combined_df = pd.concat([combined_df, df_clean])

if not combined_df.empty:
        # ✅ เพิ่มบรรทัดนี้: สั่งลบข้อมูลที่หน้าตาเหมือนกันเป๊ะๆ ทิ้งให้เหลือบรรทัดเดียว
        before = len(combined_df)
        combined_df.drop_duplicates(inplace=True)
        after = len(combined_df)
        
        if before > after:
            print(f"      (มีการลบข้อมูลซ้ำออก {before - after} รายการ)")

        output_name = f"clean_{pattern}.csv"
        combined_df.to_csv(os.path.join(CLEAN_DIR, output_name), index=False)
        print(f"   ✅ บันทึก {output_name}")

# สั่ง Process ทีละหมวด
process_and_save('Buy Cash', 'buy_cash')
process_and_save('Buy Credit', 'buy_credit')
process_and_save('Sale Cash', 'sale_cash')
process_and_save('Sale Credit', 'sale_credit')
process_and_save('Expenses', 'expenses')

# ==========================================
# 4. สร้าง SQL Setup File
# ==========================================
print("\n📝 4. กำลังสร้างไฟล์ SQL Setup...")

sql_script = """
-- ล้างตารางเก่า
DROP TABLE IF EXISTS sale_credit CASCADE;
DROP TABLE IF EXISTS sale_cash CASCADE;
DROP TABLE IF EXISTS buy_credit CASCADE;
DROP TABLE IF EXISTS buy_cash CASCADE;
DROP TABLE IF EXISTS expenses CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS vendors CASCADE;

-- Master Tables
CREATE TABLE products (product_id VARCHAR(50) PRIMARY KEY, product_name VARCHAR(255));
CREATE TABLE customers (customer_id VARCHAR(50) PRIMARY KEY, customer_name VARCHAR(255));
CREATE TABLE vendors (vendor_id VARCHAR(50) PRIMARY KEY, vendor_name VARCHAR(255));

-- Transaction Tables
CREATE TABLE buy_cash (
    date DATE, bill_id VARCHAR(50), vendor_id VARCHAR(50), 
    bill_number INT, product_id VARCHAR(50), 
    unit NUMERIC, unit_price NUMERIC, amount NUMERIC
);
CREATE TABLE buy_credit (
    date DATE, bill_id VARCHAR(50), vendor_id VARCHAR(50), 
    bill_number INT, product_id VARCHAR(50), -- เพิ่ม bill_number เพื่อความชัวร์ (ถ้าไม่มีจะเป็น 0)
    unit NUMERIC, unit_price NUMERIC, amount NUMERIC
);
CREATE TABLE sale_cash (
    date DATE, bill_id VARCHAR(50), customer_id VARCHAR(50), 
    item INT, product_id VARCHAR(50), 
    unit NUMERIC, unit_price NUMERIC, amount NUMERIC
);
CREATE TABLE sale_credit (
    date DATE, bill_id VARCHAR(50), customer_id VARCHAR(50), 
    item INT, product_id VARCHAR(50), 
    unit NUMERIC, unit_price NUMERIC, amount NUMERIC
);
CREATE TABLE expenses (
    date DATE, expense_id VARCHAR(50), branch_code VARCHAR(50), 
    item INT, detail VARCHAR(255), amount NUMERIC
);

-- Import Data (Path จะต้องแก้ตอนรันจริงใน pgAdmin)
\\copy products FROM 'cleaned_data/master_products.csv' WITH CSV HEADER;
\\copy customers FROM 'cleaned_data/master_customers.csv' WITH CSV HEADER;
\\copy vendors FROM 'cleaned_data/master_vendors.csv' WITH CSV HEADER;
\\copy buy_cash FROM 'cleaned_data/clean_buy_cash.csv' WITH CSV HEADER;
\\copy buy_credit FROM 'cleaned_data/clean_buy_credit.csv' WITH CSV HEADER;
\\copy sale_cash FROM 'cleaned_data/clean_sale_cash.csv' WITH CSV HEADER;
\\copy sale_credit FROM 'cleaned_data/clean_sale_credit.csv' WITH CSV HEADER;
\\copy expenses FROM 'cleaned_data/clean_expenses.csv' WITH CSV HEADER;
"""

with open('setup_db.sql', 'w', encoding='utf-8') as f:
    f.write(sql_script)

print("\n🎉 เสร็จสมบูรณ์ทุกขั้นตอน!")
print("   - ไฟล์ CSV สะอาดอยู่ที่: folder 'cleaned_data'")
print("   - ไฟล์ SQL สำหรับสร้าง Database: 'setup_db.sql'")