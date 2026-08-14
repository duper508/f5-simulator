import os
from pydantic_settings import BaseSettings

class SimulatorSettings(BaseSettings):
    APP_NAME: str = "F5 BIG-IP iControl REST Simulator"
    VERSION: str = "17.1.1.1-sim"
    HOST: str = "0.0.0.0"
    PORT: int = int(os.getenv("PORT", "8443"))
    SSL_ENABLED: bool = os.getenv("SSL_ENABLED", "false").lower() in ("true", "1", "yes")
    SSL_CERT_PATH: str = os.getenv("SSL_CERT_PATH", "/app/certs/server.crt")
    SSL_KEY_PATH: str = os.getenv("SSL_KEY_PATH", "/app/certs/server.key")
    AUTH_REQUIRED: bool = os.getenv("AUTH_REQUIRED", "true").lower() in ("true", "1", "yes")
    DEFAULT_USERNAME: str = os.getenv("SIM_USERNAME", "admin")
    DEFAULT_PASSWORD: str = os.getenv("SIM_PASSWORD", "admin")
    LATENCY_MS: int = int(os.getenv("SIM_LATENCY_MS", "0"))
    FAULT_RATE_PCT: int = int(os.getenv("SIM_FAULT_RATE_PCT", "0")) # Percentage of requests to intentionally fail for resilience testing

settings = SimulatorSettings()
