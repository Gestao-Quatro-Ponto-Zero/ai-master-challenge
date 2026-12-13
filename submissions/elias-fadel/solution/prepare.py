"""Opcional. Execute python prepare.py para baixar as bases públicas e treinar localmente."""
import hashlib
from io import BytesIO
import subprocess
import sys
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

import study

FOLDER = study.LOCAL / "datasets"
SOURCES = {
    "d1": "suraj520/customer-support-ticket-dataset",
    "d2": "adisongoh/it-service-ticket-classification-dataset",
}


def prepare(source, slug):
    name, expected = study.FILES[source]
    path = FOLDER / name
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"{path} tem conteúdo diferente. Arquivo preservado.")
        print(f"{name} já verificado.")
        return

    print(f"Baixando {slug} do Kaggle...", flush=True)
    try:
        with urlopen(f"https://www.kaggle.com/api/v1/datasets/download/{slug}", timeout=60) as response:
            archive = BytesIO(response.read(16 * 1024 * 1024))
        # Somente a entrada esperada. Nenhum caminho do ZIP é usado no disco.
        with ZipFile(archive) as z, z.open(name) as csv:
            data = csv.read(32 * 1024 * 1024)
    except (OSError, BadZipFile, KeyError) as exc:
        raise SystemExit(f"Falha ao obter {name}. Tente novamente ou use python study.py PASTA_CSV. {exc}") from exc
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit(f"SHA-256 inesperado para {name}. Download descartado.")
    with path.open("xb") as out:
        out.write(data)
    print(f"{name} verificado e salvo.")


def main():
    FOLDER.mkdir(exist_ok=True, parents=True)
    for source, slug in SOURCES.items():
        prepare(source, slug)
    return subprocess.call([sys.executable, str(study.ROOT / "study.py"), str(FOLDER)])


if __name__ == "__main__":
    sys.exit(main())
