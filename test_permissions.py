from app import create_app
from app.models.user import User

app = create_app()
client = app.test_client()

tests = [
    ("sajid Iqbal", "/", 200),
    ("sajid Iqbal", "/sales/", 200),
    ("sajid Iqbal", "/purchases/", 200),
    ("sajid Iqbal", "/users/", 200),

    ("Saim Manager", "/sales/", 200),
    ("Saim Manager", "/purchases/", 200),
    ("Saim Manager", "/users/", 403),

    ("test_sales", "/sales/", 200),
    ("test_sales", "/sales/add", 200),
    ("test_sales", "/purchases/", 403),

    ("test_inventory", "/purchases/", 200),
    ("test_inventory", "/purchases/add", 200),
    ("test_inventory", "/sales/", 403),

    ("Ahmed Raza", "/sales/", 200),
    ("Ahmed Raza", "/purchases/", 200),
    ("Ahmed Raza", "/sales/add", 403),
    ("Ahmed Raza", "/purchases/add", 403),
]

for username, path, expected in tests:
    with app.app_context():
        user = User.query.filter_by(username=username).first()

        if user is None:
            print("USER NOT FOUND:", username)
            continue

        user_id = user.id

    with client.session_transaction() as session:
        session.clear()
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    response = client.get(path)

    result = "PASS" if response.status_code == expected else "FAIL"

    print(
        result, "|", username, "|", path,
        "| Expected:", expected,
        "| Actual:", response.status_code
    )
