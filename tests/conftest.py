import os

import pytest

os.environ["HIC_SAMPLE"] = "1"
os.environ.pop("HIC_GATE_DIR", None)


@pytest.fixture(scope="session")
def entries():
    from hic import pack

    return pack.load(sample=True)
