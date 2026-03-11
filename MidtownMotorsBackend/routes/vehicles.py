from flask import Blueprint, request, jsonify
import psycopg2.extras
from db import get_db_connection

vehicles_bp = Blueprint('vehicles', __name__)

@vehicles_bp.route('/search', methods=['GET'])
def search_vehicles():
    role = request.args.get('role', 'Public') 
    keyword = request.args.get('keyword', '')
    vin_search = request.args.get('vin', '')
    
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    query = """
        SELECT v.VIN, v.Vehicle_Type, v.Manufacturer_Name, v.Model_Name, v.Model_Year, v.Notes
        FROM Vehicle v
        LEFT JOIN Sales_Transaction st ON v.VIN = st.VIN
        WHERE st.VIN IS NULL 
    """
    params = []

    if keyword:
        query += " AND (v.Manufacturer_Name ILIKE %s OR v.Model_Name ILIKE %s OR CAST(v.Model_Year AS TEXT) ILIKE %s OR v.Notes ILIKE %s)"
        search_term = f"%{keyword}%"
        params.extend([search_term, search_term, search_term, search_term])
        
    if vin_search and role != 'Public':
        query += " AND v.VIN ILIKE %s"
        params.append(f"%{vin_search}%")

    # Business Rule: Public and Sales Agents cannot see vehicles with pending parts
    if role in ['Public', 'Sales Agent']:
        query += """
            AND v.VIN NOT IN (
                SELECT po.VIN 
                FROM Parts_Order po
                JOIN Part p ON po.VIN = p.VIN AND po.Ordinal_Number = p.Ordinal_Number
                WHERE p.Status != 'installed'
            )
        """

    query += " ORDER BY v.VIN ASC"
    
    cursor.execute(query, tuple(params))
    vehicles = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return jsonify(vehicles), 200

@vehicles_bp.route('/<vin>', methods=['GET'])
def get_vehicle_details(vin):
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cursor.execute("SELECT * FROM Vehicle WHERE VIN = %s", (vin,))
    vehicle = cursor.fetchone()

    cursor.close()
    conn.close()

    if vehicle:
        return jsonify(vehicle), 200
    return jsonify({"error": "Vehicle not found"}), 404