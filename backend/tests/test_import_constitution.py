"""Testes do importador constitucional."""

import json

import pytest
from sqlalchemy import func, select

from app.models import Article, Theme, article_themes
from scripts.import_constitution import (
    generate_slug,
    import_dataset,
    load_dataset,
)


@pytest.fixture
def valid_dataset():
    """Fornece um dataset constitucional mínimo para testes."""

    return {
        "source_file": "constituicao_compilada.html",
        "source_sha256": "a" * 64,
        "source_url": (
            "https://www.planalto.gov.br/ccivil_03/"
            "constituicao/constituicaocompilado.htm"
        ),
        "review_status": "pending",
        "articles": [
            {
                "article_number": "1",
                "theme": "Princípios fundamentais",
                "source_anchor": "art1",
                "paragraphs": [
                    {
                        "text": "Texto fictício para teste.",
                        "legislative_notes": [],
                    }
                ],
                "original_text": "Texto fictício para teste.",
            }
        ],
    }


def test_load_valid_dataset(tmp_path, valid_dataset):
    """Valida o carregamento de um dataset válido."""

    path = tmp_path / "articles.json"

    path.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    result = load_dataset(path)

    assert result == valid_dataset


def test_load_nonexistent_dataset(tmp_path):
    """Verifica o tratamento de arquivo inexistente."""

    path = tmp_path / "nonexistent.json"

    with pytest.raises(FileNotFoundError):
        load_dataset(path)


def test_load_dataset_missing_fields(tmp_path, valid_dataset):
    """Verifica a ausência de campos obrigatórios."""

    del valid_dataset["source_url"]

    path = tmp_path / "articles.json"

    path.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Campos obrigatórios"):
        load_dataset(path)


def test_load_empty_dataset(tmp_path, valid_dataset):
    """Verifica o tratamento de um dataset sem artigos."""

    valid_dataset["articles"] = []

    path = tmp_path / "articles.json"

    path.write_text(
        json.dumps(valid_dataset),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="não contém artigos"):
        load_dataset(path)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Saúde", "saude"),
        ("Educação", "educacao"),
        ("Administração pública", "administracao-publica"),
        ("Direitos indígenas", "direitos-indigenas"),
        ("Princípios fundamentais", "principios-fundamentais"),
        ("Família e proteção social", "familia-e-protecao-social"),
        ("  Meio ambiente  ", "meio-ambiente"),
    ],
)
def test_generate_slug(name, expected):
    """Valida a normalização dos nomes dos temas."""

    assert generate_slug(name) == expected


@pytest.fixture
def constitutional_dataset():
    """Carrega o dataset constitucional do projeto."""

    return load_dataset()


def test_import_articles(db_session, constitutional_dataset):
    """Verifica a persistência dos artigos constitucionais."""

    import_dataset(db_session, constitutional_dataset)

    total = db_session.scalar(select(func.count()).select_from(Article))

    assert total == 29


def test_import_themes(db_session, constitutional_dataset):
    """Verifica a criação dos temas constitucionais."""

    import_dataset(db_session, constitutional_dataset)

    total = db_session.scalar(select(func.count()).select_from(Theme))

    assert total == 12


def test_import_article_themes(db_session, constitutional_dataset):
    """Verifica as associações temáticas."""

    import_dataset(db_session, constitutional_dataset)

    total = db_session.scalar(select(func.count()).select_from(article_themes))

    assert total == 29

    for item in constitutional_dataset["articles"]:
        article = db_session.scalar(
            select(Article).where(Article.number == str(item["article_number"]))
        )

        assert article is not None
        assert len(article.themes) == 1
        assert article.themes[0].name == item["theme"]


def test_preserve_original_text(db_session, constitutional_dataset):
    """Garante a preservação integral do texto original."""

    import_dataset(db_session, constitutional_dataset)

    for item in constitutional_dataset["articles"]:
        article = db_session.scalar(
            select(Article).where(Article.number == str(item["article_number"]))
        )

        assert article is not None
        assert article.original_text == item["original_text"]


def test_preserve_metadata(db_session, constitutional_dataset):
    """Verifica a preservação dos metadados constitucionais."""

    import_dataset(db_session, constitutional_dataset)

    for item in constitutional_dataset["articles"]:
        article = db_session.scalar(
            select(Article).where(Article.number == str(item["article_number"]))
        )

        assert article is not None

        assert article.source_url == constitutional_dataset["source_url"]

        assert article.structure == {
            "paragraphs": item["paragraphs"],
            "source_anchor": item["source_anchor"],
            "source_file": constitutional_dataset["source_file"],
            "source_sha256": constitutional_dataset["source_sha256"],
            "review_status": constitutional_dataset["review_status"],
        }

        assert article.source_checked_at is None


def test_import_idempotency(db_session, constitutional_dataset):
    """Garante que importações repetidas não gerem duplicidades."""

    import_dataset(db_session, constitutional_dataset)
    db_session.commit()

    import_dataset(db_session, constitutional_dataset)
    db_session.commit()

    articles = db_session.scalar(select(func.count()).select_from(Article))

    themes = db_session.scalar(select(func.count()).select_from(Theme))

    associations = db_session.scalar(select(func.count()).select_from(article_themes))

    assert articles == 29
    assert themes == 12
    assert associations == 29


def test_import_rollback(db_session, constitutional_dataset):
    """Garante o rollback integral em caso de falha."""

    constitutional_dataset["articles"][1]["original_text"] = None

    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        with db_session.begin():
            import_dataset(db_session, constitutional_dataset)

    articles = db_session.scalar(select(func.count()).select_from(Article))

    themes = db_session.scalar(select(func.count()).select_from(Theme))

    associations = db_session.scalar(select(func.count()).select_from(article_themes))

    assert articles == 0
    assert themes == 0
    assert associations == 0
