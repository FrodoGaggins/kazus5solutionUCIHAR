import os
from app import create_app
from app.extensions import db
from app.models import Prediction, Recording, User

app = create_app(os.environ.get("FLASK_ENV"))

def make_shell_context():
    return {"db": db, "User": User, "Recording": Recording, "Prediction": Prediction}

app.shell_context_processor(make_shell_context)

if __name__ == "__main__":
    host = os.environ.get("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_RUN_PORT", "5000"))
    app.run(host=host, port=port, debug=app.config.get("DEBUG", False))
