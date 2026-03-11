from flask import Blueprint, request, jsonify
import psycopg2.extras
from db import get_db_connection

parts_bp = Blueprint('parts', __name__)

@parts_bp.route('/vendors/search', methods=['GET'])
def search_vendor():
    vendor_name = request.args.get('vendor_name', '')
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    cursor.execute("SELECT * FROM Vendor WHERE Vendor_Name ILIKE %s", (f"%{vendor_name}%",))
    vendors = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return jsonify(vendors), 200

@parts_bp.route('/order', methods=['POST'])
def add_parts_order():
    data = request.get_json()
    vin = data.get('vin')
    vendor_name = data.get('vendor_name')
    parts_list = data.get('parts') 

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT COALESCE(MAX(Ordinal_Number), 0) + 1 FROM Parts_Order WHERE VIN = %s", (vin,))
        new_ordinal = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO Parts_Order (VIN, Ordinal_Number, Vendor_Name) 
            VALUES (%s, %s, %s)
        """, (vin, new_ordinal, vendor_name))

        for part in parts_list:
            cursor.execute("""
                INSERT INTO Part (VIN, Ordinal_Number, Vendor_Part_Number, Description, Unit_Price, Status, Quantity)
                VALUES (%s, %s, %s, %s, %s, 'ordered', %s)
            """, (vin, new_ordinal, part['vendor_part_number'], part['description'], part['unit_price'], part['quantity']))

        conn.commit()
        return jsonify({"message": "Parts Order created!", "ordinal_number": new_ordinal}), 201

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@parts_bp.route('/update_status', methods=['PUT'])
def update_status():
    data = request.get_json()
    vin = data.get('vin')
    ordinal_number = data.get('ordinal_number')
    vendor_part_number = data.get('vendor_part_number')
    new_status = data.get('status') 

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE Part 
            SET Status = %s 
            WHERE VIN = %s AND Ordinal_Number = %s AND Vendor_Part_Number = %s
        """, (new_status, vin, ordinal_number, vendor_part_number))
        
        conn.commit()
        return jsonify({"message": "Part status updated!"}), 200
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()