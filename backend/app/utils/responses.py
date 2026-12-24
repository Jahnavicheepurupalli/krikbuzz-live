from flask import jsonify


def error_response(message, status_code=400, extra=None):
    payload = {"error": message}
    if extra:
        payload.update(extra)
    return jsonify(payload), status_code


def success_response(data, status_code=200):
    return jsonify(data), status_code
