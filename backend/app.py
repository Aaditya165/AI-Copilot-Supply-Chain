from flask import Flask, request, jsonify
from dotenv import load_dotenv
import os
import json
import plotly
import pandas as pd
from backend.data_processing import load_dataset, compute_metrics, generate_summary
from backend.chart_service import (
    delay_per_warehouse_chart,
    delayed_orders_chart,
    shipping_delay_distribution,
)
from backend.ai_service import ask_dataframe

load_dotenv()

app = Flask(__name__)

# 'current_dataset' stores the dataframe in memory
current_dataset = None

@app.route("/upload", methods=["POST"])
def upload():
    global current_dataset
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    f = request.files["file"]
    df = load_dataset(f)
    df = compute_metrics(df)
    current_dataset = df

    return jsonify({"message": "Dataset uploaded successfully"})


@app.route("/dashboard", methods=["GET"])
def dashboard():
    global current_dataset
    if current_dataset is None:
        return jsonify({"error": "No dataset uploaded"}), 400

    full_summary = generate_summary(current_dataset)
    categorical = full_summary.get("categorical_metrics", {})
    
    summary = {
        "total_orders": full_summary["total_orders"],
        "average_delay_days": full_summary["average_delay_days"],
        "delayed_order_percentage": full_summary["delayed_order_percentage"],
        "warehouse_metrics": categorical.get("Warehouse", None),
        "product_metrics": categorical.get("Product", None),
    }
    return jsonify(summary)


@app.route("/charts/<chart_name>", methods=["GET"])
def charts(chart_name):
    global current_dataset
    if current_dataset is None:
        return jsonify({"error": "No dataset uploaded"}), 400

    df = current_dataset
    fig = None
    if chart_name == "delay_per_warehouse":
        fig = delay_per_warehouse_chart(df)
    elif chart_name == "delayed_orders":
        fig = delayed_orders_chart(df)
    elif chart_name == "delay_distribution":
        fig = shipping_delay_distribution(df)
    
    if fig is None:
        return jsonify({"error": "Chart unavailable"}), 400

    return jsonify(json.loads(plotly.io.to_json(fig)))


@app.route("/ask", methods=["POST"])
def ask():
    global current_dataset
    if current_dataset is None:
        return jsonify({"error": "No dataset loaded"}), 400

    payload = request.get_json(force=True)
    question = payload.get("question", "")

    if not question:
        return jsonify({"error": "No question provided"}), 400

    # Here, the langchain agent handles both generating and executing the code
    answer = ask_dataframe(current_dataset, question)

    return jsonify({"answer": answer})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)