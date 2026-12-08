import pytest
from app import create_app
from app.extensions import db

@pytest.fixture
def app(tmp_path):
    u_dir = tmp_path / "uploads"
    u_dir.mkdir()
    app = create_app("testing")
    app.config.update(SQLALCHEMY_DATABASE_URI=f"sqlite:///{tmp_path / 'test.db'}", UPLOAD_FOLDER=str(u_dir), WTF_CSRF_ENABLED=False)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app): return app.test_client()
