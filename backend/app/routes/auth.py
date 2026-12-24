from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.extensions import db
from app.models.user import User
from app.services.auth_service import authenticate_user, create_user_token, register_user
from app.utils.responses import error_response, success_response
from app.utils.validators import validate_email, validate_name, validate_password

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")

    if not validate_name(name):
        return error_response("Name must be between 2 and 100 characters.", 400)
    if not validate_email(email):
        return error_response("Please provide a valid email address.", 400)
    if not validate_password(password):
        return error_response("Password must be at least 6 characters.", 400)

    user, err = register_user(name, email, password, role="fan")
    if err:
        status_code = 503 if "temporarily busy" in err.lower() else 409
        return error_response(err, status_code)

    token = create_user_token(user)
    return success_response({"token": token, "user": user.to_dict()}, 201)


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "")
    password = data.get("password", "")

    if not validate_email(email) or not password:
        return error_response("Email and password are required.", 400)

    user, err = authenticate_user(email, password)
    if err:
        return error_response(err, 401)

    token = create_user_token(user)
    return success_response({"token": token, "user": user.to_dict()}, 200)


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    if not user:
        return error_response("User not found.", 404)
    return success_response({"user": user.to_dict()}, 200)
