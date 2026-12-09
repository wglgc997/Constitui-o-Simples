"""Importador do dataset constitucional para o PostgreSQL."""

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Article, Theme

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


def get_or_create_theme(
    db: Session,
    name: str,
) -> Theme:
    """Localiza ou cria um tema constitucional."""

    slug = generate_slug(name)
    statement = select(Theme).where(Theme.slug == slug)
    theme = db.scalar(statement)

    if theme is not None:
        if theme.name != name:
            raise ValueError(f"Colisão de slug: {slug}")

        return theme

    theme = Theme(
        name=name,
        slug=slug,
    )

    db.add(theme)
    db.flush()

    return theme


def get_or_create_article(
    db: Session,
    article_data: dict[str, Any],
    dataset: dict[str, Any],
) -> Article:
    """Localiza ou cria um article constitucional."""

    number = str(article_data["article_number"])

    statement = select(Article).where(Article.number == number)

    article = db.scalar(statement)

    if article is not None:
        return article
    article = Article(
        number=number,
        original_text=article_data["original_text"],
        source_url=dataset["source_url"],
        structure={
            "paragraphs": article_data["paragraphs"],
            "source_anchor": article_data["source_anchor"],
            "source_file": dataset["source_file"],
            "source_sha256": dataset["source_sha256"],
            "review_status": dataset["review_status"],
        },
    )

    db.add(article)
    db.flush()

    return article


def import_dataset(
    db: Session,
    dataset: dict[str, Any],
) -> None:
    """Importa os artigos e suas associações temáticas."""

    for article_data in dataset["articles"]:
        theme = get_or_create_theme(
            db=db,
            name=article_data["theme"],
        )

        article = get_or_create_article(
            db=db,
            article_data=article_data,
            dataset=dataset,
        )

        if theme not in article.themes:
            article.themes.append(theme)

    db.flush()


def run_import(db: Session, dataset: dict[str, Any]) -> None:
    """Executa a importação em uma única transação."""

    try:
        import_dataset(db, dataset)
        db.commit()

    except Exception:
        db.rollback()
        raise


def main() -> None:
    """Executa a importação inicial do dataset."""

    from app.db.session import SessionLocal

    dataset = load_dataset()

    print("Iniciando importação constitucional...")

    with SessionLocal() as db:
        run_import(db, dataset)

    print("Importação concluída com sucesso.")
    print(f"Artigos processados: {len(dataset['articles'])}")
    print(f"Status de revisão: {dataset['review_status']}")


if __name__ == "__main__":
    main()
