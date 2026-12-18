"""Basic project setup test for NutriWise."""

import nutriwise


def test_package_version() -> None:
    """Verify the nutriwise package is importable and exposes a version."""
    assert hasattr(nutriwise, "__version__")
    assert isinstance(nutriwise.__version__, str)
    assert nutriwise.__version__
