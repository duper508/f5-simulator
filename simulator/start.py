import os
import sys
import uvicorn
from simulator.config import settings
from simulator.generate_cert import ensure_ssl_certificates

def main():
    ssl_key = None
    ssl_cert = None

    if settings.SSL_ENABLED:
        ensure_ssl_certificates(settings.SSL_CERT_PATH, settings.SSL_KEY_PATH)
        ssl_key = settings.SSL_KEY_PATH
        ssl_cert = settings.SSL_CERT_PATH
        print(f"[*] F5 Simulator running in HTTPS mode on port {settings.PORT}")
    else:
        print(f"[*] F5 Simulator running in HTTP mode on port {settings.PORT}")

    uvicorn.run(
        "simulator.main:app",
        host=settings.HOST,
        port=settings.PORT,
        ssl_keyfile=ssl_key,
        ssl_certfile=ssl_cert,
        log_level="info"
    )

if __name__ == "__main__":
    main()
