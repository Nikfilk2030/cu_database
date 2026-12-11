from io import BytesIO
from pathlib import Path

from boto3.s3.transfer import TransferConfig
from check import BUCKET, s3c

s3 = s3c()
folder = Path(__file__).parent / "fixtures"
originals = "docs/user-12345/originals/"
contract = originals + "contract.pdf"

history = s3.list_object_versions(Bucket=BUCKET, Prefix=contract)
if history.get("Versions") or history.get("DeleteMarkers"):
    raise SystemExit("У contract.pdf уже есть история. Подготовку второй раз не запускаем")

s3.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={"Status": "Enabled"})
for revision in (1, 2, 3):
    pdf = (folder / f"contract-v{revision}.pdf").read_bytes()
    result = s3.put_object(
        Bucket=BUCKET, Key=contract, Body=pdf, ContentType="application/pdf",
        Metadata={"owner": "user-12345", "filename": "contract.pdf"},
        Tagging="type=original&visibility=private",
    )
    print(f"Редакция {revision}: {result['VersionId']}")
s3.put_object(Bucket=BUCKET, Key="public/example.txt", Body=b"DocVault example\n")

mib = 1024 ** 2
pdf = (folder / "contract-v3.pdf").read_bytes()
# Пробелы перед startxref не меняют текст договора
big_pdf = pdf.replace(b"startxref", b" " * (50 * mib - len(pdf)) + b"startxref")
s3.upload_fileobj(
    BytesIO(big_pdf), BUCKET, originals + "big.pdf",
    ExtraArgs={"ContentType": "application/pdf"},
    Config=TransferConfig(multipart_threshold=5 * mib, multipart_chunksize=5 * mib),
)
print(f"big.pdf: {len(big_pdf)} байт")

marker = s3.delete_object(Bucket=BUCKET, Key=contract)
print(f"Маркер удаления contract.pdf: {marker['VersionId']}")
