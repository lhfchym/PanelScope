#!/usr/bin/python3
"""Start the PanelScope user service."""
from backend.collector import Collector
from backend.service import serve

if __name__ == "__main__":
    serve(Collector())
