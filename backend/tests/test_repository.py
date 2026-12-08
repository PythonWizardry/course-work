from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.models import Group, Subject
from app.repositories import IRepository, SqlAlchemyRepository


def make_group(name: str, year: int, specialty: str = "Computer Science") -> Group:
    return Group(name=name, faculty="ICSIT", specialty=specialty, year_of_study=year)


@pytest.fixture
def groups(db_session: Session) -> SqlAlchemyRepository[Group]:
    return SqlAlchemyRepository(db_session, Group)


def test_is_an_irepository(groups: SqlAlchemyRepository[Group]) -> None:
    assert isinstance(groups, IRepository)


def test_irepository_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        IRepository()  # type: ignore[abstract]


def test_add_assigns_id(groups: SqlAlchemyRepository[Group]) -> None:
    group = groups.add(make_group("KN-11", 1))

    assert group.id is not None


def test_get_returns_added_entity(groups: SqlAlchemyRepository[Group]) -> None:
    group = groups.add(make_group("KN-11", 1))

    assert groups.get(group.id) is group


def test_get_missing_returns_none(groups: SqlAlchemyRepository[Group]) -> None:
    assert groups.get(999_999) is None


def test_list_without_filters_returns_all_ordered_by_id(
    groups: SqlAlchemyRepository[Group],
) -> None:
    second = groups.add(make_group("KN-21", 2))
    first_by_name = groups.add(make_group("AA-11", 1))

    assert groups.list() == [second, first_by_name]


def test_list_filters_by_one_attribute(groups: SqlAlchemyRepository[Group]) -> None:
    groups.add(make_group("KN-11", 1))
    kn21 = groups.add(make_group("KN-21", 2))
    pz21 = groups.add(make_group("PZ-21", 2, specialty="Software Engineering"))

    assert groups.list(year_of_study=2) == [kn21, pz21]


def test_list_filters_by_several_attributes(groups: SqlAlchemyRepository[Group]) -> None:
    groups.add(make_group("KN-21", 2))
    pz21 = groups.add(make_group("PZ-21", 2, specialty="Software Engineering"))

    assert groups.list(year_of_study=2, specialty="Software Engineering") == [pz21]


def test_list_with_no_match_returns_empty_list(groups: SqlAlchemyRepository[Group]) -> None:
    groups.add(make_group("KN-11", 1))

    assert groups.list(year_of_study=6) == []


def test_add_does_not_commit(db_session: Session) -> None:
    subjects = SqlAlchemyRepository(db_session, Subject)
    subject = subjects.add(Subject(name="Databases", ects_credits=Decimal("5.0")))

    db_session.rollback()

    assert subjects.get(subject.id) is None


def test_tests_are_isolated(groups: SqlAlchemyRepository[Group]) -> None:
    # Earlier tests added groups; their transactions were rolled back.
    assert groups.list() == []
