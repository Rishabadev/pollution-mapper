from flask import Flask, request, jsonify, render_template, Response
import sqlite3
import csv
import io
from datetime import datetime

app = Flask(__name__)
import os
DATABASE = os.path.join("/tmp", "pollution.db")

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

    # ── DEMO SEED ──────────────────────────────────────────────────
    # Insert synthetic readings that span all 5 colour bands so you
    # can verify the map colours immediately. These are spread around
    # the same base location at slightly different lat/lon offsets.
    # Remove this block once real high-PM data starts flowing in.
    cursor.execute("SELECT COUNT(*) FROM readings")
    if cursor.fetchone()[0] == 0:
        demo = [
            # lat,         lon,          pm25,  temp,  hum,   pres,  label
            (10.044497,   76.326988,    0.5,   30.1,  60.8,  1006.8, "clean"),
            (10.044600,   76.327100,    1.5,   30.2,  61.0,  1006.7, "low"),
            (10.044700,   76.327200,    3.0,   30.3,  61.5,  1006.6, "moderate"),
            (10.044800,   76.327300,    5.5,   30.4,  62.0,  1006.5, "high"),
            (10.044900,   76.327400,    9.5,   30.5,  62.5,  1006.4, "hazardous"),
            # A second ring so the map looks populated
            (10.044300,   76.326700,    0.8,   30.1,  60.7,  1006.8, "clean-2"),
            (10.044200,   76.326600,    1.8,   30.2,  60.9,  1006.7, "low-2"),
            (10.044100,   76.326500,    2.8,   30.3,  61.2,  1006.6, "moderate-2"),
            (10.044000,   76.326400,    6.0,   30.4,  61.8,  1006.5, "high-2"),
            (10.043900,   76.326300,   11.0,   30.5,  62.2,  1006.4, "hazardous-2"),
        ]
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for row in demo:
            cursor.execute("""
                INSERT INTO readings
                (latitude, longitude, pm25, temperature, humidity, pressure, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (row[0], row[1], row[2], row[3], row[4], row[5], ts))
        print("[DB] Demo seed data inserted (all 5 colour bands)")

    conn.commit()
    conn.close()
    print("[DB] Ready")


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
    ts   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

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
            "lat":         r[0],
            "lon":         r[1],
            "pm25":        r[2],
            "temperature": r[3],
            "humidity":    r[4],
            "pressure":    r[5],
            "timestamp":   r[6]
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
    writer.writerow(["latitude","longitude","pm25","temperature","humidity","pressure","timestamp"])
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
# RUN
# =========================
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)