"""LocSim: a free, local GPS location simulator for iPhone and Android.

The package is organised in small layers, each with one job:

    cli.py        command-line entry point (`locsim`): parses options and starts the server
    server.py     HTTP layer: a small JSON API plus the built web UI (locsim/web)
    service.py    platform-independent core: devices, selection and the active simulation
    models.py     plain data types shared by every layer
    platforms/    one module per device family (ios, android, demo)
"""

__version__ = "0.1.0"
APP_NAME = "LocSim"
