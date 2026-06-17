"""Genera clave privada y CSR para solicitar certificado en ARCA.

Uso:
    pip install cryptography
    python scripts/generate_csr.py --cuit 20123456789 --alias padron-ms

Genera en ./certs/:
    key.key   (guardar en lugar seguro, no compartir)
    pedido.csr (subir a ARCA)
"""

from __future__ import annotations

import argparse
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID


def generate_csr(cuit: str, alias: str, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    key_path = output_dir / "key.key"
    csr_path = output_dir / "pedido.csr"

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )

    subject = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "AR"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, f"CUIT {cuit}"),
            x509.NameAttribute(NameOID.COMMON_NAME, alias),
            x509.NameAttribute(NameOID.SERIAL_NUMBER, f"CUIT {cuit}"),
        ]
    )

    csr = (
        x509.CertificateSigningRequestBuilder()
        .subject_name(subject)
        .sign(private_key, hashes.SHA256())
    )

    csr_path.write_bytes(csr.public_bytes(serialization.Encoding.PEM))

    return key_path, csr_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generar clave privada y CSR para ARCA")
    parser.add_argument("--cuit", required=True, help="CUIT de 11 digitos, sin guiones")
    parser.add_argument("--alias", default="padron-ms", help="Nombre del certificado en ARCA")
    parser.add_argument("--output", default="certs", help="Carpeta de salida")
    args = parser.parse_args()

    cuit = "".join(ch for ch in args.cuit if ch.isdigit())
    if len(cuit) != 11:
        raise SystemExit("El CUIT debe tener 11 digitos numericos")

    key_path, csr_path = generate_csr(cuit, args.alias, Path(args.output))

    print("Archivos generados:")
    print(f"  Clave privada: {key_path.resolve()}")
    print(f"  CSR (pedido):  {csr_path.resolve()}")
    print()
    print("Siguiente paso: subi pedido.csr en ARCA -> Administracion de Certificados Digitales")


if __name__ == "__main__":
    main()
