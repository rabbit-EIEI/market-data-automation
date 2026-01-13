import pandas as pd
from sqlalchemy import create_engine, text
import os

# ==========================================
# 🔧 ตั้งค่า Database (แก้ไขตรงนี้!)
# ==========================================
DB_USER = 'postgres'        # ชื่อ User (ปกติคือ postgres)
DB_PASS = '123456'        # <--- ใส่รหัสผ่าน PostgreSQL ของคุณตรงนี้
DB_HOST = 'localhost'       # ถ้า Docker ให้ใส่ localhost หรือไอพี Docker
DB_PORT = '5432'
DB_NAME = 'market_db'       # <--- ใส่ชื่อ Database ที่คุณสร้างรอไว้ (ต้องสร้างใน pgAdmin ก่อนนะ)

# สร้างลิ้งค์เชื่อมต่อ
CONN_STR = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

def import_to_database():
    print(f"🚀 กำลังเชื่อมต่อ Database: {DB_NAME}...")
    
    try:
        # 1. เชื่อมต่อ
        engine = create_engine(CONN_STR)
        with engine.connect() as conn:
            print("   ✅ เชื่อมต่อสำเร็จ!")

            # 2. สร้างตาราง (Reset & Create Tables)
            # เราใช้ Python สั่ง SQL สร้างตารางให้เลยครับ ไม่ต้องรันไฟล์แยก
            print("\n📦 1. กำลังสร้างตาราง (Schema)...")
            setup_sql = """
            DROP TABLE IF EXISTS sale_credit CASCADE;
            DROP TABLE IF EXISTS sale_cash CASCADE;
            DROP TABLE IF EXISTS buy_credit CASCADE;
            DROP TABLE IF EXISTS buy_cash CASCADE;
            DROP TABLE IF EXISTS expenses CASCADE;
            DROP TABLE IF EXISTS products CASCADE;
            DROP TABLE IF EXISTS customers CASCADE;
            DROP TABLE IF EXISTS vendors CASCADE;

            CREATE TABLE products (product_id VARCHAR(50) PRIMARY KEY, product_name VARCHAR(255));
            CREATE TABLE customers (customer_id VARCHAR(50) PRIMARY KEY, customer_name VARCHAR(255));
            CREATE TABLE vendors (vendor_id VARCHAR(50) PRIMARY KEY, vendor_name VARCHAR(255));

            CREATE TABLE buy_cash (
                date DATE, bill_id VARCHAR(50), vendor_id VARCHAR(50), 
                bill_number INT, product_id VARCHAR(50), 
                unit NUMERIC, unit_price NUMERIC, amount NUMERIC
            );
            CREATE TABLE buy_credit (
                date DATE, bill_id VARCHAR(50), vendor_id VARCHAR(50), 
                bill_number INT, product_id VARCHAR(50),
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
            """
            conn.execute(text(setup_sql))
            conn.commit()
            print("   ✅ สร้างตารางครบเรียบร้อย")

        # 3. อัปโหลดข้อมูล (Upload Data)
        print("\n💰 2. กำลังอัปโหลดข้อมูลจาก CSV...")
        
        def upload_csv(filename, table_name):
            file_path = os.path.join('cleaned_data', filename)
            if os.path.exists(file_path):
                print(f"   ⏳ กำลังอัปโหลด: {filename} -> {table_name}")
                df = pd.read_csv(file_path)
                # ใช้คำสั่งวิเศษ to_sql ของ Pandas (เร็วและง่าย)
                df.to_sql(table_name, engine, if_exists='append', index=False)
                print(f"      OK! เข้าไปแล้ว {len(df)} รายการ")
            else:
                print(f"   ⚠️ ไม่พบไฟล์ {filename} (ข้าม)")

        # สั่งอัปโหลดทีละไฟล์ (Master ต้องมาก่อน Transaction)
        upload_csv('master_products.csv', 'products')
        upload_csv('master_customers.csv', 'customers')
        upload_csv('master_vendors.csv', 'vendors')
        
        upload_csv('clean_buy_cash.csv', 'buy_cash')
        upload_csv('clean_buy_credit.csv', 'buy_credit')
        upload_csv('clean_sale_cash.csv', 'sale_cash')
        upload_csv('clean_sale_credit.csv', 'sale_credit')
        upload_csv('clean_expenses.csv', 'expenses')

        print("\n🎉 เสร็จสมบูรณ์! ข้อมูลทั้งหมดอยู่ใน PostgreSQL แล้วครับ")
        print("   👉 ลองเปิด pgAdmin แล้วคลิกขวาตาราง -> View Data ดูได้เลย")

    except Exception as e:
        print(f"\n❌ เกิดข้อผิดพลาด: {e}")
        print("คำแนะนำ: เช็คว่าใส่รหัสผ่านถูกไหม? หรือสร้าง Database ชื่อที่ระบุไว้หรือยัง?")

if __name__ == "__main__":
    import_to_database()