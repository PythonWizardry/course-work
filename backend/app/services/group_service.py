from app.models import Group
from app.repositories import IRepository
from app.schemas.group import GroupIn
from app.services.exceptions import ConflictError, NotFoundError


class GroupService:
    def __init__(self, groups: IRepository[Group]) -> None:
        self.groups = groups

    def list_page(self, limit: int, offset: int) -> tuple[list[Group], int]:
        """One page of groups and the total number of groups."""
        return self.groups.list(limit=limit, offset=offset), self.groups.count()

    def get(self, group_id: int) -> Group:
        group = self.groups.get(group_id)
        if group is None:
            raise NotFoundError("Group", group_id)
        return group

    def create(self, data: GroupIn) -> Group:
        self._ensure_name_is_free(data.name)
        return self.groups.add(Group(**data.model_dump()))

    def update(self, group_id: int, data: GroupIn) -> Group:
        group = self.get(group_id)
        self._ensure_name_is_free(data.name, ignore_id=group.id)
        for field, value in data.model_dump().items():
            setattr(group, field, value)
        return group

    def delete(self, group_id: int) -> None:
        group = self.get(group_id)
        if group.students:
            raise ConflictError(f"Group '{group.name}' has students; move or delete them first")
        self.groups.delete(group)

    def _ensure_name_is_free(self, name: str, ignore_id: int | None = None) -> None:
        """Names are compared ignoring case: "kn-21" is the same group as "KN-21".

        `ignore_id` is the group being renamed, so it may change the case of its own name.
        """
        for other in self.groups.list():  # a short table: compared in Python
            if other.id != ignore_id and other.name.casefold() == name.casefold():
                raise ConflictError(f"Group '{other.name}' already exists")
