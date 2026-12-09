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


def test_list_with_limit_and_offset_returns_one_page(
    groups: SqlAlchemyRepository[Group],
) -> None:
    added = [groups.add(make_group(f"G-{i}", 1)) for i in range(5)]

    assert groups.list(limit=2, offset=0) == added[0:2]
    assert groups.list(limit=2, offset=2) == added[2:4]
    assert groups.list(limit=2, offset=4) == added[4:5]


def test_list_combines_filters_and_paging(groups: SqlAlchemyRepository[Group]) -> None:
    groups.add(make_group("A-1", 1))
    second_years = [groups.add(make_group(f"B-{i}", 2)) for i in range(3)]

    assert groups.list(limit=2, offset=1, year_of_study=2) == second_years[1:3]


def test_list_with_a_list_value_matches_any_of_them(groups: SqlAlchemyRepository[Group]) -> None:
    first = groups.add(make_group("A-1", 1))
    groups.add(make_group("B-1", 2))
    third = groups.add(make_group("C-1", 3))

    assert groups.list(year_of_study=[1, 3]) == [first, third]


def test_list_with_an_empty_list_matches_nothing(groups: SqlAlchemyRepository[Group]) -> None:
    groups.add(make_group("A-1", 1))

    assert groups.list(year_of_study=[]) == []
    assert groups.count(year_of_study=[]) == 0


def test_count_supports_list_values(groups: SqlAlchemyRepository[Group]) -> None:
    groups.add(make_group("A-1", 1))
    groups.add(make_group("B-1", 2))
    groups.add(make_group("C-1", 3))

    assert groups.count(year_of_study=[1, 2]) == 2


def test_count_with_and_without_filters(groups: SqlAlchemyRepository[Group]) -> None:
    groups.add(make_group("A-1", 1))
    groups.add(make_group("B-1", 2))
    groups.add(make_group("B-2", 2))

    assert groups.count() == 3
    assert groups.count(year_of_study=2) == 2
    assert groups.count(year_of_study=6) == 0


def test_delete_removes_entity(groups: SqlAlchemyRepository[Group]) -> None:
    group = groups.add(make_group("KN-11", 1))

    groups.delete(group)

    assert groups.get(group.id) is None
    assert groups.count() == 0


def test_add_does_not_commit(db_session: Session) -> None:
    subjects = SqlAlchemyRepository(db_session, Subject)
    subject = subjects.add(Subject(name="Databases", ects_credits=Decimal("5.0")))

    db_session.rollback()

    assert subjects.get(subject.id) is None


def test_tests_are_isolated(groups: SqlAlchemyRepository[Group]) -> None:
    # Earlier tests added groups; their transactions were rolled back.
    assert groups.list() == []
