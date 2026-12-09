import pytest

from shop import db


@pytest.fixture
def conn():
    connection = db.connect()
    yield connection
    connection.close()
