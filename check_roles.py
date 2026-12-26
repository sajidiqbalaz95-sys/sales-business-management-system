from app import create_app
from app.models.user import User

app = create_app()

with app.app_context():
    users = User.query.order_by(User.id).all()

    print("\n===== USER ROLE CHECK =====")
    for user in users:
        print(
            "ID:", user.id,
            "| Username:", repr(user.username),
            "| Role:", repr(user.role),
            "| Active:", user.is_active
        )

    print("\n===== REGISTERED BEFORE REQUEST FUNCTIONS =====")
    for func in app.before_request_funcs.get(None, []):
        print(func.__name__)
