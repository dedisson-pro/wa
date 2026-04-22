from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os, json, base64

load_dotenv()

from database import init_db, save_scan, get_all_scans, get_scan_by_id, get_dashboard_stats
from plant_service import identify_plant, parse_plantnet_result
from ai_agent import analyze_plant, chat_with_agent

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

init_db()

@app.route("/api/scan", methods=["POST"])
def scan_plant():
    """Reçoit une image, identifie la plante et génère le rapport IA."""
    image_bytes = None
    lat, lon = None, None

    if "image" in request.files:
        image_bytes = request.files["image"].read()
        lat = request.form.get("latitude")
        lon = request.form.get("longitude")
    else:
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("image_b64", "")
        if not image_b64:
            return jsonify({"error": "Image manquante"}), 400
        try:
            image_bytes = base64.b64decode(image_b64.split(",")[-1])
        except Exception as e:
            return jsonify({"error": f"Image invalide : {e}"}), 400
        lat = data.get("latitude")
        lon = data.get("longitude")

    # Sauvegarder l'image
    import time
    img_filename = f"{int(time.time())}.jpg"
    img_path = os.path.join(UPLOAD_DIR, img_filename)
    with open(img_path, "wb") as f:
        f.write(image_bytes)

    # Identification PlantNet
    plantnet_raw = identify_plant(image_bytes)
    plant_info = parse_plantnet_result(plantnet_raw)

    if "error" in plant_info:
        return jsonify({"error": plant_info["error"]}), 422

    # Analyse IA Groq
    ai_result = analyze_plant(plant_info)

    # Fusionner les données
    scan_data = {
        "image_path": img_filename,
        "common_name": plant_info.get("common_name"),
        "scientific_name": plant_info.get("scientific_name"),
        "family": plant_info.get("family"),
        "confidence": plant_info.get("confidence"),
        "is_edible": ai_result.get("is_edible", "Inconnu"),
        "is_medicinal": ai_result.get("is_medicinal", "Inconnu"),
        "is_toxic": ai_result.get("is_toxic", "Inconnu"),
        "is_invasive": ai_result.get("is_invasive", "Inconnu"),
        "health_status": ai_result.get("health_status", ""),
        "ai_report": json.dumps(ai_result, ensure_ascii=False),
        "plantnet_raw": json.dumps(plantnet_raw, ensure_ascii=False),
        "latitude": float(lat) if lat else None,
        "longitude": float(lon) if lon else None,
    }

    scan_id = save_scan(scan_data)

    return jsonify({
        "scan_id": scan_id,
        "plant": plant_info,
        "analysis": ai_result,
        "image_url": f"/api/image/{img_filename}"
    })

@app.route("/api/camera/capture", methods=["POST"])
def camera_capture():
    """Capture une frame directement depuis la webcam sans fenêtre GUI."""
    import cv2

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return jsonify({"error": "Impossible d'ouvrir la caméra. Vérifiez qu'elle est connectée."}), 400

    # Laisser la caméra s'initialiser
    import time
    time.sleep(0.5)

    # Capturer plusieurs frames pour laisser l'auto-exposition s'ajuster
    frame = None
    for _ in range(5):
        ret, frame = cap.read()
        if not ret:
            cap.release()
            return jsonify({"error": "Impossible de lire la caméra"}), 400

    cap.release()

    from plant_service import preprocess_image
    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
    processed = preprocess_image(buf.tobytes())
    image_b64 = "data:image/jpeg;base64," + base64.b64encode(processed).decode()
    print("✅ Photo capturée via webcam")
    return jsonify({"image_b64": image_b64})

@app.route("/api/image/<filename>")
def serve_image(filename):
    from flask import send_from_directory
    return send_from_directory(UPLOAD_DIR, filename)

@app.route("/api/history", methods=["GET"])
def history():
    scans = get_all_scans()
    # Parser ai_report JSON
    for s in scans:
        try:
            s["ai_report"] = json.loads(s["ai_report"]) if s["ai_report"] else {}
        except:
            s["ai_report"] = {}
    return jsonify(scans)

@app.route("/api/scan/<int:scan_id>", methods=["GET"])
def get_scan(scan_id):
    scan = get_scan_by_id(scan_id)
    if not scan:
        return jsonify({"error": "Scan introuvable"}), 404
    try:
        scan["ai_report"] = json.loads(scan["ai_report"]) if scan["ai_report"] else {}
    except:
        scan["ai_report"] = {}
    return jsonify(scan)

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    scan_id = data.get("scan_id")
    message = data.get("message", "")
    history = data.get("history", [])

    if not scan_id or not message:
        return jsonify({"error": "scan_id et message requis"}), 400

    scan = get_scan_by_id(scan_id)
    if not scan:
        return jsonify({"error": "Scan introuvable"}), 404

    try:
        ai_report = json.loads(scan["ai_report"]) if scan["ai_report"] else {}
    except:
        ai_report = {}

    plant_context = {
        "scientific_name": scan["scientific_name"],
        "common_name": scan["common_name"],
        "ai_report": json.dumps(ai_report, ensure_ascii=False)
    }

    reply = chat_with_agent(plant_context, message, history)
    return jsonify({"reply": reply})

@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    return jsonify(get_dashboard_stats())

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
