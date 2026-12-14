def pytest_configure(config):
    config.addinivalue_line('markers', 'req(*ids): requirement identifiers covered by the test')
