import importlib


def load(method):
    return importlib.import_module("methods." + method)
