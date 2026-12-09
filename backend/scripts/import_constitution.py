"""Importador do dataset constitucional para o PostgreSQL."""

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = BASE_DIR / "data" / "processed" / "articles.json"

REQUIRED_ARTICLE_FIELDS = {
    "article_number",
    "theme",
    "source_anchor",
    "paragraphs",
    "original_text",
}

REQUIRED_DATASET_FIELDS = {
    "source_file",
    "source_sha256",
    "source_url",
    "review_status",
    "articles",
}


def load_dataset(path: Path = DATASET_PATH) -> dict[str, Any]:
    """Carrega e valida a estrutura do dataset constitucional."""

    if not path.is_file():
        raise FileNotFoundError(f"Dataset não encontrado: {path}")

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Estrutura principal do dataset inválida.")

    missing = REQUIRED_DATASET_FIELDS - data.keys()

    if missing:
        raise ValueError(f"Campos obrigatórios ausentes: {missing}")

    articles = data["articles"]

    if not isinstance(articles, list) or not articles:
        raise ValueError("O dataset não contém artigos válidos.")

    for article in articles:
        if not isinstance(article, dict):
            raise ValueError("Registro de artigo inválido.")

        missing = REQUIRED_ARTICLE_FIELDS - article.keys()

        if missing:
            raise ValueError(f"Campos do artigo ausentes: {missing}")

    return data


def generate_slug(name: str) -> str:
    """Converte o nome de um tema em um identificador amigável."""

    normalized = unicodedata.normalize("NFKD", name)
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower())

    return slug.strip("-")


def main() -> None:
    """Executa a inspeção inicial do dataset."""

    data = load_dataset()

    articles = data["articles"]

    themes = sorted({article["theme"] for article in articles})

    print("Dataset carregado com sucesso.")
    print(f"Artigos: {len(articles)}")
    print(f"Temas: {len(themes)}")
    print(f"Status de revisão: {data['review_status']}")

    print("\nTemas identificados:")

    for theme in themes:
        print(f"- {theme} -> {generate_slug(theme)}")


if __name__ == "__main__":
    main()
