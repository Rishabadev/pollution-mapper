from flask import Flask, request, jsonify, render_template, Response
import sqlite3
import csv
import io
from datetime import datetime
import os
import pytz

app = Flask(__name__)

# Use writable directory on Render
DATABASE = os.path.join("/tmp", "pollution.db")
IST = pytz.timezone("Asia/Kolkata")
# =========================
# DATABASE INIT
# =========================
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            latitude REAL,
            longitude REAL,
            pm25 REAL,
            temperature REAL,
            humidity REAL,
            pressure REAL,
            timestamp TEXT
        )
    """)

    conn.commit()
    conn.close()
    print("[DB] Ready")


init_db()

# =========================
# ESP32 POST ENDPOINT
# =========================
@app.route("/upload", methods=["POST"])
def upload():
    data = request.get_json()

    if not data:
        return jsonify({"status": "error"}), 400

    lat  = data.get("lat")
    lon  = data.get("lon")
    pm25 = data.get("pm25")
    temp = data.get("temperature")
    hum  = data.get("humidity")
    pres = data.get("pressure")
    

    ts = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")

    

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO readings
        (latitude, longitude, pm25, temperature, humidity, pressure, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (lat, lon, pm25, temp, hum, pres, ts))

    conn.commit()
    conn.close()

    print(f"[DATA] PM2.5={pm25} | {lat},{lon}")
    return jsonify({"status": "ok"}), 200


# =========================
# FETCH DATA FOR DASHBOARD
# =========================
@app.route("/readings")
def readings():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT latitude, longitude, pm25,
               temperature, humidity, pressure, timestamp
        FROM readings
        ORDER BY id DESC
        LIMIT 1000
    """)

    rows = cursor.fetchall()
    conn.close()

    data = []
    for r in rows:
        data.append({
            "lat": r[0],
            "lon": r[1],
            "pm25": r[2],
            "temperature": r[3],
            "humidity": r[4],
            "pressure": r[5],
            "timestamp": r[6]
        })

    return jsonify(data)


# =========================
# EXPORT CSV
# =========================
@app.route("/export")
def export():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT latitude, longitude, pm25,
               temperature, humidity, pressure, timestamp
        FROM readings
        ORDER BY id ASC
    """)

    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "latitude","longitude","pm25",
        "temperature","humidity","pressure","timestamp"
    ])
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=pollution_data.csv"}
    )


# =========================
# DASHBOARD
# =========================
@app.route("/")
def index():
    return render_template("index.html")


# =========================
# LOCAL RUN (Only for laptop)
# =========================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)