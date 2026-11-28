import os
import time
import csv
import io
from datetime import datetime
from pathlib import Path

import cv2
from flask import (
    Flask, render_template, request, redirect, url_for, flash, send_from_directory, jsonify, Response
)
from werkzeug.utils import secure_filename

from config import Config
from database.db import init_db
from database.vehicle_repository import (
    list_vehicles, create_vehicle, get_vehicle_by_id, update_vehicle, delete_vehicle,
    get_vehicle_by_registration, count_vehicles, normalize_registration
)
from database.parking_repository import (
    dashboard_stats, add_recognition_history, list_history, create_entry, complete_exit,
    list_sessions, list_parking_settings, upsert_parking_rate, get_active_session
)
from preprocessing.image_validation import validate_image_file, get_image_info
from preprocessing.image_enhancement import enhance_plate
from preprocessing.perspective_correction import correct_rotation
from detection.vehicle_detector import VehicleDetector, draw_detections
from detection.plate_detector import PlateDetector, draw_plate_detections
from detection.plate_cropper import crop_plate, save_crop
from ocr.text_recognition import OCRRecognizer
from ocr.number_plate_validation import validate_indian_plate


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    init_db(app)

    # Lazy detector instances
    app.extensions["vehicle_detector"] = None
    app.extensions["plate_detector"] = None
    app.extensions["ocr"] = None

    def get_vehicle_detector():
        if app.extensions["vehicle_detector"] is None:
            app.extensions["vehicle_detector"] = VehicleDetector(app.config["VEHICLE_MODEL_PATH"])
        return app.extensions["vehicle_detector"]

    def get_plate_detector():
        if app.extensions["plate_detector"] is None:
            app.extensions["plate_detector"] = PlateDetector(app.config["PLATE_MODEL_PATH"])
        return app.extensions["plate_detector"]

    def get_ocr():
        if app.extensions["ocr"] is None:
            app.extensions["ocr"] = OCRRecognizer(app.config.get("OCR_ENGINE", "easyocr"), app.config.get("OCR_LANGS", ["en"]))
        return app.extensions["ocr"]

    def allowed_image(filename):
        return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_IMAGE_EXTENSIONS"]

    def save_upload(file_storage):
        filename = secure_filename(file_storage.filename or "upload")
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        name = f"{ts}_{filename}"
        path = os.path.join(app.config["UPLOAD_FOLDER"], name)
        file_storage.save(path)
        return name, path

    def rel_output(path):
        if not path:
            return None
        try:
            p = Path(path).resolve()
            out = Path(app.config["OUTPUT_FOLDER"]).resolve()
            if out in p.parents or p == out:
                return p.relative_to(out).as_posix()
        except Exception:
            pass
        # if in uploads, expose via uploads route
        try:
            p = Path(path).resolve()
            up = Path(app.config["UPLOAD_FOLDER"]).resolve()
            if up in p.parents or p == up:
                return "uploads/" + p.relative_to(up).as_posix()
        except Exception:
            pass
        return None

    def process_image(path, source_type="image"):
        start = time.time()
        img = cv2.imread(path)
        if img is None:
            return {"error": "Could not read image.", "processing_time": 0}

        vehicle_detector = get_vehicle_detector()
        plate_detector = get_plate_detector()
        ocr = get_ocr()

        vehicles = vehicle_detector.detect(img)
        vehicle_vis = draw_detections(img, vehicles)
        plates = plate_detector.detect(img)
        plate_vis = draw_plate_detections(img, plates)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        base = Path(path).stem
        out_dir = Path(app.config["OUTPUT_FOLDER"])
        vehicle_vis_path = out_dir / f"{base}_{ts}_vehicles.jpg"
        plate_vis_path = out_dir / f"{base}_{ts}_plates.jpg"
        cv2.imwrite(str(vehicle_vis_path), vehicle_vis)
        cv2.imwrite(str(plate_vis_path), plate_vis)

        plate_results = []
        for idx, det in enumerate(plates, start=1):
            crop, bbox = crop_plate(img, det)
            crop = correct_rotation(crop)
            crop_path = save_crop(crop, app.config["OUTPUT_FOLDER"], f"{base}_{ts}", idx)
            stages = enhance_plate(crop)
            enhanced_path = out_dir / f"{base}_{ts}_plate_{idx}_enhanced.jpg"
            cv2.imwrite(str(enhanced_path), stages["ocr_ready"])

            ocr_result = ocr.recognize(stages["ocr_ready"])
            if (not ocr_result.get("text")) and stages.get("threshold") is not None:
                # fallback attempt on thresholded image
                ocr_result = ocr.recognize(cv2.cvtColor(stages["threshold"], cv2.COLOR_GRAY2BGR))
            validation = validate_indian_plate(ocr_result.get("text", ""))
            plate_text = validation["plate"]
            conf = ocr_result.get("confidence", 0.0) or 0.0
            vehicle_record = get_vehicle_by_registration(plate_text) if plate_text else None

            if not plate_text:
                status = "PLATE NOT DETECTED"
            elif ocr_result.get("error"):
                status = "LOW OCR CONFIDENCE"
            elif not validation["valid"]:
                status = "INVALID NUMBER FORMAT"
            elif conf < 0.45:
                status = "LOW OCR CONFIDENCE"
            elif vehicle_record:
                status = "REGISTERED VEHICLE"
            else:
                status = "UNREGISTERED VEHICLE"

            plate_results.append({
                "index": idx,
                "bbox": bbox,
                "detection_confidence": det.confidence,
                "detection_label": det.label,
                "crop_path": crop_path,
                "enhanced_path": str(enhanced_path),
                "ocr_text": ocr_result.get("text", ""),
                "ocr_confidence": conf,
                "ocr_error": ocr_result.get("error"),
                "validation": validation,
                "plate_text": plate_text,
                "status": status,
                "vehicle": vehicle_record,
            })

            add_recognition_history(
                registration_number=plate_text,
                confidence=conf,
                plate_image_path=crop_path,
                vehicle_status=status,
                processing_time=None,
                source_type=source_type,
                notes=f"det_conf={det.confidence:.2f}; label={det.label}",
            )

        processing_time = time.time() - start
        # Update processing_time for last inserted records? simple: ignore; MVP.
        return {
            "error": None,
            "processing_time": processing_time,
            "image_path": path,
            "vehicle_count": len(vehicles),
            "vehicles": [d.__dict__ for d in vehicles],
            "vehicle_vis_path": str(vehicle_vis_path),
            "plate_vis_path": str(plate_vis_path),
            "plates": plate_results,
            "detector_info": {
                "vehicle_model_available": vehicle_detector.available,
                "vehicle_model_error": vehicle_detector.error,
                "plate_model_available": plate_detector.available,
                "plate_model_error": plate_detector.error,
            },
        }

    def file_url(path):
        if not path:
            return None
        p = Path(path).resolve()
        out = Path(app.config["OUTPUT_FOLDER"]).resolve()
        up = Path(app.config["UPLOAD_FOLDER"]).resolve()
        try:
            if out in p.parents or p == out:
                return url_for("output_file", filename=p.relative_to(out).as_posix())
        except Exception:
            pass
        try:
            if up in p.parents or p == up:
                return url_for("uploaded_file", filename=p.relative_to(up).as_posix())
        except Exception:
            pass
        return None

    @app.context_processor
    def inject_globals():
        return {"now": datetime.now(), "config": app.config, "file_url": file_url}

    @app.route("/")
    def index():
        stats = dashboard_stats()
        return render_template("dashboard.html", stats=stats)

    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.route("/outputs/<path:filename>")
    def output_file(filename):
        return send_from_directory(app.config["OUTPUT_FOLDER"], filename)

    @app.route("/upload", methods=["GET", "POST"])
    def upload():
        result = None
        info = None
        upload_name = None
        if request.method == "POST":
            file = request.files.get("image")
            if not file or not file.filename:
                flash("Please select an image file.", "danger")
                return redirect(url_for("upload"))
            file_bytes = file.read()
            file.seek(0)
            ok, msg = validate_image_file(file.filename, len(file_bytes), app.config["MAX_CONTENT_LENGTH"])
            if not ok:
                flash(msg, "danger")
                return redirect(url_for("upload"))
            upload_name, path = save_upload(file)
            info = get_image_info(path)
            result = process_image(path, source_type="image")
            if result.get("error"):
                flash(result["error"], "danger")
            else:
                flash("Image processed successfully.", "success")
        return render_template("upload.html", result=result, info=info, upload_name=upload_name, rel_output=rel_output)

    @app.route("/detection", methods=["GET", "POST"])
    def detection_page():
        # Reuse upload pipeline; dedicated view
        result = None
        upload_name = None
        if request.method == "POST":
            file = request.files.get("image")
            if not file or not file.filename:
                flash("Please select an image.", "danger")
                return redirect(url_for("detection_page"))
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(0)
            ok, msg = validate_image_file(file.filename, size, app.config["MAX_CONTENT_LENGTH"])
            if not ok:
                flash(msg, "danger")
                return redirect(url_for("detection_page"))
            upload_name, path = save_upload(file)
            result = process_image(path)
        return render_template("detection.html", result=result, upload_name=upload_name, rel_output=rel_output)

    @app.route("/ocr", methods=["GET", "POST"])
    def ocr_page():
        result = None
        upload_name = None
        if request.method == "POST":
            file = request.files.get("image")
            if not file or not file.filename:
                flash("Please select an image.", "danger")
                return redirect(url_for("ocr_page"))
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(0)
            ok, msg = validate_image_file(file.filename, size, app.config["MAX_CONTENT_LENGTH"])
            if not ok:
                flash(msg, "danger")
                return redirect(url_for("ocr_page"))
            upload_name, path = save_upload(file)
            result = process_image(path)
        return render_template("ocr.html", result=result, upload_name=upload_name, rel_output=rel_output)

    @app.route("/registration", methods=["GET", "POST"])
    def registration():
        edit_id = request.args.get("edit")
        edit_vehicle = get_vehicle_by_id(edit_id) if edit_id else None
        if request.method == "POST":
            action = request.form.get("action", "create")
            data = {
                "registration_number": request.form.get("registration_number", ""),
                "owner_name": request.form.get("owner_name", ""),
                "vehicle_type": request.form.get("vehicle_type", ""),
                "vehicle_model": request.form.get("vehicle_model", ""),
                "vehicle_color": request.form.get("vehicle_color", ""),
                "contact_number": request.form.get("contact_number", ""),
            }
            if not normalize_registration(data["registration_number"]):
                flash("Registration number is required.", "danger")
                return redirect(url_for("registration"))
            try:
                if action == "update" and request.form.get("vehicle_id"):
                    update_vehicle(int(request.form["vehicle_id"]), data)
                    flash("Vehicle updated.", "success")
                else:
                    create_vehicle(data)
                    flash("Vehicle registered.", "success")
            except Exception as e:
                flash(f"Could not save vehicle: {e}", "danger")
            return redirect(url_for("registration"))
        vehicles = list_vehicles(request.args.get("q", ""))
        return render_template("registration.html", vehicles=vehicles, edit_vehicle=edit_vehicle)

    @app.route("/registration/delete/<int:vehicle_id>", methods=["POST"])
    def registration_delete(vehicle_id):
        try:
            delete_vehicle(vehicle_id)
            flash("Vehicle deleted.", "success")
        except Exception as e:
            flash(f"Delete failed: {e}", "danger")
        return redirect(url_for("registration"))

    @app.route("/verification", methods=["GET", "POST"])
    def verification():
        result = None
        upload_name = None
        manual_query = request.args.get("q", "").strip()
        manual_vehicle = get_vehicle_by_registration(manual_query) if manual_query else None
        if request.method == "POST":
            file = request.files.get("image")
            if not file or not file.filename:
                flash("Please select an image.", "danger")
                return redirect(url_for("verification"))
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(0)
            ok, msg = validate_image_file(file.filename, size, app.config["MAX_CONTENT_LENGTH"])
            if not ok:
                flash(msg, "danger")
                return redirect(url_for("verification"))
            upload_name, path = save_upload(file)
            result = process_image(path)
        return render_template("verification.html", result=result, upload_name=upload_name, rel_output=rel_output,
                               manual_query=manual_query, manual_vehicle=manual_vehicle)

    @app.route("/parking", methods=["GET", "POST"])
    def parking():
        if request.method == "POST":
            action = request.form.get("action")
            reg = request.form.get("registration_number", "")
            if not normalize_registration(reg):
                flash("Registration number is required.", "danger")
                return redirect(url_for("parking"))
            if action == "entry":
                session, ok, msg = create_entry(reg)
                flash(msg, "success" if ok else "warning")
            elif action == "exit":
                session, ok, msg = complete_exit(reg)
                if ok and session:
                    msg = f"{msg} Duration: {session.get('parking_duration')} h, Fee: ₹{session.get('parking_fee')}"
                flash(msg, "success" if ok else "warning")
            return redirect(url_for("parking"))
        sessions = list_sessions(search=request.args.get("q", ""))
        active = [s for s in sessions if s["status"] == "ACTIVE"]
        return render_template("parking.html", sessions=sessions, active_sessions=active, rates=list_parking_settings())

    @app.route("/video", methods=["GET", "POST"])
    def video_page():
        # MVP: accept upload and report limitation; full frame processing can be heavy.
        message = None
        if request.method == "POST":
            file = request.files.get("video")
            if not file or not file.filename:
                flash("Please select a video file.", "danger")
                return redirect(url_for("video_page"))
            ext = Path(file.filename).suffix.lower().lstrip(".")
            if ext not in app.config["ALLOWED_VIDEO_EXTENSIONS"]:
                flash("Unsupported video format.", "danger")
                return redirect(url_for("video_page"))
            filename = secure_filename(file.filename)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            name = f"{ts}_{filename}"
            path = os.path.join(app.config["UPLOAD_FOLDER"], name)
            file.save(path)
            # Lightweight sampling for MVP: process every Nth frame, cap frames.
            cap = cv2.VideoCapture(path)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            fps = cap.get(cv2.CAP_PROP_FPS) or 0
            processed = 0
            detections_found = []
            step = max(int(fps) if fps else 30, 15)  # ~1/sec
            max_frames = 12
            idx = 0
            while cap.isOpened() and processed < max_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                if idx % step == 0:
                    tmp_path = os.path.join(app.config["OUTPUT_FOLDER"], f"video_{ts}_{idx}.jpg")
                    cv2.imwrite(tmp_path, frame)
                    res = process_image(tmp_path, source_type="video")
                    processed += 1
                    for p in res.get("plates", []):
                        if p.get("plate_text"):
                            detections_found.append({
                                "frame": idx,
                                "plate": p.get("plate_text"),
                                "confidence": p.get("ocr_confidence"),
                                "status": p.get("status"),
                            })
                idx += 1
            cap.release()
            # Deduplicate by plate text
            seen = set()
            unique = []
            for d in detections_found:
                k = d["plate"]
                if k in seen:
                    continue
                seen.add(k)
                unique.append(d)
            message = {
                "filename": name,
                "frame_count": frame_count,
                "fps": fps,
                "processed_frames": processed,
                "detections": unique,
            }
            flash(f"Video processed (sampled {processed} frames).", "success")
        return render_template("video.html", message=message)

    @app.route("/history")
    def history():
        q = request.args.get("q", "")
        status = request.args.get("status", "")
        rows = list_history(limit=200, search=q, status=status)
        return render_template("history.html", rows=rows, q=q, status=status)

    @app.route("/reports")
    def reports():
        sessions = list_sessions(search=request.args.get("q", ""))
        total_revenue = sum(float(s.get("parking_fee") or 0) for s in sessions if s.get("status") == "COMPLETED")
        return render_template("reports.html", sessions=sessions, total_revenue=total_revenue)

    @app.route("/reports/export.csv")
    def reports_export_csv():
        sessions = list_sessions()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "registration_number", "owner_name", "vehicle_type", "entry_time", "exit_time", "parking_duration", "parking_fee", "status"])
        for s in sessions:
            writer.writerow([s.get("id"), s.get("registration_number"), s.get("owner_name"), s.get("vehicle_type"), s.get("entry_time"), s.get("exit_time"), s.get("parking_duration"), s.get("parking_fee"), s.get("status")])
        return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=parking_report.csv"})

    @app.route("/evaluation")
    def evaluation():
        # No fake metrics. Show placeholders and instructions.
        metrics = {
            "available": False,
            "message": "No evaluation results found. Run dataset preparation, train models, and execute evaluation scripts to generate real metrics.",
            "expected": [
                "YOLO precision/recall/mAP@50/mAP@50-95",
                "OCR character accuracy / exact-match accuracy / CER",
                "Processing time per image / FPS",
            ],
        }
        return render_template("evaluation.html", metrics=metrics)

    @app.route("/settings", methods=["GET", "POST"])
    def settings():
        if request.method == "POST":
            for key, value in request.form.items():
                if key.startswith("rate_"):
                    vehicle_type = key.replace("rate_", "", 1)
                    try:
                        upsert_parking_rate(vehicle_type, float(value))
                    except Exception:
                        pass
            flash("Settings saved.", "success")
            return redirect(url_for("settings"))
        rates = list_parking_settings()
        return render_template("settings.html", rates=rates)

    @app.errorhandler(413)
    def too_large(_e):
        flash("File too large.", "danger")
        return redirect(request.referrer or url_for("upload"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
