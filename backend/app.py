from flask import Flask, jsonify, request, send_from_directory
import os

from fact_checker import extract_article
from verification_engine import verify_news


# ---------------------------------------
# PROJECT PATHS
# ---------------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


# ---------------------------------------
# CREATE FLASK APPLICATION
# ---------------------------------------

app = Flask(__name__)


# ---------------------------------------
# FRONTEND ROUTES
# ---------------------------------------

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def frontend_files(filename):
    return send_from_directory(FRONTEND_DIR, filename)


# ---------------------------------------
# HOME API
# ---------------------------------------

@app.route("/api")
def home():
    return jsonify({
        "project": "AI Fake News & Video Verification System",
        "status": "Backend Running Successfully"
    })


# ---------------------------------------
# HEALTH CHECK
# ---------------------------------------

@app.route("/health")
def health():
    return jsonify({
        "status": "OK",
        "message": "Fake News Detection API is working"
    })


# ---------------------------------------
# NEWS AND VIDEO URL SUBMISSION
# ---------------------------------------

@app.route("/api/verify", methods=["POST"])
def verify_content():

    data = request.get_json(silent=True) or {}

    content_type = data.get("type")
    platform = data.get("platform")
    url = data.get("url", "")

    if content_type not in ["news", "video"]:
        return jsonify({
            "error": "Invalid content type"
        }), 400

    if not isinstance(url, str) or not url.strip():
        return jsonify({
            "error": "A valid URL is required"
        }), 400

    url = url.strip()

    try:

        if content_type == "video":
            return jsonify({
                "status": "pending",
                "message": "Video verification will be implemented next.",
                "platform": platform,
                "submitted_url": url
            })

        article = extract_article(url)

        title = article["title"]
        article_text = article["article_text"]

        verification_result = verify_news(title, article_text)

        if verification_result["status"] != "success":
            return jsonify({
                "error": verification_result.get(
                    "message",
                    "News verification failed."
                )
            }), 500

        prediction = verification_result["ml_prediction"]

        return jsonify({
            "status": "success",
            "content_type": "news",
            "platform": platform,
            "submitted_url": url,
            "title": title,
            "word_count": article["word_count"],
            "result": verification_result["final_prediction"],
            "decision_basis": verification_result["decision_basis"],
            "confidence_note": verification_result["confidence_note"],
            "ml_raw_result": prediction["prediction"],
            "model_used": prediction["model_used"],
            "probabilities": prediction["probabilities"],
            "realtime_search": verification_result["realtime_search"],
            "evidence_comparison": verification_result["evidence_comparison"],
            "verification_note": verification_result["verification_note"]
        })

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception as error:
        print("URL Verification Error:", error)
        return jsonify({
            "error": "Could not verify this news URL. Please try another article."
        }), 500


# ---------------------------------------
# HYBRID NEWS TEXT / HEADLINE PREDICTION
# ---------------------------------------

@app.route("/api/predict-text", methods=["POST"])
def predict_text():

    data = request.get_json(silent=True) or {}
    news_text = data.get("text", "")

    if not isinstance(news_text, str) or not news_text.strip():
        return jsonify({
            "error": "Please provide valid news text"
        }), 400

    cleaned_text = news_text.strip()
    lines = [line.strip() for line in cleaned_text.splitlines() if line.strip()]

    title = lines[0]
    article_body = "\n".join(lines[1:]) if len(lines) > 1 else ""

    try:
        verification_result = verify_news(title, article_body)

        if verification_result["status"] != "success":
            return jsonify({
                "error": verification_result.get(
                    "message",
                    "News verification failed."
                )
            }), 500

        ml_pred = verification_result["ml_prediction"]

        return jsonify({
            "status": "success",
            "result": verification_result["final_prediction"],
            "decision_basis": verification_result["decision_basis"],
            "confidence_note": verification_result["confidence_note"],
            "model_label": ml_pred["model_label"],
            "model_used": ml_pred["model_used"],
            "word_count": ml_pred["word_count"],
            "probabilities": ml_pred["probabilities"],
            "realtime_search": verification_result["realtime_search"],
            "evidence_comparison": verification_result["evidence_comparison"]
        })

    except Exception as error:
        print("Prediction Error:", error)
        return jsonify({
            "error": str(error)
        }), 500


# ---------------------------------------
# START FLASK SERVER
# ---------------------------------------

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )