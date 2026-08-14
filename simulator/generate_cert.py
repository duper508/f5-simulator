import os
import datetime
import ipaddress
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

def ensure_ssl_certificates(cert_path: str, key_path: str):
    """
    Generate self-signed TLS certificates for local F5 HTTPS emulation if not existing.
    """
    if os.path.exists(cert_path) and os.path.exists(key_path):
        return

    os.makedirs(os.path.dirname(cert_path), exist_ok=True)
    os.makedirs(os.path.dirname(key_path), exist_ok=True)

    print(f"[*] Generating self-signed TLS certificate for F5 Simulator ({cert_path})...")

    # Generate Private Key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

    # Write Private Key
    with open(key_path, "wb") as f:
        f.write(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )

    # Generate Self-Signed Cert
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "DC"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "US Government Enterprise"),
        x509.NameAttribute(NameOID.COMMON_NAME, "bigip01.enterprise.mil"),
    ])

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.now(datetime.timezone.utc))
        .not_valid_after(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=3650))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName("localhost"),
                x509.DNSName("bigip01.enterprise.mil"),
                x509.DNSName("f5-simulator"),
                x509.IPAddress(ipaddress.ip_address("127.0.0.1"))
            ]),
            critical=False,
        )
        .sign(private_key, hashes.SHA256())
    )

    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

    print("[*] TLS Certificate generated successfully.")

if __name__ == "__main__":
    import sys
    cert_p = sys.argv[1] if len(sys.argv) > 1 else "/app/certs/server.crt"
    key_p = sys.argv[2] if len(sys.argv) > 2 else "/app/certs/server.key"
    ensure_ssl_certificates(cert_p, key_p)
