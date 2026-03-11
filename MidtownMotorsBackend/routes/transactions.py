from flask import Blueprint, request, jsonify
import psycopg2.extras
from db import get_db_connection
from datetime import date

transactions_bp = Blueprint('transactions', __name__)

@transactions_bp.route('/sell', methods=['POST'])
def sell_vehicle():
    data = request.get_json()
    vin = data.get('vin')
    customer_id = data.get('customer_id')
    username = data.get('username')
    actual_sale_price = float(data.get('sale_price'))
    
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    try:
        cursor.execute("SELECT COUNT(*) as pending_count FROM Part WHERE VIN = %s AND Status != 'installed'", (vin,))
        if cursor.fetchone()['pending_count'] > 0:
            return jsonify({"error": "Cannot sell: Vehicle has pending parts."}), 400

        cursor.execute("SELECT Purchase_Price FROM Purchase_Transaction WHERE VIN = %s", (vin,))
        purchase_data = cursor.fetchone()
        if not purchase_data:
            return jsonify({"error": "Vehicle purchase record not found."}), 404
            
        purchase_price = float(purchase_data['purchase_price'])

        cursor.execute("SELECT COALESCE(SUM(Unit_Price * Quantity), 0) as total_parts FROM Part WHERE VIN = %s", (vin,))
        parts_cost = float(cursor.fetchone()['total_parts'])

        min_sale_price = (purchase_price * 1.25) + (parts_cost * 1.10)

        if actual_sale_price < min_sale_price:
            return jsonify({
                "error": "Sale price is too low.",
                "minimum_required": round(min_sale_price, 2)
            }), 400

        sale_date = date.today().isoformat()
        cursor.execute("""
            INSERT INTO Sales_Transaction (VIN, Customer_ID, Username, Sales_Date, Sales_Price)
            VALUES (%s, %s, %s, %s, %s)
        """, (vin, customer_id, username, sale_date, actual_sale_price))
        
        conn.commit()
        return jsonify({"message": "Vehicle sold successfully!"}), 201

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        conn.close()