# Run only unit tests (skip integration)
pytest -m "not agent"
# Run only integration tests (requires Azure credentials)
pytest -m agent -v
# Run all tests
pytest -v


Tests automatically skip if credentials aren't set: