from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.models.prediction import Prediction
from app.services.prediction_service import submit_prediction
from app.utils.responses import error_response, success_response
from app.utils.validators import validate_match_id

predictions_bp = Blueprint("predictions", __name__, url_prefix="/api/matches")


@predictions_bp.route("/<match_id>/predictions", methods=["POST"])
@jwt_required()
def create_prediction(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)

    data = request.get_json(silent=True) or {}
    innings = data.get("innings")
    over_number = data.get("over", data.get("over_number"))
    bucket = data.get("bucket")

    user_id = int(get_jwt_identity())
    pred, err, status = submit_prediction(user_id, match_id, innings, over_number, bucket)
    if err:
        extra = {"prediction": pred.to_dict()} if pred else None
        return error_response(err, status, extra=extra)

    return success_response({"prediction": pred.to_dict()}, status)


@predictions_bp.route("/<match_id>/predictions/me", methods=["GET"])
@predictions_bp.route("/<match_id>/predictions/history", methods=["GET"])
@jwt_required()
def my_predictions(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)

    user_id = int(get_jwt_identity())
    preds = (
        Prediction.query.filter_by(user_id=user_id, match_id=match_id)
        .order_by(Prediction.innings.desc(), Prediction.over_number.desc())
        .all()
    )
    return success_response({"predictions": [p.to_dict() for p in preds]})
